# Concepts

## The idea

A feature request becomes **rules** and **examples** that a person approves, then **red tests**, then **green code**.
People own the contract (what the feature must do); the AI does the mechanical work in between. Every step the AI
cannot be trusted with is a check done by a program, not by a prompt: the `bdd` command line.

## Identifiers and traceability

Every feature, rule and example carries a tag that is the same in the notes, the Gherkin and the tests:

| Tag | Meaning | Example |
|---|---|---|
| `@FEAT-n` | the feature | `@FEAT-007` |
| `@R-n.m` | a business rule | `@R-007.1` |
| `@EX-n.m.k` | an example (scenario) of that rule | `@EX-007.1.2` |

`bdd trace FEAT-n` prints the matrix rule → examples → tasks → tests and lists gaps (a rule without examples, an
example without a test).

## Phases and gates

Phases: discover, specify, test-design, examples, system-map, refine, bind, tasks, implement, verify, done.

- **Human gates** (`rules`, `examples`, and the product design once per project) are passed only when you type
  `/greenlight:approve`.
- **Machine gates** (discover, test-design, system-map, refine, bind, tasks, implement, verify) are passed by the
  orchestrator running `bdd gate`, which refuses unless the facts are true right now. Approvals are valid and
  unchanged. Locks are intact at implement and verify, and no integrity violation is open there. Discover waits for
  the approved design once the design stage has started. System map needs `bdd design` clean. Tasks needs a PASS from
  every design reviewer and a `Design:` and `Risks:` line on every task. Bind needs a valid red run. Implement needs
  every routed review with its risk lines and, when quality checks are configured, a passing run per task. Verify needs a green run. A feature
  started before the technical design or the task risks keeps the gates it had for those checks. The quality run at
  implement and verify and the wait for the approved design at discover apply to every feature.

## Red, then green

`bdd run FEAT-n` runs the feature's tests and records the result. `bdd classify` sorts every failure:
a failure for the intended reason (an assertion, a missing seam) is an *expected failure*; a failure from a broken
test (import error, unmapped step) is a *test defect* and blocks the gate. A scenario that passes before
implementation must be tagged `@existing` (the behaviour is already there) or it blocks. The run that proved the red
is kept as evidence and later runs cannot replace it.

The bind gate's `--record-red` also keeps a snapshot of the production source at that moment: a commit object under
`refs/greenlight/red/`, made without touching your index, branch or working tree, that includes changes you had not
committed. It matters when an example changes after the code was written (an audit finding, a change you ask for): the
rebound tests must still be shown to fail without the feature's code, and in the project they cannot, because the
code is there. `bdd run FEAT-n --against-red` runs them in a temporary git worktree of that snapshot, with today's
feature files, steps, drivers and plumbing laid over it (production files always come from the snapshot), and the bind
gate accepts that run and keeps the first red as the feature's red. Installed dependency folders (`node_modules`,
`.venv`, `venv`; at the project root and up to 4 folders below it, such as `tests/node_modules`) are linked into the worktree at the same path, not copied, except one that holds Next.js, which Turbopack cannot read through a link; build output never is. On Windows the link is a junction,
which needs no privilege (a symbolic link needs Developer Mode or an administrator); elsewhere it is a symbolic link.
If a folder cannot be linked the command stops before any test runs and names the folder, because tests run without
the project's installed packages prove nothing. The links are removed before the worktree, each one itself and never
its contents. The Python adapter's interpreter is taken from the project by its absolute path, so it does not depend on
the `.venv` link; a run command that names `.venv/...` relatively does.

## Mutation check (optional)

Green tests prove that code and tests agree, not that the tests would notice a wrong change. A project can enable a
mutation tool (`[adapters.mutation]`, see [adapters](adapters.md)); `bdd mutate FEAT-n` then mutates only the production
files the feature changed and the verify gate requires a current result at or above the threshold. It is the check that
answers code written to satisfy the tests instead of the rules. Off by default.

## Stability check (optional)

