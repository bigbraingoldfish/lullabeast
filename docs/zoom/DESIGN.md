# DESIGN.md - Lullabeast, zoomed (reviewed 2026-11-25)

Levels 3 and 4 of Lullabeast v1.2.0 (`06ee88e`). Level 3 is the story, level 4 the parts. Each sentence with a hidden claim marker is tied to the code it describes, and `zoom.lock.json` records the code it was accepted against. Levels 1 and 2 are in [README.md](README.md). The rules are in [mechanics/phase-loop.md](mechanics/phase-loop.md) for the phase loop and [mechanics/idea-to-roadmap.md](mechanics/idea-to-roadmap.md) for idea to roadmap.

## 1. How it works

### From idea to roadmap

- You chat your idea into a requirements document, the PRD, with an agent called the PRD creator. <!--claim L3-idea-prd up=L2-idea-to-app step=1 name="Idea to PRD" ev=ui/server.py::post_ideas_message ev=ui/server.py::WEBHOOK_AGENT_ID -->
- A second agent, the roadmap converter, turns the PRD into a roadmap: an ordered list of phases. <!--claim L3-roadmap up=L2-idea-to-app step=2 name="PRD to roadmap" ev=ui/server.py::post_ideas_convert ev=ui/server.py::ROADMAP_CONVERTER_AGENT_ID -->
- At the start of each phase, a resolver reads the roadmap and picks the phase to work on. When none is left, the run is complete. <!--claim L3-next-phase up=L2-idea-to-app step=3 name="Pick the phase" -->

### One phase

```mermaid
flowchart LR
  R[Resolver picks the phase] --> P[Planner]
  P --> PG{Planner gate}
  PG -- fail --> P
  PG -- pass --> E[Executor]
  E --> EG{Executor gate}
  EG -- fail --> E
  EG -- pass --> V[Reviewer]
  V --> RG{Reviewer gate}
  RG -- "reject, pass 1" --> E
  RG -- "reject, pass 2, plan at fault" --> P
  RG -- pass --> M[Commit and merge]
  PG -- "3 fails" --> H[Ask the human]
  EG -- "3 fails" --> H
  RG -- "reject, pass 3" --> H
```
Method: drawn by hand from the `planner`, `executor` and `reviewer` branches of `Orchestrator.run` in `autodev/pipeline/orchestrator.py` and from `apply_reviewer_routing` in `autodev/pipeline/gate_scripts/reviewer_gate.py`, at `06ee88e`. Boxes are agent turns, diamonds are gate scripts. Each arrow is a level 5 claim in the phase-loop doc.

- The planner writes the plan for the phase, and names the tests before any code exists. <!--claim L3-plan up=L2-team step=4 name="Plan" -->
- The executor writes the tests and the code, runs the tests, and reports which files it made and which it deleted. <!--claim L3-execute up=L2-team step=5 name="Build" -->
- The reviewer checks that the result really behaves, with evidence, and then passes it or rejects it. <!--claim L3-review up=L2-team step=6 name="Review" -->
- Each agent's output goes to its own gate: a small Python script that reads the output file and the git history, and answers pass or fail. <!--claim L3-gate-per-step up=L2-gates after=4,5,6 name="Gate" -->
- A failed gate sends the work back with the reason written down, so the next try knows what went wrong. <!--claim L3-fail-context up=L2-gates name="Failure notes" ev=autodev/pipeline/orchestrator.py::Orchestrator.write_failure_context -->
- One orchestrator process runs this loop and keeps the pipeline's state. <!--claim L3-one-orchestrator up=L2-team name="One orchestrator" -->
- Each phase is built on its own git branch. When the reviewer passes it, the orchestrator commits it and merges it into the base branch. <!--claim L3-branch-merge up=L2-idea-to-app step=7 name="Commit and merge" -->
- On a closing phase, one whose id starts with COMPLETE-, the executor gate also lists the files the executor reports that the app's start command never reaches. The list is a warning only: it never fails the gate. <!--claim L3-reachability up=L2-gates name="Reachability" -->
- When every phase is done, the reviewer can write the project's README, changelog and a completion report, which are then committed. This runs only when the queued project asks for it, or when you start it from the dashboard, and it never stops the run from finishing. <!--claim L3-completion up=L2-idea-to-app name="Completion review" -->

### When things go wrong

