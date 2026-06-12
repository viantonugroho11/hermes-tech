#!/usr/bin/env node
/**
 * Fetch Bitbucket PR metadata (no curl|pipe — security-scanner safe).
 * Usage: node bitbucket-pr-info.mjs <pr-url>
 */
import { writeFileSync } from "node:fs";

const url = process.argv[2]?.trim();
if (!url) {
  console.error("Usage: node bitbucket-pr-info.mjs <bitbucket-pr-url>");
  process.exit(1);
}

const m = url.match(
  /bitbucket\.org\/([^/]+)\/([^/]+)\/pull-requests\/(\d+)/i
);
if (!m) {
  console.error("Invalid Bitbucket PR URL:", url);
  process.exit(1);
}

const [, workspace, repo, prId] = m;
const user = process.env.BITBUCKET_USERNAME || process.env.ATLASSIAN_EMAIL;
const pass =
  process.env.BITBUCKET_APP_PASSWORD || process.env.ATLASSIAN_API_TOKEN;

if (!user || !pass) {
  console.error("Set BITBUCKET_USERNAME + BITBUCKET_APP_PASSWORD (or ATLASSIAN_*)");
  process.exit(1);
}

const api = `https://api.bitbucket.org/2.0/repositories/${workspace}/${repo}/pullrequests/${prId}`;
const auth = Buffer.from(`${user}:${pass}`).toString("base64");
const res = await fetch(api, {
  headers: { Authorization: `Basic ${auth}`, Accept: "application/json" },
});

if (!res.ok) {
  console.error(`Bitbucket API ${res.status}: ${await res.text()}`);
  process.exit(1);
}

const pr = await res.json();
const out = {
  workspace,
  repo,
  pr_id: Number(prId),
  title: pr.title ?? "",
  description: pr.description ?? "",
  source_branch: pr.source?.branch?.name ?? "",
  destination_branch: pr.destination?.branch?.name ?? "main",
  author: pr.author?.display_name ?? "",
  url,
};

process.stdout.write(JSON.stringify(out, null, 2));
