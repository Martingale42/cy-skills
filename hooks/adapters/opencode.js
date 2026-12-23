/**
 * Give an OpenCode 2 session what the hooks give a Claude Code session.
 *
 * - At a prompt, and at the model steps that follow a compaction, add what `session_note.py` prints.
 * - Before the shell tool runs, reject the call `no-long-sleep.py` refuses.
 * - After a write or an edit, and when the session goes idle, run the project's own
 *   `scripts/doc-lint.py` and hand its findings to the model.
 *
 * A hook that throws fails the session's execution, so every failure here is reported in one line
 * and lets the call through. The one exception is the refusal of a shell call.
 */

import { spawn } from "node:child_process"
import { existsSync, realpathSync } from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"

// Resolved first, so the plugin finds the scripts when it is reached through a link
const HOOKS_DIRECTORY = path.dirname(path.dirname(realpathSync(fileURLToPath(import.meta.url))))
const SESSION_NOTE = path.join(HOOKS_DIRECTORY, "session_note.py")
const NO_LONG_SLEEP = path.join(HOOKS_DIRECTORY, "no-long-sleep.py")
const DOC_LINT = path.join("scripts", "doc-lint.py")
const DOC_LINT_FINDINGS_EXIT_CODE = 2
const SHELL_TOOL = "shell"
const FILE_WRITING_TOOLS = new Set(["write", "edit"])

// What only the script's question about a hand-off says, whatever the session's role
const HANDOFF_QUESTION = "question tool whether to hand off"

// OpenCode sets no limit on a hook, so every script it runs is bounded here
const SCRIPT_TIMEOUT_MS = 10_000

// The background service serves every session of the host with the environment of whoever started
// it, so there the Orca variables say nothing about the session.
const IS_SHARED_SERVICE = process.argv.includes("--service")

const sessionStates = new Map()

/** Return what the plugin remembers of one session between its hooks, until the plugin reloads. */
function sessionState(sessionID) {
  if (!sessionStates.has(sessionID)) {
    sessionStates.set(sessionID, {
      inputSumBeforeLatestStep: null,
      latestStepTokens: null,
      isSizeStale: false,
      isNoteDue: false,
      noteSinceCompaction: null,
      runningModel: null,
      isHandoffQuestionSent: false,
      isLintContinued: false,
    })
  }
  return sessionStates.get(sessionID)
}

function report(hookName, error) {
  console.warn(`[cy-skills] ${hookName}: ${error?.name ?? "Error"}: ${error?.message ?? error}`)
}

/** Wrap a hook so that its failure lets the call through. */
function lettingThrough(hookName, hook) {
  return async (event) => {
    try {
      await hook(event)
    } catch (error) {
      report(hookName, error)
    }
  }
}

/** Run a script through uv with text on stdin, and resolve to its exit code and output. */
function runScript(scriptPath, scriptArguments, { stdinText, directory, environment, timeoutMs }) {
  return new Promise((resolve, reject) => {
    const child = spawn("uv", ["run", "--quiet", "--script", scriptPath, ...scriptArguments], {
      cwd: directory,
      env: environment ?? process.env,
      stdio: ["pipe", "pipe", "pipe"],
      detached: true,
    })
    let stdout = ""
    let stderr = ""
    const timer = setTimeout(() => {
      // A child of the script can outlive it, so past the limit its whole group is stopped
      try {
        process.kill(-child.pid, "SIGKILL")
      } catch {}
      reject(new Error(`${path.basename(scriptPath)} ran past ${timeoutMs} ms`))
    }, timeoutMs)
    child.stdout.on("data", (chunk) => (stdout += chunk))
    child.stderr.on("data", (chunk) => (stderr += chunk))
    child.on("error", (error) => {
      clearTimeout(timer)
      reject(error)
    })
    child.on("close", (exitCode) => {
      clearTimeout(timer)
      resolve({ exitCode, stdout, stderr })
    })

    // A script that exits without reading leaves a broken pipe, which is its answer and no error
    child.stdin.on("error", () => {})
    child.stdin.end(stdinText)
  })
}