- By default the planner, the executor and the reviewer each get three tries at a phase. The reviewer gets a few extra tries when its review is missing or incomplete, and those do not count against the three. <!--claim L3-three-tries up=L2-stuck name="Three tries" -->
- A watcher notices when an agent goes silent, never starts, or repeats the same tool call, and ends that try. <!--claim L3-silence up=L2-stuck name="Silence watcher" -->
- When the tries run out, the pipeline waits for you, and an escalation agent tells you why it stopped. <!--claim L3-escalate up=L2-stuck name="Ask the human" -->
- You answer with a command, such as retry, reset, skip, proceed or stop. <!--claim L3-commands up=L2-stuck name="Your commands" ev=ui/server.py::VALID_COMMANDS ev=ui/server.py::post_command -->
- Each time the orchestrator starts, before the loop, a plain check makes sure the workspace is ready: the roadmap, the four pipeline agents' workspaces and a .gitignore, to which it adds any pipeline entries that are missing. If anything else is missing, the pipeline asks you at once, with no retry. <!--claim L3-repo-init up=L2-stuck name="Workspace check" -->

### Around the loop

- To wake an agent, the orchestrator posts a message to OpenClaw's webhook, then waits for a "done" file to appear. <!--claim L3-webhook up=L2-openclaw name="Wake an agent" -->
- Each agent writes that "done" file itself, as its last step. If a session ends without one, a small OpenClaw plugin writes it instead. <!--claim L3-plugin up=L2-openclaw name="Done file" -->
- Before the planner, the executor or the reviewer runs, its old skill file is removed. If the kind of phase has a matching skill, that one file is copied into its workspace. Otherwise the agent runs on its standing instructions alone. <!--claim L3-skills up=L2-openclaw name="Skills" -->
- By default a cleanup job, run from cron, deletes the planner's, executor's and reviewer's OpenClaw sessions once they are 30 days old, and rotates the pipeline's logs. The escalation agent's sessions are kept, and so is any session without a valid time. <!--claim L3-cleanup up=L2-openclaw name="Session cleanup" -->
- Starting a build from the dashboard launches the orchestrator as its own process. <!--claim L3-launch up=L2-dashboard name="Launch" ev=ui/server.py::post_setup_launch ev=ui/server.py::_spawn_orchestrator -->
- Queued projects run one after another. <!--claim L3-queue up=L2-dashboard name="Queue" ev=autodev/pipeline/orchestrator.py::Orchestrator._select_next_queue_project -->
- Each finished phase writes one row of metrics, with tokens and cost for each agent. <!--claim L3-metrics up=L2-dashboard name="Metrics" ev=autodev/pipeline/orchestrator.py::Orchestrator._write_canonical_metrics_row -->
- A doctor command checks the install and suggests a fix for anything that is red. <!--claim L3-doctor up=L2-dashboard name="Doctor" -->
- The dashboard and its API are closed to anyone without the access token. Two exceptions: when no token is set, requests from the same machine are let in; and the health check, the static files and the address for escalation replies never ask for it. <!--claim L3-token up=L2-dashboard name="Access token" ev=ui/server.py::_TokenAuthMiddleware -->
- The orchestrator and the dashboard both append what happens to one event log, which the dashboard reads to show a run as it goes. <!--claim L3-events up=L2-dashboard name="Event log" -->
- Before a launch, the dashboard adds each setting the project's verification doc says the app needs to the project's `.env.example`, by name with its value left blank, for you to fill in. <!--claim L3-prereqs up=L2-dashboard name="Prerequisites" -->
- An agent such as Claude Code can drive the dashboard through a small MCP server, which passes each tool call on to the dashboard's API. By default the pipeline's own agents are not given it. <!--claim L3-mcp up=L2-dashboard name="MCP server" -->

### Setting it up

- You set Lullabeast up beside OpenClaw with one script, which provisions the agents' workspaces, registers the agents, installs the plugin and writes the settings. Or you run everything in one Docker container, which runs that script on every boot. The npm package only reserves the name for now. <!--claim L3-install up=L2-openclaw name="Install" -->

## 2. The parts

