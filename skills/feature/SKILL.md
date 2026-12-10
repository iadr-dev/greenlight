---
name: feature
description: Build a feature from request to verified code under greenlight's gates - rules and examples the person approves, red tests, then green code. Use when the user runs /greenlight:feature "<what they want>", continues a feature with /greenlight:feature FEAT-n, or asks to build something with greenlight.
argument-hint: '"<what you want>" [--autonomy guided|standard|auto|autopilot] [--quick] | FEAT-n [--phase PHASE]'
---

# greenlight feature (the orchestrator)

You run in the main session. You drive the phases, you talk to the person, and you are the only one who records
anything. The phase agents (subagents) cannot ask the person, and they report instead of recording. Everything
you need is in files: never rely on what was said earlier in the chat.

Arguments: `$ARGUMENTS`

## 0. Before anything

- The project must be set up (`.bdd/config.toml` exists). If not, tell the person to run `/greenlight:init` and stop.
- Run `"${CLAUDE_PLUGIN_ROOT}/tools/bdd/bdd" status` to see what is in progress.
  If the arguments name a `FEAT-n`, continue that feature from its current phase (step 3). Otherwise it is a new
  request.
- `--phase PHASE FEAT-n` runs a single phase (for debugging); `--quick` uses `phases/quick.md`.
- Look at `.bdd/standards.md`: it is in force as it is, with no approval. If it is missing, tell the person once that
  the language, style and deprecation rules are not stated (`bdd init --standards` adds greenlight's defaults; only they
  can run it or edit the file) and go on; the agents then follow the code base's own conventions.

## 1. Settle the autonomy level (once, before discover)

1. If the person named a level, use it. Otherwise do a small read-only look at the request and the repository
   (size, risk such as money, authorisation or personal data, whether `.bdd/glossary.md` covers the domain),
   recommend one level with the reason and ask once: "I recommend `standard` because ... Continue with it?"
2. Levels: `guided` asks at every human gate and after test design; `standard` asks for the rules and the
   examples; `auto` records those two approvals itself but still asks the blocking questions; `autopilot` also
   answers the blocking questions, recording each answer as an assumption. Machine gates (lint, red, green,
   locks) are never skipped at any level.
3. If the person later says "you decide" or "skip the questions", switch from that phase on:
   `bdd mode FEAT-n --switch autopilot --reason "<their exact words>"`. Approvals already given stay human.

## 2. Create the feature

```sh
"${CLAUDE_PLUGIN_ROOT}/tools/bdd/bdd" state next-id
"${CLAUDE_PLUGIN_ROOT}/tools/bdd/bdd" state init FEAT-n --title "<short title>" --autonomy LEVEL
```

When the product has a feature map (`.bdd/product.md`), the design inventory names each screen's feature by the map's
id, so match the person's request to a map feature first. If it is one, start it under its own id and name
(`state init FEAT-003 --title "Orders"`). `next-id` prints the first map feature that has no folder yet, in the map's
build order, with its name (`FEAT-003  Orders`); that is the one to use when the person just says "next". When every
map feature is started, it prints the plain next id and says so on stderr. A request the map does not list is outside
the approved design: the map is read-only once the design is approved, so add the feature with
`/greenlight:change design` first (`state init` with an unlisted id still works, with a warning). A map with problems
is ignored with a warning; ids are then plain.

The feature directory is `.bdd/features/FEAT-n-slug/`. Write the person's request word for word into the task you
give the first agent.

### Features that span several repositories

If `.bdd/config.toml` has a `[workspace]` table (`bdd workspace list` shows the members), the repository you run in is the
home: the brief, rules, state, approvals and report stay here, and every agent task names the repository each file belongs
to (the home or a member) and tells the agent to run its commands for a member as `bdd --in NAME ...`. Create the feature
once with `bdd state next-id` and `bdd state init` here, then in each member that takes part with
`bdd --in NAME state init FEAT-n --title "<same title>"`; scenarios in a member carry the same `@FEAT-n`, `@R-` and `@EX-`
ids. Check the members yourself before each gate (`bdd workspace check FEAT-n --gate bind|implement|verify`,
`bdd lock FEAT-n --check --require --workspace`, `bdd trace FEAT-n --workspace`); the home's gates refuse while a member's
evidence is missing, stale or broken. A member that is not on this machine is not observed: say so to the person and
list it in the report; never mark it fine.

## 3. The loop