/**
 * Definition: Tokens a session has sent to its provider, over all its requests so far.
 * Formula:    sum = input + cache_read + cache_write, each a running total of the session.
 * Domain:     A session record as `session.get` returns it; a title or a compaction request counts.
 * Returns:    Tokens, non-decreasing over a session's life.
 */
function inputTokenSum(sessionRecord) {
  const tokens = sessionRecord.tokens
  return tokens.input + tokens.cache.read + tokens.cache.write
}

/**
 * Definition: Input tokens of the latest model step, read as the context size at a step's start.
 * Formula:    size_k = sum_k - sum_(k-1), sum_k = inputTokenSum read before step k + 1.
 * Domain:     Called once before each model step; unknown until two readings without a
 *             compaction between them, since a compaction's own request is in the sum.
 * Returns:    Nothing; the state holds the size in tokens, or null while it is unknown.
 */
function recordStep(state, inputSum) {
  if (state.isSizeStale) {
    state.latestStepTokens = null
  } else if (state.inputSumBeforeLatestStep !== null && inputSum > state.inputSumBeforeLatestStep) {
    state.latestStepTokens = inputSum - state.inputSumBeforeLatestStep
  }
  state.inputSumBeforeLatestStep = inputSum
  state.isSizeStale = false
}

/**
 * Definition: Context size at a prompt, the input tokens of the step that ran last.
 * Formula:    size = sum_now - sum_before_latest_step when that step has ended, else the size
 *             recordStep holds for the step before it.
 * Domain:     Null after a compaction and before the session's second reading.
 * Returns:    Tokens, or null when unknown.
 */
function contextTokensAtPrompt(state, inputSum) {
  if (state.isSizeStale || state.inputSumBeforeLatestStep === null) return null
  const tokensSinceReading = inputSum - state.inputSumBeforeLatestStep
  return tokensSinceReading > 0 ? tokensSinceReading : state.latestStepTokens
}

/** Return the context limit of the model with that provider and id, or null when none is listed. */
async function contextWindow(ctx, modelRef) {
  if (!modelRef) return null
  const listing = await ctx.model.list()
  const model = listing.data.find(
    (candidate) => candidate.providerID === modelRef.providerID && candidate.id === modelRef.id,
  )
  const window = model?.limit?.context
  return Number.isInteger(window) && window > 0 ? window : null
}

function handoffQuestionKey(sessionID) {
  return `handoff-question-sent:${sessionID}`
}

/**
 * Return whether the session was already sent the question about a hand-off. The plugin's storage
 * holds it, since what a plugin can read of a session's messages ends at the last compaction.
 */
async function isHandoffQuestionSent(ctx, sessionID, state) {
  if (!state.isHandoffQuestionSent) {
    state.isHandoffQuestionSent = (await ctx.storage.get(handoffQuestionKey(sessionID))) === true
  }
  return state.isHandoffQuestionSent
}

async function recordHandoffQuestion(ctx, sessionID, state) {
  state.isHandoffQuestionSent = true
  try {
    await ctx.storage.set(handoffQuestionKey(sessionID), true)
  } catch (error) {
    report("hand-off question", error)
  }
}