```mermaid
flowchart TB
  You([You]) --> UI[Dashboard page]
  UI --> API[UI server]
  API -- spawns --> ORC[Orchestrator]
  API -- "PRD and roadmap chats" --> OC[(OpenClaw: agents and models)]
  ORC -- webhook --> OC
  OC -- "done file, from the agent or the plugin" --> POLL[Sentinel poller]
  POLL --> ORC
  ORC -- runs --> GATES[Gate scripts]
  ORC -- "copies a skill" --> SK[Skill manager]
  ORC -- "commit, merge" --> GIT[(Project git repo)]
  GATES -- read --> GIT
  CP[Conversion prompt] -- "read for each conversion" --> API
  API -- "reads the phases" --> RP[Roadmap parser]
```
Method: a C4 container view, drawn by hand, of the parts one run passes through; each box is a row in the tables below and each arrow is a level 3 claim above. Shared code, setup and upkeep are left out; the viewer's parts map draws every part. OpenClaw and the project's git repository are outside Lullabeast. Paths are relative to the Lullabeast repo at `06ee88e`.

### The loop

| Part | What it owns | Home |
|---|---|---|
| Orchestrator | The phase loop, the pipeline state, the commit and merge, and the hand-off to a human. | `autodev/pipeline/orchestrator.py` | <!--claim L4-orchestrator up=L3-one-orchestrator,L3-branch-merge,L3-three-tries,L3-escalate home=autodev/pipeline/orchestrator.py ev="autodev/pipeline/orchestrator.py~class Orchestrator:" -->
| Phase resolver | Reading the roadmap and choosing the current phase. | `autodev/pipeline/gate_scripts/phase_resolver.py` | <!--claim L4-phase-resolver up=L3-next-phase home=autodev/pipeline/gate_scripts/phase_resolver.py ev=autodev/pipeline/gate_scripts/phase_resolver.py::validate_and_identify -->
| Heartbeat | A watchdog, run from cron, that can start the orchestrator again after a crash. | `autodev/pipeline/heartbeat_cron.py` | <!--claim L4-heartbeat up=L3-one-orchestrator home=autodev/pipeline/heartbeat_cron.py ev=autodev/pipeline/heartbeat_cron.py::start_orchestrator ev="autodev/pipeline/heartbeat_cron.py~def run_heartbeat(" -->

### Shared code

| Part | What it owns | Home |
|---|---|---|
| Project queue | The queue's shared rules: which states of a parent project put its child on hold, and how the orchestrator and the dashboard write the queue file, re-reading and retrying when the other wrote first. | `autodev/pipeline/queue_semantics.py` | <!--claim L4-project-queue up=L3-queue home=autodev/pipeline/queue_semantics.py ev=autodev/pipeline/queue_semantics.py::parent_blocks_child ev=autodev/pipeline/queue_semantics.py::mutate_queue -->
| Completion review | What the reviewer is told for the closing documentation pass, and committing the README, changelog and report it writes, and nothing else. | `autodev/pipeline/completion_review.py` | <!--claim L4-completion-review up=L3-completion home=autodev/pipeline/completion_review.py ev=autodev/pipeline/completion_review.py::completion_message ev=autodev/pipeline/completion_review.py::commit_completion_docs -->
| Event log | The event log's line format, and moving the file aside once it grows past 25 MB by default. | `autodev/pipeline/event_log.py` | <!--claim L4-event-log up=L3-events home=autodev/pipeline/event_log.py ev=autodev/pipeline/event_log.py::append_pipeline_event ev="autodev/pipeline/event_log.py~DEFAULT_MAX_BYTES = " -->
| Billed costs | Telling list-price OpenRouter costs from billed ones, and replacing them with what OpenRouter billed once it publishes it. | `autodev/pipeline/billed_costs.py` | <!--claim L4-billed-costs up=L3-metrics home=autodev/pipeline/billed_costs.py ev=autodev/pipeline/billed_costs.py::classify_message_cost ev=autodev/pipeline/billed_costs.py::settle_row -->

### The gates

