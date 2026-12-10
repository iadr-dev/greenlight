# Quickstart

From an empty checkout to a verified feature. Most of the time is the AI working; yours goes on reading and approving.

## 1. Install

```text
/plugin marketplace add iadr-dev/greenlight
/plugin install greenlight@greenlight
```

You need Python 3.11 or newer (nothing to install: greenlight uses only the standard library) and a POSIX `sh`:
built in on Linux and macOS, Git for Windows on Windows. See [troubleshooting](troubleshooting.md) if `doctor` complains.

## 2. Set up the repository

Open Claude Code in your project and run:

```text
/greenlight:init
```

It runs `bdd doctor` and shows every warning with its fix, recommends a test adapter for what it finds (for example
`python-pytest-bdd` for a Python project whose dependency files name pytest, FastAPI, Flask, Django or Starlette;
[adapters](adapters.md) describes all nine adapters), and asks you to confirm the adapter and a starting autonomy level. It then creates `.bdd/` and the adapter's
`tests/` skeleton without overwriting anything, offers the optional helper plugins once, and proves the sample feature
runs green. It never installs packages without asking; for `python-pytest-bdd` you need `pytest` and `pytest-bdd` in the
project's environment (a `.venv` in the project is found automatically; otherwise `bdd init --python PATH` records the
interpreter).

Doctor runs before `.bdd/` exists, so it shows only the machine checks. Run `bdd doctor` again after init to get the
project checks. Some of those warnings are normal on the first run. `enforcement: no hook has run in this project yet`
goes away at the first edit or shell command of a session with the plugin, `integrity: no baseline yet` at the next
prompt, and `codex hooks` appears only where Codex is installed. `deny rules` stays until you add the shown JSON to
`.claude/settings.json`, merged into any `permissions.deny` list already there. Only you can add it, because the agent
may not edit that file, and the project's file, committed, is the best place because the team shares it.

Commit `.bdd/` (the machine-local `.enforcement/`, `.integrity/` and `.runs/` folders are ignored for you).