A scenario that passes in one run and fails in the next is flaky, and a green run of it proves little. A project can ask
for the check with `[stability] runs = 3` in `.bdd/config.toml` (2 to 50). `bdd stability FEAT-n` then reruns the feature
that many times (the first in the usual order, the others shuffled with fresh seeds when the adapter can), records every
run, and flags any scenario whose result changed. The verify gate requires a current result without a flaky scenario;
without the table nothing changes. The runs leave the last `bdd run` alone, so the gates still read the run they always
did. It shows that scenarios behave the same in the orders and repetitions tried; a rare race can still hide, and more runs
only make that less likely.

## Engineering standards and quality checks

Languages, frameworks and conventions differ too much for greenlight to carry rules of its own, so it leaves them to the
project:

- `.bdd/standards.md` (made by `bdd init`, or `bdd init --standards` in an existing project) states the language and
  toolchain version, style, clean code, architecture, security, quality rules and deprecation policy. It starts as
  greenlight's defaults and is in force as it is: nobody has to approve it, so a project whose person is not a
  programmer still gets them. You may edit it; agents cannot write it, and `bdd doctor` warns while it is missing. A
  placeholder left in it means what the project already uses (its manifests, lock files and tool configuration), never
  a tool to add. The implementer, the ui-engineer and the step-engineer follow it, and the auditor fails a feature whose code does not. The declared toolchain is the standard: a new project starts on the current stable release, an existing
  one is never upgraded silently, and an agent never upgrades or adds a toolchain, framework or dependency on its own.
- `[adapters.quality.NAME]` tables in `.bdd/config.toml` name the project's own tools (formatter, linter, type checker,
  a deprecation check). `bdd check FEAT-n` runs them without a shell, records the result, and the implement and verify
  gates require a current, passing result. Without the tables nothing changes. Deprecation warnings should be errors where
  the toolchain supports it; the practice card of each language names the switch.
- Practice cards for Python, TypeScript (with Expo and Next.js), Dart, Kotlin, Swift, Go and Rust list the toolchain commands,
  the deprecation switches and the usual pitfalls, and tell the implementer to read the library's current documentation
  rather than recall an API.
- The auditor's checklist (section Q) judges the diff against the standards, the recorded result and the documentation.

## APIs and databases

Interfaces and data outlive the code that first used them, so the engineering standards have an API section (schema file, versioning, error shape, pagination, authorization, idempotency) and a data section (engine, keys and constraints, types for money and time, indexes, soft delete and retention, migrations, no query per record). The system map copies the contract from the project's schema file and draws the affected tables in the design view's ER diagram, so you see keys and relations before binding. The `data` profile adds one vocabulary instruction, `{operation} ran at most {count:int} queries`: a scenario that seeds several records and limits the queries makes an N+1 problem a failing test before the code exists. The practice cards `api-design`, `database-schema`, `database-migrations`, `database-performance` and `database-engines` hold the detail, and the auditor's checklist section D judges the contract, the migrations, the schema, the query counts and bounded results.

What this proves is narrow and stated plainly: a query count shows "no query per record here", a query plan shows that a query can use an index, a migration lint shows known risky statements. None of it shows how the system behaves with production volume or load; load testing is outside what greenlight checks.

## Locks

Approving the examples locks the feature files; passing the bind gate locks the feature's own steps and drivers
(`bdd lock FEAT-n --scope bind --bound`). The shared test plumbing (the adapter's support files and the drivers and
steps it ships) is locked once for the project in `.bdd/plumbing.lock.json`, so binding the next feature never reopens
the one before it; changing the plumbing is its own change (`bdd unlock --plumbing`, `bdd lock --plumbing --reason`),
after which every bound feature reruns its scenarios once (D65). A changed locked file blocks the implement and verify
gates. The implementer and the ui-engineer can write production code but not tests.

Approving the product design locks the design folder, `.bdd/product.md` and `.bdd/architecture.md` for the project
(`.bdd/design.lock.json`). The guard refuses every agent and the orchestrator, a new file in the folder included. Only
`bdd change --reopen design` releases it.

## Adopting existing code

