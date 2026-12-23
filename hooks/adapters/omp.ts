/**
 * Give an OMP session what the shared hook scripts decide.
 *
 * Before a message and after an automatic compaction it adds the lines of `session_note.py`,
 * before the shell tool it refuses what `no-long-sleep.py` refuses, and after a write or an edit
 * and when a run is about to stop it reports what the project's own `scripts/doc-lint.py` finds.
 * OMP blocks a tool whose `tool_call` handler throws or outlives its limit, so every handler here
 * catches its own failure and bounds its own script, and a failure lets the call through.
 */

import { spawn } from "node:child_process";
import { existsSync, realpathSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

// Resolved first, so the extension finds the scripts when it is reached through a link
const HOOKS_DIRECTORY = dirname(dirname(realpathSync(fileURLToPath(import.meta.url))));
const SESSION_NOTE = join(HOOKS_DIRECTORY, "session_note.py");
const NO_LONG_SLEEP = join(HOOKS_DIRECTORY, "no-long-sleep.py");
const DOC_LINT = join("scripts", "doc-lint.py");
const DOC_LINT_FINDINGS_EXIT_CODE = 2;

// Bounds each script below OMP's handler timeout so a hung child never blocks a tool call
const SCRIPT_TIMEOUT_MS = 10_000;
const SHELL_TOOL = "bash";

// OMP's shell tool has no background flag, a call with a name starts a service and returns
const BACKGROUND_OPTION = "the shell tool's `name` set, which starts it as a supervised service";
const FILE_WRITING_TOOLS = new Set(["write", "edit"]);
const EDIT_FILE_HEADER = /^@@:open[ \t]+(.+?)[ \t]*$/gmu;
const NOTE_MESSAGE_TYPE = "session-note";

// What only the script's question about a hand-off says, whatever the session's role
const HANDOFF_QUESTION = "question tool whether to hand off";

interface ContextUsage {
  tokens: number;
  contextWindow: number;
}

interface TextContent {
  type: "text";
  text: string;
}

interface CustomMessage {
  customType: string;
  content: string;
  display: boolean;
}

interface SessionEntry {
  type: string;
  customType?: string;
  content?: unknown;
}

interface ContextFields {
  context_tokens: number | null;
  context_window: number | null;
  model: string | null;
  handoff_question_sent: boolean | null;
}

interface SessionContext {
  cwd: string;
  model?: { id: string };
  sessionManager?: { getEntries: () => SessionEntry[] };
  hasUI?: boolean;
  agent?: { kind?: string };
  ui?: { notify?: (message: string, level: string) => void };
  getContextUsage?: () => ContextUsage | undefined;
}

interface HookEvent {
  reason?: string;
  toolName?: string;
  input?: Record<string, unknown>;
  content?: unknown[];
  isError?: boolean;
  stop_hook_active?: boolean;
  aborted?: boolean;
  skipped?: boolean;
  errorMessage?: string;
}

type Handler = (event: HookEvent, ctx: SessionContext) => Promise<unknown>;

interface ExtensionApi {
  on(eventName: string, handler: Handler): void;
  sendMessage(message: CustomMessage, options: { deliverAs: "nextTurn" }): unknown;
}

interface ScriptResult {
  exitCode: number | null;
  stdout: string;
  stderr: string;
}

interface ScriptCall {
  script: string;
  flags: string[];
  input: string;
  directory?: string;
  timeoutMs: number;
}

/** Run one `uv` script with the input on stdin, rejecting when it cannot start or runs too long. */
function runScript(call: ScriptCall): Promise<ScriptResult> {
  return new Promise((resolveResult, rejectResult) => {
    const environment = { ...process.env };

    // doc-lint reads its root from this before its input, and here it names another project
    delete environment.CLAUDE_PROJECT_DIR;
    const child = spawn("uv", ["run", "--quiet", "--script", call.script, ...call.flags], {
      cwd: call.directory,
      env: environment,
      detached: true,
      stdio: ["pipe", "pipe", "pipe"],
    });
    let stdout = "";
    let stderr = "";
    const timer = setTimeout(() => {
      // `uv` runs the script as its child, so the whole group is stopped
      try {
        process.kill(-(child.pid as number), "SIGKILL");
      } catch {
        child.kill("SIGKILL");
      }
      rejectResult(new Error(`${call.script} ran past ${call.timeoutMs} ms`));
    }, call.timeoutMs);
    child.stdout.on("data", (chunk) => (stdout += chunk));
    child.stderr.on("data", (chunk) => (stderr += chunk));
    child.on("error", (error) => {
      clearTimeout(timer);
      rejectResult(error);
    });
    child.on("close", (exitCode) => {
      clearTimeout(timer);
      resolveResult({ exitCode, stdout, stderr });
    });

    // A script that exits before it reads leaves a closed pipe, which is its answer, not a failure
    child.stdin.on("error", () => {});
    child.stdin.end(call.input);
  });
}

/** Return the nearest directory at or above the given one that holds a `.git` entry, if any. */
function repositoryRoot(directory: string): string | null {
  let candidate = resolve(directory);
  while (!existsSync(join(candidate, ".git"))) {
    const parent = dirname(candidate);
    if (parent === candidate) {
      return null;
    }
    candidate = parent;
  }
  return candidate;
}

/** Return the root of the session's repository when it carries its own doc-lint script. */
function docLintRoot(ctx: SessionContext): string | null {
  const root = repositoryRoot(ctx.cwd);
  return root && existsSync(join(root, DOC_LINT)) ? root : null;
}

/** Return the files a write or an edit names, as OMP derived them or as the edit's headers say. */
function writtenPaths(toolInput: Record<string, unknown>): string[] {
  if (Array.isArray(toolInput.paths)) {
    return toolInput.paths.filter((path): path is string => typeof path === "string");
  }
  if (typeof toolInput.path === "string" && toolInput.path) {
    return [toolInput.path];
  }
  if (typeof toolInput.input !== "string") {
    return [];
  }
  return [...toolInput.input.matchAll(EDIT_FILE_HEADER)].map((header) => header[1]);
}

/** Return whether an earlier note of the session, on any branch of it, held the question. */
function isHandoffQuestionSent(ctx: SessionContext): boolean {
  const entries = ctx.sessionManager?.getEntries() ?? [];
  return entries.some(
    (entry) =>
      entry.type === "custom_message" &&
      entry.customType === NOTE_MESSAGE_TYPE &&
      JSON.stringify(entry.content).includes(HANDOFF_QUESTION),
  );
}

const UNKNOWN_CONTEXT: ContextFields = {
  context_tokens: null,
  context_window: null,
  model: null,
  handoff_question_sent: null,
};

/** Return the part of the script's input that tells of the context, or nulls without a window. */
function contextFields(ctx: SessionContext): ContextFields {
  const usage = ctx.getContextUsage?.();

  // Sent without a window, the model would get the notice meant for harnesses that measure none
  if (!usage?.contextWindow) {
    return UNKNOWN_CONTEXT;
  }
  return {
    context_tokens: usage.tokens,
    context_window: usage.contextWindow,
    model: ctx.model?.id ?? null,
    handoff_question_sent: isHandoffQuestionSent(ctx),
  };
}

function isSubagent(ctx: SessionContext): boolean {
  return ctx.agent?.kind === "sub";
}

/** Register the handlers on one session, each bounded by the given script limit. */
export function registerHooks(pi: ExtensionApi, scriptTimeoutMs: number = SCRIPT_TIMEOUT_MS): void {
  let isFailureReported = false;

  /** Tell the owner once that a hook failed, since nothing else shows a hook that stays silent. */
  function reportFailure(eventName: string, error: unknown, ctx: SessionContext): void {
    if (isFailureReported) {
      return;
    }
    isFailureReported = true;
    try {
      if (ctx?.hasUI) {
        ctx.ui?.notify?.(`cy-skills hooks: ${eventName}: ${String(error)}`, "warning");
      }
    } catch {}
  }

  /** Register a handler whose failure returns nothing, which OMP reads as no change. */
  function on(eventName: string, handler: Handler): void {
    pi.on(eventName, async (event, ctx) => {
      try {
        return await handler(event, ctx);
      } catch (error) {
        reportFailure(eventName, error, ctx);
        return undefined;
      }
    });
  }

  async function sessionNote(ctx: SessionContext, context: ContextFields): Promise<string> {
    const noteInput = {
      terminal_handle: process.env.ORCA_TERMINAL_HANDLE || null,
      ...context,
      window_notice_given: null,
      cwd: ctx.cwd,
    };
    const note = await runScript({
      script: SESSION_NOTE,
      flags: [],
      input: JSON.stringify(noteInput),
      timeoutMs: scriptTimeoutMs,
    });
    if (note.exitCode !== 0) {
      throw new Error(`session_note.py exited ${note.exitCode}`);
    }
    return note.stdout.trim();
  }

  async function docLintFindings(root: string, flags: string[], input: string): Promise<string> {
    const lint = await runScript({
      script: join(root, DOC_LINT),
      flags,
      input,
      directory: root,
      timeoutMs: scriptTimeoutMs,
    });
    if (lint.exitCode === 0) {
      return "";
    }
    if (lint.exitCode !== DOC_LINT_FINDINGS_EXIT_CODE) {
      throw new Error(`${DOC_LINT} ${flags.join(" ")} exited ${lint.exitCode}`);
    }
    return lint.stderr.trim();
  }

  on("before_agent_start", async (event, ctx) => {
    // A revived subagent discards the result, and a subagent holds no Orca role of its own
    if (event.reason === "revive" || isSubagent(ctx)) {
      return undefined;
    }
    let context = UNKNOWN_CONTEXT;

    // The role line does not depend on the context size, so a failure here costs the reminder alone
    try {
      context = contextFields(ctx);
    } catch {}
    const lines = await sessionNote(ctx, context);
    if (!lines) {
      return undefined;
    }
    return { message: { customType: NOTE_MESSAGE_TYPE, content: lines, display: false } };
  });

  on("auto_compaction_end", async (event, ctx) => {
    if (event.aborted || event.skipped || event.errorMessage || isSubagent(ctx)) {
      return undefined;
    }

    // Read with the next message, which measures the context itself, so no size is sent here
    const lines = await sessionNote(ctx, UNKNOWN_CONTEXT);
    if (lines) {
      // Without a turn of its own: the session goes on by itself or waits for the owner
      const note = { customType: NOTE_MESSAGE_TYPE, content: lines, display: false };
      const delivery = pi.sendMessage(note, { deliverAs: "nextTurn" });
      Promise.resolve(delivery).catch((error) => reportFailure("sendMessage", error, ctx));
    }
    return undefined;
  });

  on("tool_call", async (event, ctx) => {
    const command = event.input?.command;

    // A subagent may miss the message that would resume it, so only the main session is held
    if (event.toolName !== SHELL_TOOL || typeof command !== "string" || isSubagent(ctx)) {
      return undefined;
    }

    // A named call starts a supervised service and returns, which is this tool's background option
    const serviceName = event.input?.name;
    const isBackground = typeof serviceName === "string" && serviceName.trim() !== "";
    const refusal = await runScript({
      script: NO_LONG_SLEEP,
      flags: ["--neutral"],
      input: JSON.stringify({
        command,
        is_background: isBackground,
        background_option: BACKGROUND_OPTION,
      }),
      timeoutMs: scriptTimeoutMs,
    });
    if (refusal.exitCode !== 0) {
      throw new Error(`no-long-sleep.py exited ${refusal.exitCode}`);
    }
    const reason = refusal.stdout.trim();
    return reason ? { block: true, reason } : undefined;
  });

  on("tool_result", async (event, ctx) => {
    if (!FILE_WRITING_TOOLS.has(event.toolName ?? "") || event.isError) {
      return undefined;
    }
    const root = docLintRoot(ctx);
    if (!root) {
      return undefined;
    }
    const findings: string[] = [];
    for (const path of writtenPaths(event.input ?? {})) {
      // The shape doc-lint's hook mode reads, which Claude Code's own registration sends it
      const lintInput = { tool_input: { file_path: resolve(ctx.cwd, path) }, cwd: root };
      const fileFindings = await docLintFindings(root, ["--from-hook"], JSON.stringify(lintInput));
      if (fileFindings) {
        findings.push(fileFindings);
      }
    }
    if (findings.length === 0) {
      return undefined;
    }
    const report: TextContent = {
      type: "text",
      text: `${DOC_LINT} found:\n${findings.join("\n")}`,
    };
    return { content: [...(event.content ?? []), report] };
  });

  // OMP sends this to a main session only, and starts no turn for a message sent after the run
  on("session_stop", async (event, ctx) => {
    // Set on the stop that ends a continuation, so one run's findings are asked for once
    if (event.stop_hook_active) {
      return undefined;
    }
    const root = docLintRoot(ctx);
    if (!root) {
      return undefined;
    }
    const findings = await docLintFindings(root, ["--diff"], "");
    if (!findings) {
      return undefined;
    }
    const request = `${DOC_LINT} --diff found what the changes introduced. Fix each:\n${findings}`;
    return { continue: true, additionalContext: request };
  });
}

export default function ompHooks(pi: ExtensionApi): void {
  registerHooks(pi);
}