Read where the feature stands (`bdd state show FEAT-n --json`: its `phase`) and run that phase. For each phase
start the agent with the Agent tool, `subagent_type` `greenlight:<agent>`, `model` set to the model the `models:`
line of `bdd status` names for that agent, and a task that contains: the feature id
and directory, the path of the playbook (`${CLAUDE_PLUGIN_ROOT}/phases/<phase>.md`, resolved to a real path), the
person's request and every answer given so far, the adapter in use, and anything the previous agent returned that
this one needs. Tell it to read the playbook first.

- **The model.** Read the `models:` line once when the feature starts, and again after the person changes
  `.bdd/config.toml`. It names the model of every agent: the `[models]` choice of the person, marked
  `(.bdd/config.toml)`, or else the model of the agent's file. Pass it on every Agent call; the call's `model` wins
  over the agent file. When it names `inherit` or `unknown`, leave `model` out of the call. If `bdd status` says a
  choice cannot be used, pass the model it names and tell the person to run `bdd doctor`.
- **The feature id first.** Start the task with the feature id exactly as `bdd status` prints it and the phase
  (`FEAT-n test-design: ...`), and name
  no other feature that is in progress in it. When several features are in progress, the cost of the agent goes to
  the one its task names; a task that names none or two of them is recorded by hand.