`/greenlight:adopt` describes behaviour the system already has. The feature has kind `adopt`: every scenario is tagged
`@existing`, the tests pass from the start, the bind gate pins the production source, and the implement and verify gates
refuse if a scenario is not `@existing` or the production source changed (`bdd adopt FEAT-n --check` shows why). Rules
state what was observed and cite where; code that looks wrong becomes a question for you, not a rule or a fix. An
adoption proves the behaviour is described, locked and traceable, not that it is right.

## Autonomy levels

| Level | Asks you |
|---|---|
| `guided` | at every human gate, after test design, and shows the design view before binding |
| `standard` | for the rules and the examples |
| `auto` | the two approvals are recorded automatically; blocking questions still come to you |
| `autopilot` | nothing; assumptions are recorded and the report is marked UNREVIEWED |

Machine gates are never skipped at any level. Switch with "you decide" in the conversation (recorded with your words).
The product design is approved by you at every level.

## Hard and soft enforcement

With hooks active (the normal case) enforcement is **hard**: a guard blocks writes to locked files and to the
approval and evidence data, the tripwire detects tampering by its effect after every tool call, and approvals are
verified against the transcript. Without hooks (for example Git for Windows is missing, or another tool runs the
skills) enforcement is **soft**: violations are detected after the fact, not prevented, and the report says so.
greenlight never presents soft enforcement as hard: `bdd doctor` warns about it, `bdd state show` and the report name it
with the reasons, and a self-reported approval says it was not verified by a hook.

There are three ways to install greenlight, and they differ in what is prevented:

| Install | Hooks | Enforcement |
|---|---|---|
| The plugin (`/plugin install greenlight@greenlight`) | yes | hard: the guard, the tripwire and the approval hook are active |
| `bdd install-skills claude` | no | soft: Claude Code runs the skills as `/greenlight-<skill>` but not the plugin's hooks |
| `bdd install-skills codex` or `agents-md` | no | soft: Codex and other tools run the skills or read the `AGENTS.md` block, with no hooks |

```sh
bdd install-skills claude       # skills under ~/.claude/skills (add --project for .claude/skills)
bdd install-skills codex        # skills under .agents/skills (add --user for ~/.agents/skills)
bdd install-skills agents-md    # a marked block in AGENTS.md for any tool that reads it
bdd install-skills codex --uninstall   # removes exactly what the command wrote, and the folders it leaves empty
```

All support `--dry-run`, never overwrite a differing file without `--force`, never write outside the target folder
or through a link, and tell the agent to leave approvals to you. `--uninstall` removes only files that carry the
installation note and the marked block (the file itself only when nothing else is in it). With no hook to record what
you typed, you set `enforcement = "soft"` in `.bdd/config.toml` and confirm in plain words; the agent records it with
`bdd approve --self-reported`; `enforcement = "hard"` refuses that. Run the locks check in CI (see [CI](ci.md)) to
catch afterwards what nothing prevents.

### Enforcement in Codex

Codex runs hooks too, from the person's own hook file, so greenlight can block and detect there. It cannot call the result
*hard*. In Codex the agent and you run as the same user in the same shell, and a hook is an ordinary command that anything
able to run commands could call with a made-up payload: nothing proves who typed an approval or that a gate was recorded
under a hook, and whatever an agent could have written (a session file, a log) proves nothing either. So:

