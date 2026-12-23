# The harness

The commands behind what the skills ask for in one generic sentence: a child
session, a message, a worktree, a subagent. The reason for one file: the same
skill runs in Claude Code, Antigravity, OMP and OpenCode 2, and only the
commands differ.

Each section gives the Orca CLI form first. It works from any harness opened
inside Orca, where `ORCA_CLI_COMMAND` is set; run it through the shell tool.
Below it sits the native tool of a harness that has one, to use only when the
session lists that tool. Outside Orca, with `ORCA_CLI_COMMAND` unset, the
native tool is all there is.

Add `--json` to every Orca command and read `result`. A session is addressed
as `orca_session_id:<id>`, a worktree by a selector such as `path:<absolute
path>` or `branch:<branch>`. Text longer than a line goes in a file: write it
with the file tool, never with a heredoc, which can hang the shell.

## Start a child session

A child session is a new agent in its own worktree, on the harness and model
you pick. It is the only way to hand work to a different harness.

```bash
"$ORCA_CLI_COMMAND" worktree create --name <task-name> --agent <harness-id> \
  --model <model-id> --effort <level> --prompt "$(cat <kickoff-file>)" --json
```

- Harness ids: `"$ORCA_CLI_COMMAND" agent installed --json`, each
  `result.agents[].id`.
- Model ids and efforts: `"$ORCA_CLI_COMMAND" agent models --agent
  <harness-id> --json`, each `result.models[].id` with its `efforts[].value`.
  `--effort` needs `--model`; leave both out for the harness's defaults.
- The launch can refuse an effort that `agent models` lists, with `does not
  support effort`. Start again with the model alone, which runs at its default
  effort, and tell the owner.
- Run from inside a worktree, the new one becomes its child, shown under it in
  Orca. `--no-parent` makes it top-level; `--repo <selector>` targets another
  repository.
- `result.worktree.path` and `result.worktree.branch` name the checkout;
  `result.launch.outcome.handle` is the new agent and `result.launch.prompt.outcome`
  says whether the kickoff arrived (`journaled` or `handed-to-terminal`).
- A fresh agent in a worktree that already exists:
  `"$ORCA_CLI_COMMAND" agent launch --agent <harness-id> --worktree <selector> --prompt "$(cat <kickoff-file>)" --json`.
- If the reply is lost, re-run the same command with `--retry-launch
  <operationId>` from the error; a fresh launch would start a second agent.

The kickoff ends by telling the child where to report: your own session id
(below) and the `orchestration send` line from the next section.

## Message another session

Mail reaches a chat as a message carrying a sender header.

```bash
"$ORCA_CLI_COMMAND" orchestration send --to orca_session_id:<id> \
  --type <question|dispatch|handoff|merge_ready> \
  --subject '<topic>' --body-file <path> --json
```

- Leave `--type` out for a status update that needs no answer. `question`
  tells the receiver you are waiting for a reply.
- Single-quote `--subject`; a one-line body can go in `--body '<text>'`.
- Answer mail you received with the id printed in its footer:
  `"$ORCA_CLI_COMMAND" orchestration reply --id <message-id> --body-file <path> --json`.
- The receipt means the mail was stored, not that it was read.
- Find a session's id by its title: `"$ORCA_CLI_COMMAND" agent list --json`,
  each `result.agents[]` with `orcaSessionId`, `title`, `state`,
  `workspace` and `hostId`, which is `local` for a session on this machine.
- An agent running in a terminal instead of a chat is addressed by its
  terminal handle (`term_…`), not its session id. The terminal shows a notice
  and the agent reads the mail with
  `"$ORCA_CLI_COMMAND" orchestration check --terminal <handle>`. That mailbox
  is lost when the terminal closes.

Claude Code: `SendMessage` reaches the subagents of this session and other
Claude sessions that `ListAgents` shows; it reaches no other harness.

## Coordinate a Run

A Run is Orca's record of the work one session, its coordinator, has
dispatched. Each piece of work is a Task, and each attempt at it is a
Dispatch: a worker, which is a child session that Orca supervises and whose
report comes back to the coordinator as mail.

```bash
"$ORCA_CLI_COMMAND" orchestration run-create --objective '<goal>' --json
"$ORCA_CLI_COMMAND" orchestration worker-start --spec-file <brief-file> \
  --task-title '<title>' --worktree new-child --name <name> --base-branch <ref> \
  --agent <harness-id> --model <model-id> --effort <level> --json
```