| Part | What it owns | Home |
|---|---|---|
| Planner gate | Pass or fail on the planner's output. | `autodev/pipeline/gate_scripts/planner_gate.py` | <!--claim L4-planner-gate up=L3-plan,L3-gate-per-step home=autodev/pipeline/gate_scripts/planner_gate.py ev="autodev/pipeline/gate_scripts/planner_gate.py~def evaluate_planner(" -->
| Executor gate | Pass or fail on the executor's output, including the check for files that vanished. | `autodev/pipeline/gate_scripts/executor_gate.py` | <!--claim L4-executor-gate up=L3-execute,L3-gate-per-step home=autodev/pipeline/gate_scripts/executor_gate.py ev="autodev/pipeline/gate_scripts/executor_gate.py~def evaluate_executor(" -->
| Reviewer gate | Pass, reject or re-ask on the reviewer's output, and where a rejection goes next. | `autodev/pipeline/gate_scripts/reviewer_gate.py` | <!--claim L4-reviewer-gate up=L3-review,L3-gate-per-step home=autodev/pipeline/gate_scripts/reviewer_gate.py ev="autodev/pipeline/gate_scripts/reviewer_gate.py~def evaluate_reviewer(" -->
| Gate utilities | What the gates share: file locations, safe JSON reading, and recording why a gate failed. | `autodev/pipeline/gate_scripts/utils.py` | <!--claim L4-gate-utils up=L3-gate-per-step,L3-fail-context home=autodev/pipeline/gate_scripts/utils.py ev=exists:autodev/pipeline/gate_scripts/utils.py -->
| Reachability check | Following a finished app's imports from its start command, for Python and for JavaScript or TypeScript. | `autodev/pipeline/gate_scripts/reachability/` | <!--claim L4-reachability up=L3-reachability home=autodev/pipeline/gate_scripts/reachability ev=autodev/pipeline/gate_scripts/reachability/registry.py::classify_command ev=autodev/pipeline/gate_scripts/reachability/registry.py::get_resolver -->
| New-repository check | The workspace check run before the loop, and adding missing pipeline entries to the project's `.gitignore`. | `autodev/pipeline/gate_scripts/repo_init_check.py` | <!--claim L4-repo-init up=L3-repo-init home=autodev/pipeline/gate_scripts/repo_init_check.py ev=autodev/pipeline/gate_scripts/repo_init_check.py::check_repo_init -->

### Talking to agents

| Part | What it owns | Home |
|---|---|---|
| Sentinel poller | Waiting for an agent to finish, and noticing when it has gone quiet. | `autodev/pipeline/sentinel_poller.py` | <!--claim L4-sentinel-poller up=L3-silence,L3-webhook home=autodev/pipeline/sentinel_poller.py ev="autodev/pipeline/sentinel_poller.py~def poll_for_sentinel(" -->
| Webhook client | Waking an agent in OpenClaw, and stopping one. | `autodev/pipeline/webhook_client.py` | <!--claim L4-webhook-client up=L3-webhook home=autodev/pipeline/webhook_client.py ev="autodev/pipeline/webhook_client.py~def invoke_agent_webhook(" ev="autodev/pipeline/webhook_client.py~def abort_agent_session(" -->
| Pipeline plugin | Code that runs inside OpenClaw and signals the end of an agent's session. | `autodev/plugin/src/` | <!--claim L4-plugin up=L3-plugin home=autodev/plugin ev=autodev/plugin/src/index.ts::register ev=autodev/plugin/src/agent-end-handler.ts::handleAgentEnd -->
| Skill manager | Choosing and copying the skill file for a phase. | `autodev/pipeline/skill_manager.py` | <!--claim L4-skill-manager up=L3-skills home=autodev/pipeline/skill_manager.py home=autodev/config/skill_mapping.yaml ev=autodev/pipeline/skill_manager.py::SkillManager.inject_skill ev=exists:autodev/config/skill_mapping.yaml -->
| Skill library | The skill files themselves, one folder per discipline and role. | `autodev/skill-library/` | <!--claim L4-skill-library up=L3-skills home=autodev/skill-library ev=exists:autodev/skill-library/core-logic/executor/SKILL.md -->
| Agent documents | The standing instructions for the six agents: planner, executor, reviewer, escalation, PRD creator and roadmap converter. | `autodev/agents/` | <!--claim L4-agents up=L3-plan,L3-execute,L3-review home=autodev/agents ev=exists:autodev/agents/planner/AGENTS.md ev=exists:autodev/agents/executor/AGENTS.md ev=exists:autodev/agents/reviewer/AGENTS.md ev=exists:autodev/agents/escalation/AGENTS.md ev=exists:autodev/agents/prd-creator/AGENTS.md ev=exists:autodev/agents/roadmap-converter/AGENTS.md -->

### Idea to roadmap