- **Locks: hooks active, best effort.** `bdd install-hooks codex` shows the three entries it would add (before a tool runs,
  after it, and when you submit a prompt); `--apply` writes them into `~/.codex/hooks.json` (or `--project` for the repo's
  `.codex/hooks.json`) without touching your own entries, and `--uninstall` removes exactly those. Codex asks you to trust new
  hooks, once, in an interactive `codex` session (`codex exec` cannot ask, and until you have trusted them the hooks do not run).
  A refusal is a deny decision the hook prints for Codex, which a live session obeyed; exit status 2, as the documentation
  describes, did not stop a call there. Then shell commands and patches are checked against the locks, and text sent to a running command is allowed only as polling or as a very small set of answers (`y`, `n`, `yes`, `no`, `q`, a number of one to three digits, a single Enter): interactive input into long-running sessions is restricted inside projects, which is the price of failing closed, so run anything else as a normal tool call; the rest of the checks apply (every project a call
  touches, every reading of the command), Codex's own hook and settings files are watched by the tripwire, tools greenlight
  has not looked at are refused (list one you have checked in `[approvals] codex_allowed_tools`), and agents may not run
  greenlight's hook commands, start a nested `codex`, set `CODEX_HOME`, type `$greenlight-approve` through a tool, or write
  under Codex's home, its sessions or any `.codex` folder. The Claude Code guard refuses the same things.
- **Approvals typed in Codex** (`$greenlight-approve FEAT-001 rules`) are recorded with the grade `codex` and the origin
  `codex-unverified`. They are never accepted on their own: refused in a project that says `enforcement = "hard"`, and in every other mode unless you opt in with `[approvals] accept_codex = true` in `.bdd/config.toml`. The CI check (`bdd approve --check`) fails on one until that acceptance is committed, so a reviewer has to accept it (pull request review and branch protection). Accepted, they are labelled "codex, not provenance-verified" in status, the report and the pull
  request description, and never called verified.
  `bdd approve FEAT-001 --check` flags them for the reviewer, and what Codex's session file shows about them is kept as
  supporting evidence only. The guarantee is the committed record reviewed in CI and branch protection.
- **Grade:** a feature with work done in Codex is reported soft, with the reason (`/greenlight:status`, the report,
  `bdd doctor`). If your Codex keeps its home somewhere other than `~/.codex`, say where in `[approvals] codex_home`;
  greenlight never trusts the environment for that. Per-agent write limits do not exist in Codex, and the text checks on shell
  commands are best effort: a differently spelled command can get past them, which is what the tripwire, your deny rules and CI
  are for. The text checks are frozen: they will not grow into a complete shell parser. Known gaps include commands built
  up from variables or `eval`, scripts written first and run later, aliases or wrappers that run `codex` under another
  name, and projects that a command finds by searching rather than by naming a path. Also: a project is found from the paths a command names, not from the operand of `cd` or `git -C` or from a bare word that is a folder; glob spellings of Codex's state folder or session file names in shell text, glob or link spellings in the
  Claude Code guard's Codex-state check. Rely on the tripwire, your deny rules
  and CI (`bdd approve --check`, `bdd lock --check --require`) for those.

## The product and design stage

A person who has only a product spec starts with `/greenlight:init --product spec.md`. Before any feature, the stage
(`phases/design.md`) writes, once for the whole product:

- `design/PRODUCT.md`: the users, their jobs and the platforms, with what the spec leaves open;
- `.bdd/product.md`: the feature map, every feature with its id (`FEAT-001`), a one-line description, what it depends on
  and its build order;
- `.bdd/architecture.md`: the stack per surface, the layers, hosting and environments, authentication, the data store,
  the security baseline and threat model, observability, CI and delivery (from `templates/architecture.md`);
- the design folder: `DESIGN.md` with the design contract, `tokens.json` and `tokens.css`, the screen inventory
  (`inventory.md`, one row per screen with its id, states, feature, file and, optionally, its fields), `flows.html`,
  and `screens/*.html`, every state of every row in an element marked `data-screen="<id>" data-state="<state>"`.

`bdd init --product` starts the stage. It sets `.bdd/` up without an adapter, records `[design]` and the stage
(`.bdd/design-stage.json`, written only by the command line), and copies the starting feature map and architecture
from `templates/`. The adapter is chosen after the approval, because the architecture decides the stack. The designers
list the questions only the person can answer under *Open questions*, and the orchestrator asks them before the
approval.

`bdd gallery --check` checks that every row has a screen, its states and a feature of the map, that every screen file
named exists and shows every state of its rows, that the screens use the tokens, that the map's dependencies and build
order agree, and that every section of the architecture is filled in. The `ui-reviewer` reviews the design (real
product evidence, the design contract, every state, tokens and accessibility, two widths) and its report names the
design's digest. `bdd gallery` writes `design/gallery.html`: one page with every screen and state grouped by feature,
the flows and the gaps, which opens without a network and runs no script.

