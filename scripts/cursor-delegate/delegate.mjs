#!/usr/bin/env node
/**
 * Hermes → Cursor delegation bridge.
 * Usage:
 *   node delegate.mjs review --prompt "..." [--cwd /path] [--repo-url URL] [--ref main]
 *   node delegate.mjs code    --prompt "..." [--cwd /path] [--repo-url URL] [--ref main] [--auto-pr]
 */

import { parseArgs } from "node:util";
import { resolve } from "node:path";
import { Agent, CursorAgentError } from "@cursor/sdk";

const MODE_PROMPTS = {
  review: `You are a senior code reviewer. Review the requested changes thoroughly.
Focus on: correctness, security (OWASP), performance, maintainability, testing, edge cases.
Output a structured review with severity tags (Critical / Warning / Suggestion) and a final verdict:
APPROVE | CHANGES_REQUESTED | REJECT.
Do not modify code unless explicitly asked to apply fixes.`,

  code: `You are a senior software engineer implementing a task in this repository.
Follow existing conventions and patterns. Write or update tests alongside code.
Handle errors and edge cases. Do not commit or open PRs unless explicitly requested.`,
};

function usage() {
  console.error(`Usage: delegate.mjs <review|code> --prompt "..." [options]

Options:
  --prompt, -p     Task description (required)
  --cwd            Local repo path (default: process.cwd())
  --repo-url       GitHub repo URL for cloud runtime
  --ref            Branch/ref for cloud clone (default: main)
  --model          Cursor model id (default: composer-2)
  --auto-pr        Open PR after cloud coding run
  --json           Emit JSON result (default: true)
  --no-json        Emit plain text only`);
  process.exit(1);
}

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    prompt: { type: "string", short: "p" },
    cwd: { type: "string" },
    "repo-url": { type: "string" },
    ref: { type: "string", default: "main" },
    model: { type: "string", default: "composer-2" },
    "auto-pr": { type: "boolean", default: false },
    json: { type: "boolean", default: true },
    "no-json": { type: "boolean", default: false },
  },
});

const mode = positionals[0];
if (!mode || !MODE_PROMPTS[mode]) usage();

const prompt = values.prompt?.trim();
if (!prompt) {
  console.error("Error: --prompt is required");
  usage();
}

const apiKey = process.env.CURSOR_API_KEY;
if (!apiKey) {
  console.error(
    "Error: CURSOR_API_KEY is not set. Mint one at https://cursor.com/dashboard/cloud-agents"
  );
  process.exit(1);
}

const cwd = resolve(values.cwd ?? process.cwd());
const repoUrl = values["repo-url"];
const useCloud = Boolean(repoUrl);
const emitJson = values["no-json"] ? false : values.json;

const fullPrompt = `${MODE_PROMPTS[mode]}

---
User task:
${prompt}`;

/** @type {import("@cursor/sdk").AgentOptions} */
const agentOptions = {
  apiKey,
  model: { id: values.model },
};

if (useCloud) {
  agentOptions.cloud = {
    repos: [{ url: repoUrl, startingRef: values.ref }],
    autoCreatePR: values["auto-pr"],
    skipReviewerRequest: mode === "review",
  };
} else {
  agentOptions.local = {
    cwd,
    settingSources: ["project"],
  };
}

/** @param {import("@cursor/sdk").Agent | undefined} agent */
async function disposeAgent(agent) {
  if (agent && typeof agent[Symbol.asyncDispose] === "function") {
    await agent[Symbol.asyncDispose]();
  }
}

// @cursor/sdk >=1.0.18: Agent.create() is async — must await before send/dispose
const agent = await Agent.create(agentOptions);

try {
  const run = await agent.send(fullPrompt);

  let transcript = "";
  for await (const event of run.stream()) {
    if (event.type === "assistant") {
      for (const block of event.message.content) {
        if (block.type === "text") transcript += block.text;
      }
    }
    if (event.type === "status" && !emitJson) {
      process.stderr.write(`[cursor] ${event.status}\n`);
    }
  }

  const result = await run.wait();

  const output = {
    mode,
    runtime: useCloud ? "cloud" : "local",
    agentId: agent.agentId,
    runId: result.id,
    status: result.status,
    durationMs: result.durationMs,
    cwd: useCloud ? undefined : cwd,
    repoUrl: useCloud ? repoUrl : undefined,
    result: transcript.trim(),
  };

  if (result.status !== "finished") {
    if (emitJson) {
      console.log(JSON.stringify({ ...output, error: `Run ended as ${result.status}` }, null, 2));
    } else {
      console.error(`Run failed: ${result.status}`);
      if (transcript) console.log(transcript);
    }
    process.exit(2);
  }

  if (emitJson) {
    console.log(JSON.stringify(output, null, 2));
  } else {
    console.log(transcript.trim());
  }
} catch (err) {
  if (err instanceof CursorAgentError) {
    const payload = {
      mode,
      error: err.message,
      retryable: err.isRetryable,
    };
    if (emitJson) {
      console.log(JSON.stringify(payload, null, 2));
    } else {
      console.error(`Cursor startup failed: ${err.message}`);
    }
    process.exit(err.isRetryable ? 75 : 1);
  }
  throw err;
} finally {
  await disposeAgent(agent);
}