| Part | What it owns | Home |
|---|---|---|
| Conversion prompt | The standing instructions for turning a PRD into a roadmap: the prompt file and the converter's skills. | `autodev/prompts/`, `autodev/skill-library/roadmap-converter/` | <!--claim L4-conversion-prompt up=L3-roadmap home=autodev/prompts home=autodev/skill-library/roadmap-converter ev="autodev/prompts/prd-to-roadmap-conversion.txt~You are performing a single-shot PRD-to-roadmap conversion" ev=exists:autodev/skill-library/roadmap-converter/roadmap-generation/SKILL.md -->
| Roadmap parser | Reading a roadmap's phases for the dashboard: ids, goals, status and checks. | `ui/roadmap_parser.py` | <!--claim L4-roadmap-parser up=L3-roadmap home=ui/roadmap_parser.py ev="ui/roadmap_parser.py~def parse_roadmap(" -->

### The dashboard

| Part | What it owns | Home |
|---|---|---|
| UI server | Every dashboard API route, in one FastAPI file. | `ui/server.py` | <!--claim L4-ui-server up=L3-launch,L3-idea-prd,L3-roadmap home=ui/server.py ev="ui/server.py~app = FastAPI(" -->
| Dashboard page | The whole dashboard, as one HTML file with React inside. | `ui/index.html` | <!--claim L4-dashboard-page up=L3-launch home=ui/index.html home=ui/static ev=exists:ui/index.html ev=exists:ui/static/react.min.js -->
| Doctor | A read-only health check of the install. | `autodev/installer/doctor.py` | <!--claim L4-doctor up=L3-doctor home=autodev/installer/doctor.py ev=exists:autodev/installer/doctor.py ev=ui/server.py::get_doctor -->
| Dashboard MCP server | An MCP server over standard input and output that turns each tool call into one request to the dashboard's API. | `autodev/mcp/` | <!--claim L4-mcp-server up=L3-mcp home=autodev/mcp ev=autodev/mcp/dashboard_server.py::call_tool ev=autodev/mcp/dashboard_server.py::build_http_call -->
| Prerequisites | Reading the tools and settings a project's verification doc declares: for each, its name, its description or purpose and the phases that need it, and for a setting its kind. | `autodev/pipeline/prereq_spec.py` | <!--claim L4-prereqs up=L3-prereqs home=autodev/pipeline/prereq_spec.py ev=autodev/pipeline/prereq_spec.py::parse_prerequisites -->

### Setup and upkeep

| Part | What it owns | Home |
|---|---|---|
| Installer | The fourteen-step setup script, the helpers it and the container share for OpenClaw's config, agents and models, and a standalone Playwright MCP config. | `install.sh`, `autodev/installer/`, `autodev/config/mcp.json` | <!--claim L4-installer up=L3-install home=install.sh home=autodev/installer home=autodev/config/mcp.json ev="install.sh~/14  " ev=autodev/installer/register_agent.py::register_autodev_agents ev="autodev/config/mcp.json~@playwright/mcp@0.0.40" -->
| Docker deploy | One container that runs OpenClaw, the dashboard and the two upkeep loops, and runs the setup script on every boot. | `deploy/` | <!--claim L4-docker up=L3-install home=deploy ev="deploy/entrypoint.sh~--owned-openclaw --skip-playwright" ev=exists:deploy/docker-compose.yml -->
| npm packaging | An npm package that only holds the name until a release. | `packaging/npm/` | <!--claim L4-npm up=L3-install home=packaging ev="packaging/npm/package.json~Reserved; release coming soon" -->
| Session cleanup | Deleting the planner's, executor's and reviewer's sessions once they are 30 days old, keeping escalation sessions and any without a valid time, and rotating the pipeline's logs. A dry run deletes no session. | `autodev/pipeline/session_cleanup.py` | <!--claim L4-session-cleanup up=L3-cleanup home=autodev/pipeline/session_cleanup.py ev=autodev/pipeline/session_cleanup.py::cleanup_sessions ev="autodev/pipeline/session_cleanup.py~TTL_DAYS = 30" -->
| Maintenance scripts | Tools an operator runs by hand: rebuilding a project's lost metrics history, and saving the queue and resetting test projects for end-to-end queue tests. | `scripts/` | <!--claim L4-scripts up=L3-metrics,L3-queue home=scripts ev=scripts/backfill_metrics_history.py::main ev=exists:scripts/queue-e2e-strict-freeze.sh ev=exists:scripts/queue-e2e-reset-test-projects.sh -->

## 3. What this doc leaves out

Level 4 names every part of Lullabeast at `06ee88e`: each file in scope is owned by a part or is a confirmed helper, plumbing that needs no story (`zoom.json`, `helpers`). Level 5 exists for the parts on two slices: the phase loop, and idea to roadmap.