- `result.dispatchId` of the start names the worker in every command below.
  `result.workspace` ends in the absolute path of its worktree and names no
  branch; `git worktree list` shows the branch at that path.
- `--worktree new-child` creates a worktree under this one. For a worktree
  that exists, pass `--worktree path:<absolute-path>` and leave out `--name`
  and `--base-branch`, which are refused there.
- Orca puts a preamble before the brief that tells the worker how to ask,
  escalate and report.
- If the reply is lost, look for the title in `task-list` before starting
  again, since a second start is a second worker.
- Wait by ending your turn: each report, question and escalation arrives as
  a message that starts the next one. `orchestration check` takes the mail
  itself, so a poll with it leaves nothing to wake you.

Read the state of the Run, and one worker:

```bash
"$ORCA_CLI_COMMAND" orchestration task-list --json
"$ORCA_CLI_COMMAND" orchestration worker-list --json
"$ORCA_CLI_COMMAND" orchestration worker-read --dispatch <dispatch-id> --limit <n> --json
"$ORCA_CLI_COMMAND" orchestration worker-show --dispatch <dispatch-id> --json
"$ORCA_CLI_COMMAND" orchestration brief --dispatch <dispatch-id>
```

- `task-list` gives each Task's title and status, and its `dispatchId` only
  while the Task runs. `worker-list` gives each Dispatch's `taskId`, which
  links the two afterwards, its `state`, `liveness` and `workspace`, and
  while it runs its `agent`: the harness id, then `/<model-id>` when a model
  was named. A session that does not coordinate the Run adds `--run <run-id>`.
- A finished worker's `state` reads `succeeded` while its `liveness` can still
  read `live`, until Orca releases it on its own at the row's
  `autoReleaseAt`, about two minutes after its report. A worker started with
  `--worktree new-child` is kept open instead: its receipt says `keptOpen`
  and its `terminalState` stays `retained`.
- `worker-read` returns the worker's newest output and works after it has
  finished. Its `result.provider` is the worker's harness id.
- `brief` prints the preamble and the brief as the worker received them.

Send a worker a correction, more context or follow-up work:

```bash
"$ORCA_CLI_COMMAND" orchestration send --to dispatch:<dispatch-id> \
  --subject '<title>' --body-file <path> --json
```

- It reaches a running worker as mail and reopens a finished one where it
  was. Leave `--type` out, since a finished worker refuses `question`.
- A follow-up to a finished worker is a new Task, titled by `--subject`, with
  a new Dispatch. `result.handedOnTo` in the old one's `worker-show` names it.
- Answer a worker's question with `orchestration reply`, as in "Message
  another session".

A worker that stops without reporting arrives as an `escalation` with a
`stopReason`:

- `needs-input`: the worker waits on a permission prompt, and the message
  carries its approval id. The owner sees the same prompt and the first
  answer wins, so leaving it alone leaves it to the owner.

  ```bash
  "$ORCA_CLI_COMMAND" orchestration approve --dispatch <dispatch-id> --prompt <approval-id> --reason '<why>' --json
  "$ORCA_CLI_COMMAND" orchestration deny --dispatch <dispatch-id> --prompt <approval-id> --reason '<what to do instead>' --json
  ```

  `approve` works only where the owner's Orca settings let coordinators
  approve, and the message shows the command only then. The reason given with
  an approval reaches the worker as a message.
- `finished`: the worker ended its turn, so it is waiting and not gone, and
  the mail it waits for starts its next turn. The same worker can escalate
  this way more than once.
- `lost`: the worker may still be running. Read `worker-show`, and while its
  `liveness` is `unverifiable` report the uncertainty instead of starting a
  second worker.
- `exited`: the worker is gone. `worker-start --task <task-id> --retry-of
  <dispatch-id> --json` starts a new one on the same Task, in the same
  worktree and on the same harness.

Take over a Run another session coordinated:

```bash
"$ORCA_CLI_COMMAND" orchestration run-use --id <run-id> --json
```

It makes this session the Run's coordinator and lets go of any other Run it
held. If a `send` to a worker the earlier coordinator started is refused with
`consumer_fenced`, start a new worker in that worker's worktree.

## Learn your own session id

