// Stand in for OMP: register the extension's handlers, feed them the events of one session from
// stdin in order, and print what each handler returned, what was sent and what the owner was told.

import { readFileSync } from "node:fs";

import ompHooks, { registerHooks } from "../hooks/adapters/omp.ts";

const session = JSON.parse(readFileSync(0, "utf8"));
const handlers = new Map();
const sentMessages = [];
const notices = [];
const areEntriesUnreadable = session.entries === "unreadable";
const entries = areEntriesUnreadable ? [] : (session.entries ?? []);
const pi = {
  on: (eventName, handler) => handlers.set(eventName, handler),
  sendMessage: (message, options) => {
    sentMessages.push({ message, options });
  },
};

// OMP calls the default export, so a session that names no limit goes through it
if (session.script_timeout_ms === undefined) {
  ompHooks(pi);
} else {
  registerHooks(pi, session.script_timeout_ms);
}

const ctx = {
  cwd: session.cwd,
  model: session.model_id ? { provider: "llmserver", id: session.model_id } : undefined,
  sessionManager: {
    getEntries: () => {
      if (areEntriesUnreadable) {
        throw new Error("no entries");
      }
      return [...entries];
    },
  },
  hasUI: true,
  agent: { kind: session.agent_kind ?? "main" },
  ui: { notify: (message, level) => notices.push({ message, level }) },
  getContextUsage: () => {
    if (session.context_usage === "unreadable") {
      throw new Error("no usage");
    }
    return session.context_usage ?? undefined;
  },
};

const results = [];
for (const event of session.events) {
  const handler = handlers.get(event.type);
  const result = handler ? ((await handler(event, ctx)) ?? null) : null;
  results.push(result);

  // OMP keeps the message a handler adds as an entry of the session
  if (result?.message) {
    entries.push({ type: "custom_message", ...result.message });
  }
}
console.log(JSON.stringify({ results, sentMessages, notices }));
