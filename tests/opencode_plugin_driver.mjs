/**
 * Run the OpenCode 2 plugin's hooks against a scenario, standing in for OpenCode.
 *
 * Usage: <runtime> opencode_plugin_driver.mjs <plugin path> [arguments the plugin may read]
 *
 * Read `{models, storage, steps}` as JSON on stdin. Each step names a hook as `<domain>.<name>` and
 * its event, and may replace the session records `session.get` answers from, or make that call
 * fail. A null storage makes every use of it fail.
 * Print `{results, syntheticMessages, storage}`: per step the event as the hook left it and the
 * message of a rejection, then every message the plugin sent to a session and what it stored.
 */

import { pathToFileURL } from "node:url"

async function readStdin() {
  let text = ""
  for await (const chunk of process.stdin) text += chunk
  return text
}

const scenario = JSON.parse(await readStdin())
const plugin = (await import(pathToFileURL(process.argv[2]).href)).default
const hooks = new Map()
const sessionRecords = new Map()
const syntheticMessages = []
const storage = scenario.storage
let isSessionLookupFailing = false

function openStorage() {
  if (storage === null) throw new Error("storage is closed")
  return storage
}

const hookDomain = (domain) => async (name, hook) => {
  hooks.set(`${domain}.${name}`, hook)
  return { dispose: async () => {} }
}
const ctx = {
  session: {
    hook: hookDomain("session"),
    get: async ({ sessionID }) => {
      if (isSessionLookupFailing || !sessionRecords.has(sessionID)) {
        throw new Error(`Session not found: ${sessionID}`)
      }
      return structuredClone(sessionRecords.get(sessionID))
    },
    synthetic: async (message) => {
      syntheticMessages.push(message)
    },
  },
  tool: { hook: hookDomain("tool") },
  model: { list: async () => ({ data: scenario.models ?? [] }) },
  storage: {
    get: async (key) => openStorage()[key],
    set: async (key, value) => {
      openStorage()[key] = value
    },
  },
}
await plugin.setup(ctx)

const results = []
for (const step of scenario.steps) {
  for (const sessionRecord of step.sessions ?? []) sessionRecords.set(sessionRecord.id, sessionRecord)
  isSessionLookupFailing = step.sessionLookupFails === true
  const event = structuredClone(step.event)
  let rejection = null
  try {
    await hooks.get(step.hook)(event)
  } catch (error) {
    rejection = error.message
  }
  results.push({ event, rejection })
}
console.log(JSON.stringify({ results, syntheticMessages, storage }))