```bash
echo "$ORCA_AGENT_SESSION_ID"
"$ORCA_CLI_COMMAND" agent show "orca_session_id:$ORCA_AGENT_SESSION_ID" --json
```

The first line is the id others send to, prefixed with `orca_session_id:`.
The second adds `result.places[]` with this session's `title`, `workspace`
and `worktreeId`. `"$ORCA_CLI_COMMAND" worktree current --json` gives the
worktree's `path` and `branch`.

## Learn your own harness, model and effort

Your harness id is `result.places[].agent` of the `agent show` above. Orca
names no model or effort there, so read them from what your harness tells you:

| Harness | Model id | Effort |
|---|---|---|
| Claude Code | "The exact model ID is" in the system prompt | `echo "$CLAUDE_EFFORT"` |
| Antigravity | the latest `Model Selection` change in the conversation: match the whole selection against `label` in `agent models` first (for entries such as `Orchestrator (Neon)` whose label itself holds brackets); otherwise match the name before the brackets, as in `Gemini Neon (High)`, and for `(XHigh)` add `-xhigh` to its id, as in `gemini-4-neon-xhigh` | none when the whole selection matched a `label` or ended in `(XHigh)`, otherwise the word in brackets, in lower case |
| OMP | `Model:` in the system prompt | `Reasoning effort:` at the top of a message, absent in some sessions |
| OpenCode 2 | `Model ID:` in the system prompt | not needed: the launch refuses `--model`, and `--effort` with it |

A system prompt can also give the effort as a number, which `--effort` does
not take. Leave out the flag of anything you cannot read.

## Learn your role

```bash
"$ORCA_CLI_COMMAND" orchestration run-current --json
echo "${ORCA_TERMINAL_HANDLE:-unset}"
```

| `result.runId` | `ORCA_TERMINAL_HANDLE` | You are |
|---|---|---|
| a Run id | any | the coordinator of that Run |
| `null` | starts with `structworker_` | a worker |
| `null` | anything else, or unset | neither |

No variable carries a worker's Dispatch id. Read it from the worker list,
which holds other workers too: yours is the `result.workers[]` row whose
`terminal` equals `$ORCA_TERMINAL_HANDLE`, and its `dispatchId` prints your
brief again.

```bash
"$ORCA_CLI_COMMAND" orchestration worker-list --json
"$ORCA_CLI_COMMAND" orchestration brief --dispatch <dispatch-id>
```

## Pick a tier from the roster

The owner's file `~/.agents/roster.toml` says which harness, model and effort
each kind of work goes to. Read it before starting a child session or a
worker, and put the tier's fields in that command.

```toml
[standard]
agent = "<harness-id>"
model = "<model-id>"
effort = "<level>"

[[review]]
agent = "<harness-id>"
model = "<model-id>"
effort = "<level>"

[[orchestrator]]
agent = "<harness-id>"
model = "<model-id>"
effort = "<level>"
```

| Tier | Work it takes |
|---|---|
| `heavy` | a ticket on a protocol, a wire format or a state machine, or across many files |
| `standard` | an ordinary ticket |
| `mechanical` | a rename, a table edit, a doc line |
| `research` | a rigorous quantitative or scientific study |
| `ideation` | strategy ideas, open-ended exploration |
| `merge` | merging one ticket, building, running its check, cleaning up |

- `agent`, `model` and `effort` are the values of `--agent`, `--model` and
  `--effort`. Leave out the flag of a field the tier or entry does not have:
  some harnesses refuse `--model` at launch and use their own configured
  model.
- The reviewer of any work is the first `[[review]]` entry, in file order,
  whose `agent` differs from the author's, because a model shares its own
  family's blind spots. A worker's harness is `result.provider` of its
  `worker-read`; your own is in "Learn your own harness, model and effort".
- The `[[orchestrator]]` entries, in file order, are what a session that
  coordinates a Run runs on. The first is the default, and the rest are the
  other choices a hand-off offers the owner.
- With no roster file, no table for the tier, no review entry that fits or no
  orchestrator entry, use your own harness with no `--model` or `--effort`,
  and say so once, in your first report to the owner.

## Create and remove a worktree

```bash
"$ORCA_CLI_COMMAND" worktree create --name <name> --json
"$ORCA_CLI_COMMAND" worktree rm --worktree path:<absolute-path> --delete-branch --json
```