/** Return the lines `session_note.py` prints for the session, or an empty string. */
async function sessionNote(ctx, sessionRecord, state, contextTokens) {
  const modelRef = sessionRecord.model ?? state.runningModel

  // Without a window no line about the context is sent, so a failed lookup costs those alone
  let window = null
  let isQuestionSent = null
  if (contextTokens !== null) {
    try {
      isQuestionSent = await isHandoffQuestionSent(ctx, sessionRecord.id, state)
      window = await contextWindow(ctx, modelRef)
    } catch (error) {
      report("context", error)
    }
  }

  // Sent without a window, the model would get the notice meant for harnesses that measure none
  const modelID = window === null ? null : modelRef.id
  const environment = { ...process.env }
  if (IS_SHARED_SERVICE) delete environment.ORCA_CLI_COMMAND
  const noteInput = {
    terminal_handle: IS_SHARED_SERVICE ? null : (process.env.ORCA_TERMINAL_HANDLE ?? null),
    context_tokens: window === null ? null : contextTokens,
    context_window: window,
    model: modelID,
    window_notice_given: null,
    handoff_question_sent: isQuestionSent,
    cwd: sessionRecord.location?.directory ?? null,
  }
  const note = await runScript(SESSION_NOTE, [], {
    stdinText: JSON.stringify(noteInput),
    environment,
    timeoutMs: SCRIPT_TIMEOUT_MS,
  })
  if (note.exitCode !== 0) throw new Error(`session_note.py exited ${note.exitCode}`)
  const lines = note.stdout.trim()
  if (lines.includes(HANDOFF_QUESTION)) await recordHandoffQuestion(ctx, sessionRecord.id, state)
  return lines
}

async function noteAtPrompt(ctx, event) {
  const sessionRecord = await ctx.session.get({ sessionID: event.sessionID })

  // A subagent is neither the worker nor the coordinator, its parent is
  if (sessionRecord.parentID) return
  const state = sessionState(event.sessionID)
  state.isLintContinued = false
  state.isNoteDue = false
  state.noteSinceCompaction = null
  const contextTokens = contextTokensAtPrompt(state, inputTokenSum(sessionRecord))
  const note = await sessionNote(ctx, sessionRecord, state, contextTokens)
  if (note) event.prompt.text = `${event.prompt.text}\n\n<session-note>\n${note}\n</session-note>`
}

function markCompaction(event) {
  const state = sessionState(event.sessionID)
  state.isSizeStale = true
  state.isNoteDue = true
}

async function noteAtStep(ctx, event) {
  const state = sessionState(event.sessionID)
  state.runningModel = { providerID: event.model.providerID, id: event.model.id }
  const sessionRecord = await ctx.session.get({ sessionID: event.sessionID })
  if (sessionRecord.parentID) return
  recordStep(state, inputTokenSum(sessionRecord))
  if (state.isNoteDue) {
    state.isNoteDue = false
    state.noteSinceCompaction = (await sessionNote(ctx, sessionRecord, state, null)) || null
  }

  // A part added here is in this request alone, so it is added again until the next prompt
  if (state.noteSinceCompaction) event.system.push({ type: "text", text: state.noteSinceCompaction })
}

/** Return why the shell call is refused, or an empty string when it may run. */
async function sleepRefusal(ctx, event) {
  if (event.tool !== SHELL_TOOL || typeof event.input?.command !== "string") return ""

  // A subagent may miss the notice that would resume it, so only the main session is held
  const sessionRecord = await ctx.session.get({ sessionID: event.sessionID })
  if (sessionRecord.parentID) return ""
  const sleepInput = { command: event.input.command, is_background: event.input.background === true }
  const answer = await runScript(NO_LONG_SLEEP, ["--neutral"], {
    stdinText: JSON.stringify(sleepInput),
    timeoutMs: SCRIPT_TIMEOUT_MS,
  })
  if (answer.exitCode !== 0) throw new Error(`no-long-sleep.py exited ${answer.exitCode}`)
  return answer.stdout.trim()
}

/** Return the root of the repository the directory is in when it has a doc-lint script. */
function lintedRepository(directory) {
  let candidate = directory
  while (!existsSync(path.join(candidate, ".git"))) {
    const parent = path.dirname(candidate)
    if (parent === candidate) return null
    candidate = parent
  }
  return existsSync(path.join(candidate, DOC_LINT)) ? candidate : null
}