The person approves by typing `/greenlight:approve design`, verified against the session transcript like every
approval, and refused while a check finds a gap, while the review names another version, or while the page is not the
one `bdd gallery` builds now. `bdd approve design --summary` shows what is approved, and after a change only what
changed. The approval locks the design folder, the feature map and the architecture (`.bdd/design.lock.json`): the
guard refuses every agent and the orchestrator, a file added to the folder included. `bdd status` prints
`design: approved, locked`, each new feature's discover gate waits for the approved design, and `bdd route` names the
inventory rows of a UI task. An adoption does not wait, and a feature already past discover carries on.
`/greenlight:change design "..."` reopens it (`bdd change --reopen design`), which releases the lock and revokes the
approval. A project that never starts the stage has no design gate. In CI, `bdd approve design --check` fails unless
a started design stage is validly approved, and passes when the stage was never started.

The design review is the ui-reviewer's own: the guard lets only the ui-reviewer write
`.bdd/design-reviews/design-ui-reviewer.md` and records what it wrote, and where the hooks run the approval counts the
report only when its content is still that and Claude Code reported the agent as finished. Without hooks (soft mode)
the report is read as it is, and `bdd status` says the review is not checked.

## The technical design

In the system-map phase the system-analyst writes, below the Mermaid views of `design.md`, the technical design of the
feature: fourteen sections, each one table (`templates/design.md`).

| Section | What it decides |
|---|---|
| Design trace | each element of each screen row that names the feature (`bdd design FEAT-n --screens` lists them, with their fields) to its rule, API field and component |
| Building blocks | each field's standard, library or platform API, package and documentation (card `standard-values`) |
| External services | each SDK or API call, its quota, cost and failure behaviour, with evidence from what `.bdd/sources.toml` names |
| Architecture | where each new piece lives in the layers of `.bdd/architecture.md` |
| Patterns | the project's patterns to copy, each with a file that shows it |
| API contract | each endpoint's request, response, version and what older clients get |
| Data and performance | tables, migrations and their rollback, an index per query, a budget per operation |
| Security and privacy | an authorisation row per endpoint, validation, secrets, personal data and its retention, rate limits |
| Errors and resilience | every failure, what the person sees, retries and idempotency |
| State and offline | each screen's states, what is cached, offline and reconnect |
| Accessibility and language | labels, focus, contrast, text size, strings and locale formats per screen |
| Observability | the logs, metrics and traces that show it works, without personal data |
| Configuration and delivery | settings and secrets per environment, flags, the order of migrations on deploy |
| Test strategy | which levels test what beyond the scenarios |

A section that does not apply holds one row, `n/a` and the reason. `bdd design FEAT-n` checks the sections and the
system-map gate runs the same checks: it refuses a screen row that is not traced, a field with no building block, a
phone, country, currency, time zone, language or date without its standard, a source that cannot be opened or is a
version file, an outside call with no evidence recorded with `bdd docs FEAT-n --service`, a layer the architecture
lacks, a pattern whose example file does not exist, a query without an index, an operation without a budget, a
migration without a rollback, an endpoint without an authorisation row, endpoints with no rate limit decided, a screen
without its states or its accessibility row, and an empty section without a reason. Each message names the section and
the row.

The evidence for an outside call is the service's official page (on the site `.bdd/sources.toml` names), a lookup
through its MCP server or a documentation server (context7, microsoft-docs) when one is installed, or a run of its
command-line tool. The orchestrator records it from the analyst's report.