- Create branches from the repository's default base; `--base-branch <ref>`
  picks another and `--branch <name>` names the branch. Without `--agent` no
  session starts in it.
- Remove stops every session in that worktree, then deletes it.
  `--delete-branch` deletes the local branch only when it is merged into its
  base, and `result.branchDeleteOutcome` says what happened: without the
  flag it is `skipped` and the branch stays. `--run-hooks` runs the
  repository's archive script first.
- `--worktree current` is refused; the error prints the selector to pass.
  Uncommitted files block the removal unless `--force` discards them. An
  untracked file is one of them, and the error names it; a gitignored file
  does not block and is deleted with the worktree.
- Removing a parent promotes its children to top-level; it does not remove
  them.
- Nothing closes a chat tab from the CLI. A finished session's tab stays
  until its worktree is removed or the owner closes it.

Claude Code: `EnterWorktree` creates a worktree under `.claude/worktrees/`
and moves this session into it, and `ExitWorktree` leaves it. Orca lists such
a worktree as another tool's, with no parent, and shows it only where the
project's setting for other tools' worktrees allows. Inside Orca use the
commands above, which record the new worktree as this one's child.

## Spawn an in-harness subagent

A subagent runs inside this session's harness and reports back to it. Orca
has no command for one, so this is the native tool or nothing. A subagent
cannot run a different harness: for that, start a child session.

| Harness | Tool | Own worktree | Model per call |
|---|---|---|---|
| Claude Code | `Agent` | `isolation: "worktree"` | `model`, `effort` |
| Antigravity | `invoke_subagent` | `Workspace: "branch"` (also `inherit`, `share`) | `Model`, Gemini models only |
| OMP | `task` | none unless `task.isolation.enabled` is set in its settings | none, `tasks[].agent` picks a kind and each kind has its model |
| OpenCode 2 | `subagent` | none | `model` |

Where the tool gives no worktree, either keep the subagent read-only or create
a worktree with the section above and name its absolute path in the prompt.

## Ask the owner a question

Orca has no command for this, and every harness has a tool. In an Orca chat
each one shows the owner a form and waits for the answer:

| Harness | Tool | One question holds |
|---|---|---|
| Claude Code | `AskUserQuestion` | `question`, `header`, `options[]`, `multiSelect` |
| Antigravity | `ask_question` | `question`, `options[]`, `is_multi_select` |
| OMP | `ask` | an `html` form |
| OpenCode 2 | `question` | `question`, `header`, `options[]`, `multiple` |

Give the options and say which one you recommend. A session that lists none
of these puts the question last in its reply, with the options and the one it
recommends, and ends the turn.

A child session whose owner is not watching its tab sends the question to the
session that started it, with `--type question` from "Message another
session", and ends its turn; the answer arrives as mail.

## Read another session's transcript

```bash
"$ORCA_CLI_COMMAND" agent read orca_session_id:<id> --limit <n> --json
```

- `result.entries[]` holds the newest `<n>` entries, 20 by default and 100 at
  most. Reading never wakes the session, and works after it has finished.
- `result.state` of `working` means the last turn is unfinished and its reply
  may be missing; an absent `state` means unknown, never done.
- To find which session said something:
  `"$ORCA_CLI_COMMAND" search "<text>" --json`.

## Keep a task list

Orca has no private task list; its `orchestration task-*` commands record the
dispatches of a supervised Run and are not for notes. The steps of your own
work go in the harness's task tool, which every harness has:

| Harness | Tool | Shape | Present |
|---|---|---|---|
| Claude Code | `TaskCreate`, `TaskUpdate`, `TaskList`, `TaskGet` | one call per task, `subject` and `description` | only with `CLAUDE_CODE_ENABLE_TODO_TOOLS=1` |
| Antigravity | `update_steps` | `steps[]` of `title` and `status` | always |
| OMP | `todo` | `op` of `init`, `start`, `done`, `append`, `rm`, `drop` or `view` | always |
| OpenCode 2 | `todowrite` | the whole `todos[]` of `content` and `status` on every call | only with `experimental.todo: true` |

Orca starts Claude Code without a terminal, where it leaves its task tools out
unless the variable is set; the `env` block of `~/.claude/settings.json` sets
it for every session. The OpenCode 2 key goes in its `opencode.json`.