/** Run the repository's doc-lint in one mode and return its findings, or an empty string. */
async function docLintFindings(repositoryRoot, modeArgument, hookInput) {
  // The script takes its root from this variable before its input, and here it names no session
  const environment = { ...process.env }
  delete environment.CLAUDE_PROJECT_DIR
  const lint = await runScript(path.join(repositoryRoot, DOC_LINT), [modeArgument], {
    stdinText: hookInput === null ? "" : JSON.stringify(hookInput),
    directory: repositoryRoot,
    environment,
    timeoutMs: SCRIPT_TIMEOUT_MS,
  })
  if (lint.exitCode === 0) return ""
  if (lint.exitCode !== DOC_LINT_FINDINGS_EXIT_CODE) {
    throw new Error(`${DOC_LINT} ${modeArgument} exited ${lint.exitCode}`)
  }
  return lint.stderr.trim()
}

/** Return the tool result with the findings after what the model would have read. */
function withFindings(toolResult, findings) {
  let content
  if (typeof toolResult.content === "string") {
    content = [{ type: "text", text: toolResult.content }]
  } else if (toolResult.content?.length) {
    content = [...toolResult.content]
  } else {
    const output = toolResult.output
    content = [{ type: "text", text: typeof output === "string" ? output : JSON.stringify(output) }]
  }
  const findingsPart = { type: "text", text: `doc-lint findings to fix in this file:\n${findings}` }
  return { ...toolResult, content: [...content, findingsPart] }
}

async function lintWrittenFile(ctx, event) {
  if (event.status !== "completed" || !FILE_WRITING_TOOLS.has(event.tool)) return
  if (typeof event.input?.path !== "string") return
  const sessionRecord = await ctx.session.get({ sessionID: event.sessionID })
  const directory = sessionRecord.location.directory
  const repositoryRoot = lintedRepository(directory)
  if (!repositoryRoot) return

  // The shape the script's hook mode reads, which is Claude Code's
  const hookInput = {
    tool_input: { file_path: path.resolve(directory, event.input.path) },
    cwd: repositoryRoot,
  }
  const findings = await docLintFindings(repositoryRoot, "--from-hook", hookInput)
  if (findings) event.result = withFindings(event.result, findings)
}

async function lintAtIdle(ctx, event) {
  // Background tasks still running mean the turn ended to wait for them, not to finish
  if (event.background?.length) return
  const state = sessionState(event.sessionID)

  // The continuation ends in this hook again, so one turn is continued once
  if (state.isLintContinued) return
  const sessionRecord = await ctx.session.get({ sessionID: event.sessionID })
  if (sessionRecord.parentID) return
  const repositoryRoot = lintedRepository(sessionRecord.location.directory)
  if (!repositoryRoot) return
  const findings = await docLintFindings(repositoryRoot, "--diff", null)
  if (!findings) return
  state.isLintContinued = true
  await ctx.session.synthetic({
    sessionID: event.sessionID,
    text: `doc-lint findings in the files changed, fix them before ending the turn:\n${findings}`,
    description: "doc-lint findings",
  })
}

async function setup(ctx) {
  // OpenCode also sets a plugin up where there is no session to hook, as in its terminal interface
  if (typeof ctx?.session?.hook !== "function" || typeof ctx?.tool?.hook !== "function") return

  await ctx.session.hook(
    "prompt",
    lettingThrough("prompt", (event) => noteAtPrompt(ctx, event)),
  )
  await ctx.session.hook("compaction", lettingThrough("compaction", markCompaction))
  await ctx.session.hook(
    "context",
    lettingThrough("context", (event) => noteAtStep(ctx, event)),
  )
  await ctx.tool.hook("execute.before", async (event) => {
    let refusal = ""
    try {
      refusal = await sleepRefusal(ctx, event)
    } catch (error) {
      report("execute.before", error)
    }

    // Thrown outside the guard above: a rejection here is how a call is refused
    if (refusal) throw new Error(refusal)
  })
  await ctx.tool.hook(
    "execute.after",
    lettingThrough("execute.after", (event) => lintWrittenFile(ctx, event)),
  )
  await ctx.session.hook(
    "experimental.idle",
    lettingThrough("experimental.idle", (event) => lintAtIdle(ctx, event)),
  )
}

export default { id: "cy-skills-hooks", setup }