If you have only a product spec, run `/greenlight:init --product spec.md` instead. See
[Start from a product spec](#start-from-a-product-spec) below.

### Your engineering standards

`bdd init` also creates `.bdd/standards.md` (in an existing project: `bdd init --standards`) with greenlight's default
engineering standards. They are in force at once and need no approval; a placeholder you leave means what the project
already uses. If you want, edit them to describe your language and toolchain version, style, quality rules and
deprecation policy; agents cannot. `bdd check` runs your formatter, linter and type checker as
`[adapters.quality.NAME]` tables in `.bdd/config.toml`. `bdd init` writes one for each tool your project itself
declares in its dependency files (never one it does not), and says which; edit or delete them there, or add your own (see
[adapters](adapters.md)). Install each of those tools in the project's environment. A check whose tool is missing
fails.

### What setup records

Beside the standards, `bdd init` reads your dependency files (package.json, pyproject.toml, requirements*.txt, go.mod,
pom.xml, build.gradle*, *.csproj, pubspec.yaml, Cargo.toml, Gemfile) and prints one line for each record:

```text
sources: supabase, stripe          # in .bdd/sources.toml, with each service's official documentation and vendor tools
frameworks: fastify
vendor tools: supabase (not installed), stripe (not installed)
vendor plugins: supabase, stripe   # `bdd helpers` shows which are installed, with the line that adds one
design: design/DESIGN.md, design/screens/*, design/inventory.md
quality: tsc                       # the checks written to .bdd/config.toml, run by `bdd check`
surfaces: api (ts-cucumber-js), web (unverified)
```

A surface no adapter covers is recorded as unverified and `bdd status` shows it. A package greenlight does not know is
not guessed. Run `bdd init --refresh` after you add a dependency. It adds the services and frameworks it finds and
leaves what you wrote alone. It adds quality checks, `[design]` and `[surfaces]` only while the configuration has none
of them. Add a later check or surface yourself in `.bdd/config.toml`.

### Running `bdd` yourself

The skills and hooks run `bdd`; you rarely need to. `bdd` is not on your `PATH`, so from a terminal call
`sh "<plugin folder>/tools/bdd/bdd" <command>`, where the plugin folder is the `installPath` of `greenlight@greenlight` in
`claude plugin list --json`. Every `bdd ...` line below means that. To check the adapter choice by hand:

```sh
bdd init --detect       # the adapters that fit this repository, and why
bdd init --smoke        # run the adapter's sample feature and clean up
```

## 3. Ask for a feature

```text
/greenlight:feature "Orders of 1000 or more get 10% off; a customer can use at most one coupon"
```

greenlight recommends an autonomy level (say `guided` the first time) and then runs the phases. Feature ids are
zero-padded, so the first feature is `FEAT-001`.

1. **discover**: a short brief; blocking questions come back to you.
2. **specify**: business rules (`R-` lines).
3. **test design**: which cases the rules need, checked for coverage.
4. **examples**: Gherkin scenarios in the project vocabulary.
5. **system map**: where each step lands in your code, and the technical design in `design.md`. That is the Mermaid
   views plus fourteen tables, checked by `bdd design FEAT-001`.
6. **refine and bind**: steps and drivers are written; the scenarios run and must fail for the right reason (red).
7. **tasks and implement**: the code, security and (with screens) UI reviewers review `design.md`. Then the work is
   split into tasks, each with a `Design:` and a `Risks:` line. `bdd route` names who writes and who reviews each task,
   what it builds against and its order. After each task `bdd check FEAT-001 --task T-001.1` runs your quality checks,
   and the code is written until the scenarios pass.
8. **verify**: an independent auditor checks the evidence and returns a report, which is saved as `report.md`.

For a change of one rule, add `--quick` to take the short path (`phases/quick.md`). The approvals and the red gate stay.

### What happens before the code

In the system-map phase the system-analyst writes the technical design in `design.md`. It holds the Mermaid views and
fourteen tables (`templates/design.md`). A section that does not apply holds one `n/a` row with its reason. `bdd design FEAT-001`
reports each gap by section and row, with a code such as `TD1` for a missing section, and prints the design's digest.
`bdd design FEAT-001 --screens` lists the screen rows of the approved product design that name the feature.

Each call to an outside service needs evidence. The orchestrator records it with
`bdd docs FEAT-001 --service stripe --source https://docs.stripe.com/api`, or with `--mcp SERVER --query TEXT` or
`--cli COMMAND`. A page off the official site that `.bdd/sources.toml` names for the service is refused.

Before the tasks, the code-reviewer, the security-reviewer and, when the design shows a screen, the ui-reviewer review
`design.md` and write `reviews/design-<reviewer>.md` in the feature folder. The tasks gate waits for a PASS from each on
the design's current digest. A building block whose package no manifest declares is printed with the one line you type
to add it, for example `! pnpm add libphonenumber-js`. The agents may not install packages.

## 4. Approve the contract (you, by typing)

The work stops for you at the rules and at the examples. At `guided` it also stops after test design, and shows the
design view (`design.md`) before binding; at `standard` it stops only twice. At `auto` the approvals are recorded for
you, and at `autopilot` nothing is asked and the report is marked UNREVIEWED; see [concepts](concepts.md). Read
`rules.md`, then type:

```text
/greenlight:approve FEAT-001 rules
```

To see what you are about to approve in plain words, and after a change only what changed since your last approval,
ask for the summary (the feature skill shows it before it asks):

```sh
bdd approve FEAT-001 rules --summary
```

Later, read the scenarios in `tests/features/`, then:

```text
/greenlight:approve FEAT-001 examples
```

Add `reject <reason>` to send the work back. Send one approval per message. The AI cannot give these approvals: a hook
records what you typed and checks it against the session transcript. Once the examples are approved, the feature files
are locked.

If you change your mind mid-run, say "you decide" and the level moves to `autopilot` with your words recorded
(`bdd mode FEAT-001 --switch autopilot --reason "..."`); approvals already given stay yours.

### When the tripwire stops the work

After the tool calls that can change files, a tripwire compares protected files (settings, hooks, the plugin's own files,
`.bdd/config.toml`, the test environment) with what it recorded. Undo a change you did not make, for example with
`git checkout`. Accept a change you made on purpose with one line you type, which the message gives you:

```text
/greenlight:approve integrity #3 I reinstalled the test tools
```

It closes exactly the violations listed, and the reason is kept in the report. See [troubleshooting](troubleshooting.md).

## 5. Look around

```text
/greenlight:status          # where everything stands and what it is waiting for
/greenlight:status FEAT-001 # one feature, with its traceability matrix
```

When the report says `Verdict: PASS`, no blocking item of the auditor's checklist failed. Every rule has examples, every
example has a passing test, the approvals and the red run were as required, the reviews are done and current, the
standards are met and nothing approved or bound changed afterwards. The evidence is in
`.bdd/features/FEAT-001-*/report.md`.

## Without the plugin, or from another tool

The plugin gives hard enforcement. Where it is not an option, `bdd install-skills` installs the same skills as plain
files and the project runs in soft mode (violations are detected, not prevented):

```sh
bdd install-skills claude        # Claude Code without the plugin: /greenlight-feature, /greenlight-status, ...
bdd install-skills codex         # Codex: $greenlight-feature, ...
bdd install-skills agents-md     # any tool that reads AGENTS.md
```

Add `--dry-run` to look first and `--uninstall` to take it all away again; see [concepts](concepts.md).
`bdd install-skills codex` (or `agents-md`) installs greenlight's instructions for Codex and other agent tools. They
run without hooks, so enforcement is soft; see [concepts](concepts.md). `bdd install-hooks codex` (it only shows what it would write; `--apply` writes) adds best-effort blocking and detection through Codex's own hook file, and `bdd install-hooks codex --uninstall` removes it. Work done in Codex is still reported as soft. To take approvals typed in Codex (`$greenlight-approve FEAT-001 rules`), which are not provenance-verified, opt in with `accept_codex = true` under `[approvals]` in `.bdd/config.toml`, and have `bdd approve --check` and your branch protection review the committed record in CI.

## Hand the result to reviewers

`bdd pr FEAT-001 --write` saves a pull-request description, `PULL_REQUEST.md` in the project root, from the recorded
facts (rules, examples, evidence, assumptions, the auditor's verdict). Paste it into the pull request; see
[concepts](concepts.md).

`bdd report FEAT-001 --out reports/FEAT-001.html` saves the same facts as one readable HTML page, with what every scenario did,
for a product owner or a reviewer who will not use a terminal.

To have CI re-check locks, approvals and traceability, copy your adapter's `ci/github-actions.yml` to
`.github/workflows/greenlight.yml`; see [CI](ci.md).

## Start from a product spec

If you have a product spec and no code yet, design the whole product once, before any feature:

```text
/greenlight:init --product spec.md
```

The spec must be a file inside the project. `bdd init --product` sets `.bdd/` up without an adapter, records `[design]`
(the `design/` folder) and the stage in `.bdd/design-stage.json`, and copies the starting `.bdd/product.md` and
`.bdd/architecture.md` from greenlight's templates. Then the stage (`phases/design.md`) runs.

1. The `ux-designer` writes `design/PRODUCT.md` (the users, their jobs and the platforms) and the feature map
   `.bdd/product.md`, with every feature's id, description, dependencies and build order.
2. The orchestrator fills the eight sections of `.bdd/architecture.md`. They are the stack per surface, the layers,
   hosting, sign-in, the data store, the security baseline and threat model, observability, and CI and delivery. A choice only you
   can make is listed as an open question with a recommendation.
3. The `ux-designer` writes the screen inventory (`design/inventory.md`, one row per screen) and `design/flows.html`.
4. The `ui-designer` writes `design/DESIGN.md`, `tokens.json`, `tokens.css` and `screens/*.html`, with every state of
   every screen.
5. `bdd gallery --check` checks all of it until it prints `the design checks found nothing` and the design's digest.
6. The `ui-reviewer` reviews the design and writes `.bdd/design-reviews/design-ui-reviewer.md` with that digest and a
   verdict. After two rounds that still end in findings, the open items come to you.
7. `bdd gallery` builds `design/gallery.html`. `bdd approve design --summary` lists what you approve.

Open `design/gallery.html` in any browser. It needs no network and runs no script. It shows each feature with its
screens, every state, the flows, and each screen at 375 and 1280 px. Then type, alone in the message:

```text
/greenlight:approve design
```

Or type `/greenlight:approve design reject <what should change>`. The approval is refused while a check finds a gap,
while the review names another version of the design, or while the page is not the one `bdd gallery` builds now. After
it, `bdd status` prints `design: approved, locked`. The design folder, `.bdd/product.md` and `.bdd/architecture.md` are
then read-only for every agent. `/greenlight:init` goes on to choose the adapter, because the architecture decides the
stack. Build the features in the order of `.bdd/product.md` with `/greenlight:feature`. Each feature's discover gate
waits for the approved design. To change the design later, type `/greenlight:change design "what changes and why"`.
It releases the lock and revokes the approval, and you approve the changed design again.

## Starting from existing code

To put code that already exists under greenlight before you change it, describe one area first:

```text
/greenlight:adopt "the orders module"
```

The flow is the same, except that every scenario describes what the code does today (tagged `@existing`), the tests
pass from the start and no production code is touched. You still approve the rules and the examples.

## 6. Change your mind later

```text
/greenlight:change FEAT-001 "coupons stack up to two, not one"
```

reopens the feature at the earliest phase the change touches, tells you which approvals you will have to give again,
and redoes only that work. See [concepts](concepts.md). After updating greenlight with features in progress, see
[upgrading](upgrading.md).