Before the tasks are written, the code-reviewer (architecture, patterns, API, data, performance), the security-reviewer
(threats, authorisation, races, rate limits, personal data) and, when the design shows a screen, the ui-reviewer (the
trace against the screens and the tokens) review `design.md` in parallel and write `reviews/design-<reviewer>.md` with
the design's digest. The tasks gate waits for a `PASS` from each on the design as it is now, and the implement and verify gates check the design and its reviews again, so a design changed after the review stops the code until it is reviewed again; must-fix items go back to
the system-analyst. Where the hooks run, a report counts only as its reviewer wrote it. The tasks and implement gates
name each building block that is not a dependency of the project with the one line the person types to add it; an agent
never installs a package.

A feature started before this version has no `technical_design` marker in its state and keeps the gates it had.

## Agents

Twelve agents do the work: two designers for the product and design stage (ux-designer and ui-designer), then
product-analyst, qa-designer, system-analyst, step-engineer, two writers of production code (implementer, and
ui-engineer for screens), three reviewers (code-reviewer, ui-reviewer, which also reviews the product design,
security-reviewer) and spec-auditor. Each has an explicit tool list and write permissions (the writers cannot touch tests, the reviewers write
only their report under `.bdd/`, the auditor cannot write at all). An agent that is not one of greenlight's (a built-in
one, your own, another plugin's) may write production code and `.bdd/` data but never the feature files or the steps.
They read files, never chat history, and report instead of recording; the orchestrator (`/greenlight:feature`) records
everything. Each agent runs on the model its file names. `[models]` in `.bdd/config.toml` names another for one agent
(`implementer = "opus"`; the Agent call accepts `fable`, `haiku`, `opus` and `sonnet`), the orchestrator passes it on every
call, `bdd status` prints the model of every agent, and `bdd doctor` reports a name it cannot use.

### Routing the code stage

`bdd route FEAT-n` decides, for each task in `tasks.md`, who writes it and who reviews it, from the steps its scenarios
use and the words of the rules it covers: a screen step sends the task to the ui-engineer and adds the ui-reviewer;
signing in, or a rule about money, credentials, access or personal data, adds the security-reviewer; the code-reviewer
reviews every task. It also names the cards to read. The orchestrator follows it without asking, each reviewer writes
`reviews/<task>-<reviewer>.md` with a verdict, must-fix findings go back to the writer (at most twice), and the
implement gate refuses while a routed review is missing. Each writer also states which documentation it read for each
task (the library, its version and a source anyone can open); the orchestrator records it with `bdd docs`, and the gate
refuses a task with no record and no stated reason.

### Building each task against its design

`bdd route FEAT-n` also says what each task builds against, so the writer does not have to find it:

- `design:` the sections of `design.md` the task builds, and the inventory rows of its screens (`screens:` gives each
  row's file and states). A section is named when it has rows and the task needs it: Architecture and Patterns for
  every task, API contract for an API task, Security and privacy for a security task, the screen sections for a UI task.
- `blocks:` each building block of the fields the task's trace rows name: the library, the package, the version a
  manifest of the project declares (or `not a dependency yet`) and its documentation.
- `services:` each outside service of the design that the task's rules name (every one, when they name none), with
  the official page, MCP server and CLI that `.bdd/sources.toml` gives. The writer checks each call against one of them,
  and the orchestrator records it with `bdd docs FEAT-n --task T-n.m --service NAME`.
- `risks:` the known risks the task's code must handle, from a fixed list: concurrent writes, retries and idempotency,
  rate limits, unmapped storage errors, authorisation, personal data, time zones and large lists. The words of the
  rules raise them (signing in raises concurrent writes, rate limits and authorisation), and so do the steps (a
  signed-in actor, a record, a clock, a query count) and, for a task with server code, the rows of the design's
  Security and privacy, Errors and resilience and Data and performance sections.
- `runs in: group N`: the order. A task waits for the tasks its `Depends on:` line names and for every earlier task
  whose `Areas:` overlap its own; tasks of one group may be built at the same time.

The orchestrator copies `design:` and `risks:` into each task's `Design:` and `Risks:` lines of `tasks.md` and may add
to them; a word that is not a known risk is gap `T010` of `bdd trace`. The code reviewer writes one line per risk,
`Risk <name>: handled in <file:line>`, `not applicable: <reason>` or `missing`, and the implement gate refuses a report
that leaves one out or says it is missing. The UI reviewer opens the built screen and the design screen side by side
at 375 and 1280 px with the chrome-devtools tools, saves both screenshots in `reviews/` and reports each difference in
layout, tokens and states; without the tools, it names each row under *Not checked*, and the gate refuses a report that
does neither. After every task the orchestrator runs `bdd check FEAT-n --task T-n.m`, and the implement gate waits for
a passing run of every task's own when quality checks are configured. A feature started before this version has no
`against_design` marker in its state and keeps the gates it had; `bdd route` still prints the derived lines, with one
note that `tasks.md` lacks them.

### A task in tasks.md

The orchestrator writes `tasks.md` from `templates/tasks.md` after the red gate. Each task has these lines.

```text
## T-007.1 Volume discount on order placement

Covers: EX-007.1.1, EX-007.1.2, EX-007.1.3
Areas: app/orders/service.py, app/orders/api.py
Depends on: none
Design: Design trace, Building blocks, Architecture, Patterns, API contract, Data and performance, Security and privacy, Errors and resilience
Risks: concurrent writes, retries and idempotency, rate limits, unmapped storage errors, authorisation, large lists
Size: S
```

`Covers` names the examples the task turns green, and every example belongs to exactly one task. `Areas` names the
files or modules it touches, and `Depends on` the tasks it waits for. `Design` names sections of `design.md`, then
inventory row ids after a `;` for a task with screens. `Risks` names known risks only, or `none`. Both lines may add to
what `bdd route` derives and never remove from it. The tasks gate refuses a task without them. The
[example feature](examples/order-discounts) shows a whole `tasks.md`.

### How reviews work

Every review is a file with a verdict, `PASS` or `FINDINGS`, written only by its reviewer.

| Review | Reviewer | File |
|---|---|---|
| The product design, before you approve it | ui-reviewer | `.bdd/design-reviews/design-ui-reviewer.md` |
| The technical design, before the tasks | code-reviewer, security-reviewer, and ui-reviewer when the design shows a screen | `reviews/design-<reviewer>.md` in the feature folder |
| Each task, after its scenarios are green | code-reviewer always, ui-reviewer and security-reviewer when `bdd route` names them | `reviews/<task>-<reviewer>.md` |

A design review names the digest of the design it read, so a changed design needs a new review. Must-fix items go back
to the agent that owns the file and the review runs again. A task's review runs at most twice, and a must-fix item
that is still open goes into the final report under *Findings*. The code review answers each risk of its task in one line. The UI review lists a *Side by side* pair of
screenshots per screen row and width (`<task>-<row>-<width>-built.png` and `-design.png` in `reviews/`), or names the
row under *Not checked* with the reason. Where the hooks run, a report counts only as its reviewer wrote it, and a task
review is sealed with the hashes of the code it read, so a review older than the code is refused. The auditor's
checklist items Q6 to Q11 (`review/checklist.md`) check the reviews, the design trace, the building blocks, the
outside calls, the budgets and the risks.

## Features across several repositories

When one feature needs work in more than one repository (an API and a web app, a library and its consumers), one
repository is the home: it holds the brief, the rules, the approvals and the report. The others are listed in the home's
`.bdd/config.toml`:

```toml
[workspace]
web = "../shop-web"
```

Each member is a greenlight project of its own, with the scenarios, steps, locks and recorded runs for its share of the
rules, tagged with the same `@FEAT-n`, `@R-` and `@EX-` ids. Ids come from the home (`bdd state next-id`); a member
learns one with `bdd --in web state init FEAT-n --title "..."`. `bdd --in NAME COMMAND` runs any command inside a member,
and `--workspace` repeats `lock --check`, `run`, `classify` and `status` in every repository (`bdd trace --workspace`
shows one matrix). The home's bind, implement and verify gates read each member's own evidence: a valid red and a green
run, intact locks, no open integrity violation. A member that is not on this machine, or not readable, is **not observed
here**; it cannot back a gate and the report says so. Approving the examples also covers each member's feature files and
configuration, so a member's spec cannot be unlocked, edited and locked again without you approving again. The guard and the tripwire protect a member through the paths of
the tool calls a session makes into it; Claude Code does not tell hooks which extra directories a session includes, so
a member the session never touches is protected only by its locks and by CI.

## Changing approved work

`/greenlight:change FEAT-n "<what and why>"` is the one sanctioned route: it releases the affected locks, revokes the
affected approvals (they must be given again), forgets later gate results, and records the change in the feature's
history. A reopen at or before the binding moves the recorded red into the history (with a copy of its kept run)
rather than dropping it, so the red can be proven again against it (see Red, then green). Editing a locked file by
any other route is a violation.

## Where things live

| Path | What |
|---|---|
| `.bdd/config.toml` | settings and the adapter's tables (edited by you; protected from agents) |
| `.bdd/glossary.md`, `.bdd/vocabulary.toml` | domain words and project steps |
| `.bdd/standards.md` | the engineering standards (in force without approval; edited by you) |
| `.bdd/sources.toml` | the services and frameworks the project uses, with their documentation, CLI and plugin (yours; agents cannot write it) |
| `.bdd/product.md`, `.bdd/architecture.md` | the feature map and the architecture of the product design (locked once it is approved) |
| `.bdd/design-stage.json`, `.bdd/design.lock.json` | the design stage, its approval and its lock (written only by the command line) |
| `.bdd/design-reviews/design-ui-reviewer.md` | the ui-reviewer's review of the product design |
| `.bdd/plumbing.lock.json` | the lock of the shared test plumbing |
| `design/` | `PRODUCT.md`, `DESIGN.md`, the tokens, `inventory.md`, `flows.html`, `screens/` and the generated `gallery.html` |
| `.bdd/features/FEAT-n-slug/` | brief, rules, test design, system map, design, tasks, report, state, locks |
| `.bdd/features/FEAT-n-slug/reviews/` | the design reviews, the task reviews and the side-by-side screenshots |
| `tests/` (adapter dependent) | feature files, steps and drivers |
| `.bdd/.runs/`, `.integrity/`, `.enforcement/` | machine-local evidence, not committed |

See also [the vocabulary](vocabulary.md) and [adapters](adapters.md).

## The pull-request description

`bdd pr FEAT-n` prints a description for the pull request from the recorded facts: the problem statement from the brief,
the rules and examples with their scenarios and tasks, the gates and approvals with how each was given, the locks, the
enforcement level (and why it is soft, if it is), the red and latest runs as counts, the quality, mutation and stability
results when they exist, the assumptions, the auditor's verdict and findings, and the cost. A feature that ran on
autopilot starts with an UNREVIEWED notice. Nothing is sent anywhere, no command lines, absolute paths or session
identifiers are printed, and `--write` saves it as `PULL_REQUEST.md` in the project root (for another name, redirect the output with `>`). Paste it into the pull request; the
description is only as current as the records, so run it after the verify phase.

## The readable report

`bdd report FEAT-n` builds one HTML page from the same records, for the people who do not read a terminal: a product owner, a reviewer, an auditor. It shows the rules and their examples with what every scenario did in the red run and in the latest run, the traceability gaps, the gates, approvals and locks, the quality, mutation and stability checks, the assumptions, the auditor's verdict and the cost. `bdd report FEAT-n --out reports/FEAT-n.html` writes it (folders are created); without `--out` the page goes to stdout. The page is self-contained (no script, no network, no external file), escapes every text it shows, and prints only counts, short digests and project-relative names, as `bdd pr` does. It is written only outside `.bdd/`, never through a link, and a file that `bdd report` did not write is never replaced. The new file is readable by its owner only; whoever shares it chooses to. In CI, upload it as an artifact after the gates so a reviewer can open it from the run.

## Shared vocabularies

A team can share domain steps between projects by including a vendored file or submodule in `.bdd/vocabulary.toml`. The
files are pinned by hash and read-only for agents; see [the vocabulary](vocabulary.md).
