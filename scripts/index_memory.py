#!/usr/bin/env python3
"""Index Hermes memory/ markdown files into PGVector for semantic retrieval."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
from pathlib import Path

import psycopg
import yaml
from openai import OpenAI
from pgvector.psycopg import register_vector

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs" / "memory" / "config.yaml"


def load_config(path: Path) -> dict:
    raw = path.read_text()
    for key, default in {
        "MEMORY_DATABASE_URL": "postgresql://hermes:hermes_memory_dev@localhost:5433/hermes_memory",
        "EMBEDDING_MODEL": "text-embedding-3-small",
        "OPENAI_API_KEY": "",
        "EMBEDDING_BASE_URL": "https://api.openai.com/v1",
        "HERMES_TEAM_ID": "default",
        "HERMES_REPO_ID": "hermes-engineering-platform",
    }.items():
        raw = raw.replace(f"${{{key}}}", os.environ.get(key, default))
        raw = re.sub(rf"\${{{key}:-([^}}]+)}}", lambda m, k=key: os.environ.get(k, m.group(1)), raw)
    return yaml.safe_load(raw)


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def infer_doc_type(rel_path: str, doc_type_map: dict) -> str:
    for prefix, doc_type in doc_type_map.items():
        if rel_path.startswith(prefix):
            return doc_type
    return "doc"


def chunk_markdown(text: str, max_chars: int, overlap: int, split_on_headers: bool) -> list[str]:
    if len(text) <= max_chars:
        return [text.strip()] if text.strip() else []

    if split_on_headers:
        sections = re.split(r"(?m)^(?=#{1,3} )", text)
        chunks: list[str] = []
        buf = ""
        for section in sections:
            if not section.strip():
                continue
            if len(buf) + len(section) <= max_chars:
                buf += section
            else:
                if buf.strip():
                    chunks.append(buf.strip())
                buf = section
        if buf.strip():
            chunks.append(buf.strip())
        if chunks:
            return chunks

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [c for c in chunks if c]


def collect_files(source_dirs: list[str]) -> list[Path]:
    files: list[Path] = []
    for rel in source_dirs:
        base = ROOT / rel
        if not base.exists():
            continue
        files.extend(sorted(base.rglob("*.md")))
    return files


def embed_batch(client: OpenAI, model: str, texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    response = client.embeddings.create(model=model, input=texts)
    return [item.embedding for item in response.data]


def index_file(
    conn: psycopg.Connection,
    client: OpenAI,
    cfg: dict,
    path: Path,
) -> int:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    if rel.endswith("README.md") and path.read_text(encoding="utf-8").strip().startswith("#"):
        body = path.read_text(encoding="utf-8")
        if len(body) < 400 and "ADR-" not in body and "## Context" not in body:
            return 0

    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return 0

    indexing = cfg["indexing"]
    doc_type = infer_doc_type(rel, indexing["doc_type_map"])
    title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else path.stem

    chunks = chunk_markdown(
        text,
        indexing["chunking"]["max_chars"],
        indexing["chunking"]["overlap_chars"],
        indexing["chunking"]["split_on_headers"],
    )
    if not chunks:
        return 0

    embeddings = embed_batch(client, cfg["embedding"]["model"], chunks)
    meta_defaults = cfg["metadata_defaults"]
    indexed = 0

    with conn.cursor() as cur:
        for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            digest = content_hash(chunk)
            cur.execute(
                """
                INSERT INTO memory_documents (
                    source_path, chunk_index, doc_type, team_id, repo_id,
                    title, content, content_hash, metadata, embedding
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (source_path, chunk_index, content_hash)
                DO UPDATE SET
                    content = EXCLUDED.content,
                    title = EXCLUDED.title,
                    embedding = EXCLUDED.embedding,
                    updated_at = NOW()
                """,
                (
                    rel,
                    idx,
                    doc_type,
                    meta_defaults.get("team_id"),
                    meta_defaults.get("repo_id"),
                    title,
                    chunk,
                    digest,
                    psycopg.types.json.Json({"source": rel, "chunk_index": idx}),
                    embedding,
                ),
            )
            indexed += 1
    conn.commit()
    return indexed


def main() -> int:
    parser = argparse.ArgumentParser(description="Index Hermes memory into PGVector")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    cfg = load_config(args.config)
    db_url = os.environ.get("MEMORY_DATABASE_URL") or cfg["connection"]["url"]
    api_key = os.environ.get("OPENAI_API_KEY") or cfg["embedding"].get("api_key", "")
    if not api_key and not args.dry_run:
        print("ERROR: OPENAI_API_KEY required for embeddings", file=sys.stderr)
        return 1

    files = collect_files(cfg["indexing"]["source_dirs"])
    if args.dry_run:
        print(f"Would index {len(files)} files from {cfg['indexing']['source_dirs']}")
        for f in files:
            print(f"  - {f.relative_to(ROOT)}")
        return 0

    client = OpenAI(api_key=api_key, base_url=os.environ.get("EMBEDDING_BASE_URL", cfg["embedding"].get("base_url")))

    with psycopg.connect(db_url) as conn:
        register_vector(conn)
        total = 0
        for path in files:
            count = index_file(conn, client, cfg, path)
            total += count
            print(f"Indexed {count} chunks from {path.relative_to(ROOT)}")

    print(f"Done. Total chunks indexed: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
