#!/usr/bin/env python3
"""Hybrid semantic search over Hermes PGVector memory store."""

from __future__ import annotations

import argparse
import json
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
    }.items():
        raw = raw.replace(f"${{{key}}}", os.environ.get(key, default))
        raw = re.sub(rf"\${{{key}:-([^}}]+)}}", lambda m, k=key: os.environ.get(k, m.group(1)), raw)
    return yaml.safe_load(raw)


def complexity_top_k(query: str, cfg: dict) -> int:
    dynamic = cfg["retrieval"]["dynamic_top_k"]
    tokens = len(query.split())
    if tokens < 8:
        return dynamic["simple"]
    if tokens < 25:
        return dynamic["medium"]
    return dynamic["complex"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Search Hermes semantic memory")
    parser.add_argument("query", help="Search query")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--top-k", type=int, default=0)
    parser.add_argument("--doc-type", default=None)
    parser.add_argument("--team-id", default=None)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()

    cfg = load_config(args.config)
    db_url = os.environ.get("MEMORY_DATABASE_URL") or cfg["connection"]["url"]
    api_key = os.environ.get("OPENAI_API_KEY") or cfg["embedding"].get("api_key", "")
    if not api_key:
        print("ERROR: OPENAI_API_KEY required", file=sys.stderr)
        return 1

    top_k = args.top_k or complexity_top_k(args.query, cfg)
    team_id = args.team_id or cfg["retrieval"]["filters"].get("team_id")
    min_score = cfg["retrieval"]["min_combined_score"]

    client = OpenAI(
        api_key=api_key,
        base_url=os.environ.get("EMBEDDING_BASE_URL", cfg["embedding"].get("base_url")),
    )
    embedding = client.embeddings.create(model=cfg["embedding"]["model"], input=args.query).data[0].embedding

    with psycopg.connect(db_url) as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, source_path, doc_type, title, content, metadata,
                       vector_score, text_score, combined_score
                FROM search_memory_hybrid(%s, %s::vector, %s, %s, %s) AS hits
                WHERE hits.combined_score >= %s
                """,
                (args.query, embedding, top_k, team_id, args.doc_type, min_score),
            )
            rows = cur.fetchall()

    results = [
        {
            "source_path": r[1],
            "doc_type": r[2],
            "title": r[3],
            "content": r[4],
            "metadata": r[5],
            "scores": {
                "vector": float(r[6]),
                "text": float(r[7]),
                "combined": float(r[8]),
            },
        }
        for r in rows
    ]

    if args.as_json:
        print(json.dumps(results, indent=2, default=str))
        return 0

    if not results:
        print("No results above relevance threshold.")
        return 0

    for i, hit in enumerate(results, 1):
        print(f"\n--- Result {i} (score={hit['scores']['combined']:.3f}) ---")
        print(f"Source: {hit['source_path']} [{hit['doc_type']}]")
        print(f"Title: {hit['title']}")
        print(hit["content"][:800])
        if len(hit["content"]) > 800:
            print("...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