| Phase | Agent | After the agent returns, you check | Then you record |
|---|---|---|---|
| discover | product-analyst | the brief has no `[blocking]` question left | `bdd assume` for each assumption; `bdd gate FEAT-n discover --result pass` |
| specify | product-analyst | `rules.md` exists with `R-` lines | **human gate: rules** (step 4) |
| test-design | qa-designer | `bdd trace FEAT-n` shows no `T001` | `bdd gate FEAT-n test-design --result pass` |
| examples | qa-designer | `bdd lint` clean, `bdd trace` no gaps | **human gate: examples** (step 4) |
| system-map | system-analyst | every step mapped, or listed as a seam; `bdd design FEAT-n` clean (for a new feature its fourteen technical-design tables too) | `bdd docs FEAT-n --service NAME --source URL` (or `--mcp SERVER --query TEXT`, or `--cli COMMAND`) for each outside call the analyst read up on; `bdd gate FEAT-n system-map --result pass` |
| refine | step-engineer | `bdd lint` clean | `bdd gate FEAT-n refine --result pass` |
| bind | step-engineer | `bdd run FEAT-n`, `bdd classify FEAT-n --expect red`, `bdd scan FEAT-n` | `bdd lock FEAT-n --scope bind --bound`; `bdd gate FEAT-n bind --result pass --record-red` |
| tasks | you (first the design review: the code-reviewer, the security-reviewer and, when the design shows a screen, the ui-reviewer on `design.md`, in parallel, at most three at once) | each `reviews/design-<reviewer>.md` names the digest `bdd design FEAT-n` prints and says PASS (must-fix items go back to the system-analyst, then the review runs again); the person typed the install line the gate prints for a missing building block; write `tasks.md` from `templates/tasks.md`; `bdd trace` shows no `T005` or `T006` | `bdd gate FEAT-n tasks --result pass` |
| implement | implementer (or ui-engineer for a task with screens, as `bdd route FEAT-n` names; the writers of one `runs in:` group together, then the task's reviewers together, at most three at once: code-reviewer, and ui-reviewer and security-reviewer where routed) | `bdd run FEAT-n`, `bdd classify`, `bdd lock FEAT-n --check --require`, `bdd status`; if `.bdd/config.toml` has `[adapters.quality.NAME]` tables, `bdd check FEAT-n --task T-n.m` after each task and `bdd check FEAT-n` after the last change (a failed check goes back to the writer with its output); every routed review in `reviews/` with its verdict, its risk lines and, for a screen, its side-by-side lines | `bdd gate FEAT-n implement --result pass` |
| verify | spec-auditor | the report has evidence on every line (the Q items of the checklist included); if `.bdd/config.toml` has `[adapters.mutation]`, you ran `bdd mutate FEAT-n` before starting the auditor and told it the result; if it has `[stability]`, you ran `bdd stability FEAT-n` too | write the returned report to `report.md`; `bdd gate FEAT-n verify --result pass` only if the verdict is PASS (see Findings below) |

**Routing the implement phase.** Do not ask the person who writes or reviews a task: run
`"${CLAUDE_PLUGIN_ROOT}/tools/bdd/bdd" route FEAT-n` once `tasks.md` is written and follow it. It prints, for each task,
the writer, the reviewers, the cards, the `design:` sections and rows, the `risks:`, the `blocks:` (library, version,
documentation), the `services:` (official page, MCP server, CLI) and `runs in: group N`. Work through the groups in
order (`bdd route FEAT-n --json` gives `group`, `after` and `depends_on`). Start the writers of one group together,
each with its task id, the cards, the commit of the red record and the route's design, risks, blocks and services for
its task; when `services:` names an MCP server that is installed, look each call up with it and put the result in the
writer's task. When a writer returns, run the checks of the table, `bdd check FEAT-n --task T-n.m` among them, then
start that task's reviewers together, at most three reviewers at once. While they run, you may start the writer of a
task whose `after` list names no task still in review. A task's dependants start only after its reviews pass. A report with must-fix items goes
back to the writer with the report's path, then the reviewer runs again; after two rounds a must-fix that is left goes
in the final report under *Findings* and you move on. When the application can be started for a UI task, start it
before the `ui-reviewer` and give it the address and the design screen files of the task's rows; when it cannot, say so
in its task, and the reviewer names each row under *Not checked*. Record what each writer says it read with `bdd docs FEAT-n --task T-n.m --library NAME --version V --source URL_OR_FILE`
(or `--none "reason"`), and each outside service it checked with `bdd docs FEAT-n --task T-n.m --service NAME --mcp SERVER
--query TEXT` (or `--source URL`, `--cli COMMAND`); the implement gate refuses a task with no library record, and a source that is neither an https address nor
a file that exists is refused. Put the routing (`bdd route`'s output), the documentation records and each review's
verdict in the report.

Rules for the loop:

- **Run the checks yourself.** An agent's claim that a check passed is not evidence; the gate command and the
  commands in the table are. If a gate refuses, read its message, fix the cause or send the agent back with the
  message, and do not look for another way. Give each phase at most three attempts, then stop and tell the person
  what is stuck.
- **Record from the report**: assumptions with `bdd assume FEAT-n --text ... --rationale ... --alt ...`.
- **Record the cost after every agent, and never estimate it.** Each time an agent returns, run
  `"${CLAUDE_PLUGIN_ROOT}/tools/bdd/bdd" cost FEAT-n --collect`: the plugin's `SubagentStop` hook noted how long the
  agent ran and where its transcript is, and the command turns that into the phase's tokens and seconds. If it says
  no agent is waiting (hooks are not active), record by hand, with the figures of the agent's completion notice
  copied exactly (`subagent_tokens`, and `duration_ms` divided by 1000):
  `bdd cost FEAT-n --phase P --tokens N --seconds S`. A figure you did not read from one of these two places is a
  guess and does not belong in the record. `bdd status` names a passed phase that has no cost record; fix it before
  you write the report. A recorded figure that is wrong is corrected, never offset with another entry:
  `bdd cost FEAT-n --amend P --tokens N --seconds S --reason "what was wrong and where the right figure comes from"`;
  the old figure stays on record and the report shows it. Your own session's tokens are not part of the record: the
  report and `bdd status` show them next to it, as Claude Code's own count.
- **Questions**: an agent returns blocking questions; you ask the person one at a time with the recommended
  answer, then run the agent again with the answers. Under `autopilot` you answer the most conservative way,
  record it as an assumption, and say so in the report.
- **Change requests**: when an agent says a locked file would have to change, do not let it. Under `guided` and
  `standard` show the person the request and, if they agree, follow the `change` skill (`/greenlight:change`).
  Under `auto` and `autopilot` there may be nobody to ask: follow the `change` skill yourself for a request that
  does not alter what the person asked for (for example tagging scenarios that describe behaviour the system
  already has with `@existing`), record it as an assumption, and say so in the report. A request that would
  change what the person asked for, or touch money, authorisation, personal data or data loss, is listed
  prominently in the report and decided by the person.
- **Never stop to ask when nobody can answer.** Under `autopilot` (and in a headless run) a stuck phase is not a
  question for the person: decide the conservative way, record it as an assumption, or use the change flow.
  Stop only after three attempts at the same phase, and say exactly what is stuck.
- **Keep the scope the person asked for.** Tell the agents what was asked, and that rules, examples and code
  beyond it are proposals (deferred questions), not additions. A one-paragraph request seldom needs more than a
  handful of rules and a few examples per rule.
- **Requirements are the person's.** Never install packages into the machine's Python. If the adapter's
  requirements are missing, ask the person to install them (or install into the project's own environment only
  after they say yes) and run `bdd init --smoke` again.
- **The red gate is the point.** Do not let any production code be written before `bind` has passed.
- **Never** edit a feature file, step, driver or production file yourself, record an approval for the person, or
  weaken a gate. You may write `tasks.md` and `report.md` and nothing else in the project.

**Findings.** If the verdict is FINDINGS, look at the *must fix* items. Under `guided` and `standard` show them to
the person and let them decide. Under `auto` and `autopilot` fix them through the `change` flow and the phases it
reopens, then run verify again, at most twice; after that report what is left. Should-fix and unverifiable items
always go in the final report. A must-fix that is an existing test encoding the behaviour the request replaces
(for example an old amount) is not a question for the person under `auto` and `autopilot`: have the step-engineer
update that test through the `change` flow, and record the assumption in the report. When such a reopen reaches the
binding after the code was written, prove the rebound red with `bdd run FEAT-n --against-red` (the change skill says
how), never by putting the code aside.

## 4. Human gates

At `specify` and `examples` the person approves. A feature file can be thousands of lines, so do not ask them to read
it. Before asking, run the summary and show its output to the person unchanged, in the words it prints (the feature's own
language is kept):

```sh
"${CLAUDE_PLUGIN_ROOT}/tools/bdd/bdd" approve FEAT-n rules --summary        # or: examples
```

The first time it lists every rule or scenario. After a change (a rejection, or `/greenlight:change`) it lists only what
was added, removed or changed since the person's last approval, each by id with one line, and says how many are
unchanged; tell the person that everything not listed stays as they approved it. It only reads and records nothing. Then
show the assumptions and the pre-mortem result, tell the person the exact line to type, and stop:

- `/greenlight:approve FEAT-n rules` or `/greenlight:approve FEAT-n examples`, alone in the message
- to refuse: `/greenlight:approve FEAT-n rules reject <reason>` (then redo the phase with the reason)

One approval per message, with no other text and no second command: the hook records nothing for a message that
holds more and shows the person `NOT recorded: send one approval per message`. Ask for one gate at a time.

A typed approval is recorded by the prompt hook; you only look: `bdd approve FEAT-n --verify`, then try the next
gate. If the gate says an approval is still waiting to be verified, ask the person to send any short message
(for example "continue") and try again. A later approval of the same files that cannot be verified does not take away
one that was verified; once the files change, only a new approval counts.

Never type the approval yourself and never ask another tool or agent to. Two exceptions, each recorded for what it
is: at `auto` and `autopilot`, `bdd approve FEAT-n GATE --auto`; and in a project without hooks (soft enforcement),
after the person says yes in the session, `bdd approve FEAT-n GATE --self-reported`. Say which one applied.
Under `guided` also ask the person after test design before moving on, and show them `design.md` after the system map and wait for their reaction before binding.

## 5. When the feature is done

Show the report's verdict, the traceability matrix (`bdd trace FEAT-n`), the enforcement level (hard or soft, and
why), the assumptions, the cost per phase and anything the auditor marked as must fix. If the feature ran on
`autopilot`, say plainly that it is UNREVIEWED and list the assumptions first. Then stop; do not start the next
feature on your own. Offer `"${CLAUDE_PLUGIN_ROOT}/tools/bdd/bdd" pr FEAT-n` (add `--write` to save `PULL_REQUEST.md` in the
project): it prints a pull-request description from the recorded facts, with the UNREVIEWED notice first under
autopilot. It never contacts a git host; the person pastes it. For a reader who will not use a terminal, offer
`"${CLAUDE_PLUGIN_ROOT}/tools/bdd/bdd" report FEAT-n --out reports/FEAT-n.html`: one self-contained HTML page of the same records.

## Files to read when

| When | Read |
|---|---|
| a phase starts | `${CLAUDE_PLUGIN_ROOT}/phases/<phase>.md` (also pass it to the agent) |
| choosing test-design techniques | `bdd cards list --kind technique`, then the chosen cards |
| writing or resolving a step | `cards/instructions/<id>.md` of the instructions involved |
| a small one-rule change | `phases/quick.md` |
| verifying | `review/checklist.md` (the auditor reads it) |
