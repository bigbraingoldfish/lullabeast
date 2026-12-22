# Changelog

This project follows [Semantic Versioning](https://semver.org/). Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

> **Pre-1.0 development history.** Lullabeast was built across many TDD phases, each recorded in detail. The full, verbose engineering log — every fix, refactor, and decision, with internal phase tags (`P1 Stage *`, `T6.*`) and incident IDs — lives in **[`docs/archive/CHANGELOG-full.md`](docs/archive/CHANGELOG-full.md)**. That archive remains the system-of-record for the pre-release period. From `0.1.0` onward, this file carries concise, user-facing release notes.

## [1.3.0] - 2026-12-22

The model-picker release. DeepSeek V4.1 Flash 1214 leads the defaults, Mistral 5 joins the picker, which now splits OpenRouter from Local and groups models by family, local servers can be refreshed from Settings and reached behind an auth proxy, and the README leads with Simple PII.

### Added
- **Refresh a local server's models from Settings.** Models you load or remove on your local server after setup reach the pickers from Settings → Model roles, without restarting the container, including a server you added in OpenClaw yourself. It won't drop a model an agent is still assigned to.
- **Local model servers that need a key.** Set `LOCAL_MODEL_API_KEY` for a server behind an auth proxy (a GPU broker, LiteLLM, vLLM `--api-key`); it rides every model call and probe. A server that doesn't answer at boot now keeps its registered models instead of losing them.
- **[docs/zoom](docs/zoom/README.md) explains Lullabeast level by level**, from the one-line pitch down to the rules each gate enforces, with every claim tied to the code it describes.

### Changed
- **The model picker splits OpenRouter from Local and groups cloud models by family.** DeepSeek, MiniMax, GLM, Qwen, Kimi, Mistral and any others collapse under their own headers, newest version first, with the current pick's family open. Search still spans every model.
- **The OpenRouter picker keeps each family's latest two versions, and Mistral joins it.** It adds DeepSeek V4.1 Flash 1214, MiniMax M4, GLM 5.4, Qwen4 35B A3B, Mistral 5 Flash and Mistral 5 Nano beside the models it already shipped, each with its price, context window and image support. DeepSeek V4 Pro now shows DeepSeek's own price, $0.66 in and $1.98 out per million tokens. Only one provider serves the Mistral pair, so its rate limits can stop a build. Setting `PROVIDER_ERROR_RETRY`, now in `deploy/.env.example`, retries first, and waits longer before each retry.
- **The README leads with [Simple PII](https://github.com/bigbraingoldfish/simple-pii)**, a data privacy tool Lullabeast built from idea to open-source release, with its build history. Six benchmark builds follow, each with its phases, time, cost and hidden-test score, and the page loads 8 MB of media instead of 82. The troubleshooting table moved to SETUP.md.
- **The executor, reviewer, prd-creator and escalation agents default to DeepSeek V4.1 Flash 1214**, at the same $0.15/$0.60 per million tokens as 1017, which stays in the picker. Roles you set in `.env` or the dashboard keep their model.

### Fixed
- **A project queued more than once no longer shows as several running builds.** Launching it marked every one of its rows as running and closed only one, and the leftovers kept auto mode from starting anything else. Leftover rows now close as completed.
- **A phase you reset keeps its cost.** The reset dropped what the phase had already spent, so the project's total read too low.
- **A local server that turns down your key is no longer called unreachable.** The model pickers, the refresh and the boot log say it needs a valid key, and where to set one.
- **`node_modules` stays out of your project's commits.** A build that installed npm packages committed all of them with the phase. Every build now ignores the folder. If a project already committed it, run `git rm -r --cached node_modules` there and commit.
- **A model that takes OpenClaw's security notice at its word no longer refuses its phase.** OpenClaw labels every webhook message untrusted, and Mistral 5 Nano turned down coding tasks over it. The planner, executor and reviewer now know their starting message comes from the orchestrator.

### Security
- **aiohttp, python-multipart and pytest are updated**, which clears all 37 published advisories against the pinned versions.

## [1.2.0] - 2026-11-09

The model-refresh and hardening release. DeepSeek V4.1 Flash leads the new defaults, the build loop is fixed against what live runs on them exposed, first boot is quiet, launching on an existing folder is safe, and completion reports work from your own computer.

### Changed
- **The OpenRouter picker moves to each family's latest models and adds DeepSeek.** It ships Qwen3.8 27B, MiniMax M3, Kimi K3.1 Pro, GLM 5.3 and DeepSeek V4 Pro 0813, plus the flash variants OpenRouter lists, each with its price, context window and image support. Prices are OpenRouter's as of 2026-11-09.
- **New default models.** Executor, reviewer and prd-creator move from Kimi K2.7 Code ($0.75 in, $3.50 out per million tokens) to DeepSeek V4.1 Flash, which takes image input, at DeepSeek's $0.15 and $0.60, double in two weekday peak windows, and escalation moves to it from Qwen3.6 27B. Planner and roadmap-converter move to GLM 5.3 ($0.07 and $1.40). Roles you set in `.env` or the dashboard keep their model, and older picker entries keep their old template prices. Qwen3.8 Flash isn't available to OpenRouter accounts that enforce zero data retention.
- **Launch and the queue refuse a repo with uncommitted changes.** They stop before writing anything and list the files, where they used to commit them into the first commit, sweep them into a phase commit or reset them away. Preflight shows the same. Commit, stash or ignore them, then launch.
- **The deploy guide explains the OpenClaw warnings a healthy boot or run prints**, and why not to run `openclaw update` in the container.

### Fixed
- **Completion reports work from your computer when Lullabeast runs in Docker.** They told you to `cd` to the container's `/data/projects` path and install Node and Playwright yourself. They now name the project's folder on your computer (read from Docker Desktop's mounts on Windows, or set `HOST_PROJECTS_DIR` in `deploy/.env`) and run tests in the container with `docker compose exec`.
- **The completion review's README, CHANGELOG and report are committed**, so a finished project no longer has uncommitted files that block its next launch. Each review also starts its own agent session instead of resuming the last one's.
- **A phase the reviewer sends back starts fresh.** Every agent gets a new session after a rejection, re-plan, missing-artifacts re-run or operator reset, instead of resuming an old transcript, and the executor is told it was rejected and where the issues are.
- **A replaced agent attempt can no longer end the attempt that replaced it**, and an executor retry now stops the previous attempt's session after a provider retry too.
- **Missing phase artifacts are written instead of escalating the phase.** When the reviewer gate finds the archive or metrics row missing, the executor runs to add them.
- **The reviewer's evidence check finds files however they're cited, and names every one that's missing.** Its instructions no longer show real-looking example file names or forbid saving the evidence they require.
- **An executor that reports a phase "completed" no longer fails the gate**, and the activity feed no longer calls a failed attempt's work discarded.
- **Agent instructions match their tools.** The executor's cover a Playwright browser mismatch, and the escalation agent's no longer offer a shell it doesn't have.
- **Phase costs match what OpenRouter billed.** Once a phase completes, the dashboard looks up the billed cost of its calls (one night's DeepSeek run: $2.67 at list price, $0.54 billed). Costs still at list price are marked "est.".
- **Starting on an existing folder is safe.** A folder that becomes a repo no longer commits its `.env`, Launch keeps the folder's `.gitignore`, and a failed setup removes only what it created.
- **A clean Docker boot ends with no doctor warnings.** The false Playwright, exec-approval and stale-lock warnings are gone, the first-boot webhook ping no longer logs a "Channel is required" error, bare-metal setup steps no longer print, and a fresh install's "plugin not found" box is explained.
- **The gateway no longer rejects a model catalog that lists video input**, and the next boot removes video from existing configs.
- **The README no longer says first boot validates your API key.** The doctor checks that the webhook took the ping, not the model's reply.
- **A fresh install says no project is selected** instead of reporting a broken project folder.
- **A corrupt phase state found mid-phase halts the run and escalates** instead of carrying on with its retry budgets wiped.
- **The end-of-build reachability check stops flagging files it could never reach**, such as READMEs, stylesheets and tests.

## [1.1.0] - 2026-07-21

### Added
- **Dashboard MCP server for agentic control.** A stdlib-only MCP server (`python3 -m autodev.mcp.dashboard_server`) exposes the dashboard API as ~28 agent tools — live state, events, logs, roadmap, metrics, doctor, full queue control, escalation answers, per-phase model overrides, stop/resume/launch — so Claude Code or any MCP client can drive and observe the pipeline. Copy `.mcp.json.example` to `.mcp.json` to wire it up; it authenticates with the same `AUTODEV_UI_TOKEN` as any script. Deliberately not granted to the pipeline's own agents. Docs: [autodev/mcp/README.md](autodev/mcp/README.md).

## [1.0.0] - 2026-07-15

The deploy-simplification release. Lullabeast now installs and runs as one Docker container, with a health-check doctor, dashboard model control, and a hardened sandbox for the code its agents write.

### Added
- **One-command Docker install.** `docker compose up` with an API key starts the gateway, dashboard, and maintenance loops in one container; OpenClaw ships bundled and pre-configured, so there is no separate install step. First boot renders config, runs the installer, validates itself, and prints the tokenized dashboard URL. Full contract: [deploy/README.md](deploy/README.md).
- **A health-check doctor.** One read-only command (26 checks) covers every known silent-failure mode and prints a green/red checklist with a one-line fix each. It runs on boot, serves at `GET /api/doctor`, and shows as a Health card in the dashboard.
- **Dashboard model control, per role and per phase.** Pick each pipeline and document role's model from Settings, override a single phase or retry onto a stronger or cheaper model, and edit capability and cost metadata that survives upgrades. Changes apply through a gateway restart and are refused mid-run. Pickers offer only models the gateway accepts, assigning a local model probes its backing server and warns on the spot if it is down, and a failed override escalates with the gateway's reason instead of stalling.
- **A guided first-run setup wizard.** A keyless boot opens a four-step wizard: add model sources (a cloud key, a detected local server, or both), assign the six agents, confirm each model's properties, save once. Suggested values name their source, anything unreported must be answered rather than silently defaulted, and a context window under 64k draws a warning.
- **A hardened container sandbox.** Agent-written code runs non-root, with all Linux capabilities dropped, `no-new-privileges` set, and Lullabeast's own code root-owned. It contains filesystem and host-process damage, not network exfiltration or package-install supply-chain risk; the honest scope is documented in [SECURITY.md](SECURITY.md) and [deploy/README.md](deploy/README.md).
- **A bundled first-run sample and onboarding tour.** A tiny Snake game ships as a ready-to-run project, so the first pipeline run needs no authoring.
- **Local model servers on the Docker host, documented and auto-wired.** Reach a llama.cpp, Ollama, or LM Studio server through `host.docker.internal`; [deploy/README.md](deploy/README.md) covers the setup and the loopback-binding gotcha.
- **CI that keeps the Docker path from rotting.** Every change to the deploy files rebuilds both image variants and boots one keyless in an offline smoke mode, running the doctor inside the container; tagged releases publish a prebuilt image to `ghcr.io`.

### Changed
- **Docker is the install path.** The README quickstart is now the three-command compose flow; the bare-metal walkthrough moved to [SETUP.md](SETUP.md) as the contributor and CI development mode.
- **The activity feed no longer calls a failed attempt "succeeded."** A finished agent turn now reads "finished, gate check next," names the agent whose output was rejected on a gate failure, and keeps duplicate and no-op rows out of the live feed.
- **Shipped model defaults are corrected and self-consistent.** The installer's fallback recommendation and the MiniMax template entries now match the audited, priced catalog.

### Fixed
- **Runaway agent sessions are now stopped, not silently billed.** A session still streaming after its verdict is interrupted at each advance point and on run exit, so ending a run ends its spend.
- **A text-only reviewer or PRD model now fails the doctor before a run can cost you anything**, instead of surfacing as image-request errors at the last phase. The container still boots to a reachable dashboard for the fix.
- **Live-feed events that share a one-second timestamp no longer drop from the view until refresh.**
- **Ideas chat is more honest and more robust.** Timeouts no longer trigger phantom browser retries (a 408 to 504 fix), a live signal shows whether the agent is working, dropped or empty turns recover cleanly, and every hiccup leaves a diagnosable paper trail.
- **Windows Docker installs are unblocked.** A `.gitattributes` keeps shell scripts LF-clean on checkout, and the image bakes the `safe.directory` fix for root-owned bind mounts.
- **Install is now convergent and low-friction.** The default planner model resolves on a fresh key, the audited config record ships instead of being gitignored, a concurrent-unsafe config write is now atomic, repeat installs touch no unchanged files, and plugin validation stops false-failing on OpenClaw 2026.6.x.

## [0.2.2] - 2026-07-06

A correctness and durability pass resolving a static code audit. Five fixes that harden the pipeline's write, recovery, and file-deletion-guard paths against crashes, transient git failures, and state-file corruption. All are internal reliability improvements with no change to the operator workflow.

### Fixed
- **The roadmap file is now written atomically when a phase completes.** Marking a phase complete rewrote `roadmap.md` in place (truncate, then write). A crash or power loss during that write could leave the file truncated or empty, and the crash-recovery path deliberately skips the rewrite on restart, so the damaged file was never repaired. The pipeline would then misread the roadmap: a wrong next phase, or a premature "pipeline complete." The write now goes through the same atomic replace the sibling roadmap-marking code already used, so a reader never sees a half-written file.
- **A transient git failure at phase advance no longer poisons the next phase's deletion check.** When advancing to a new phase, the orchestrator records that phase's base commit. If the `git rev-parse` failed (a leftover git lock from the just-finished merge, a briefly wedged git), the *previous* phase's base was silently carried forward. The file-deletion guard then compared against a base spanning the entire previous phase, flagging that phase's already-accounted deletions as unaccounted: a false failure that burned executor retries and could escalate a healthy phase. A failed capture now logs the error and clears the base, so the guard fails cleanly with the honest "missing base commit" and retries, instead of acting on a wrong reference.
- **A corrupt phase-state file can no longer silently reset a phase's governance budgets.** The gate scripts read `phase_state.json`, merge in one field, and write it back. On a corrupt or briefly unreadable file they rebuilt from empty, replacing the corrupt file with a valid one that had lost every counter: the executor retry count, the escalation-reset cap (3), the nuclear-reset cap (2), the reviewer verification-retry count, and the reset audit log. Because a gate runs before the orchestrator's own read, its quarantine-on-corruption safeguard never saw the problem; it saw a healthy file with all budgets zeroed, which would allow more resets than the caps permit. The gates now leave a corrupt file untouched for the orchestrator's quarantine path to handle, rather than healing it into blank state.
- **The dashboard's status endpoint is protected from a hung or missing git.** When no base branch is configured, `GET /api/state` (the dashboard's frequent poll) auto-detects one by running several git probes. On the server side these ran with no timeout and no error guard, so a wedged git or an unreachable project directory could block each poll indefinitely and eventually exhaust the request pool, freezing the dashboard; a missing git binary turned every poll into a server error. Each probe is now time-bounded and falls back to `main` on failure, matching the hardening the orchestrator's copy already had.
- **The file-deletion guard now fails closed on one more git error.** The guard that defends against a model deleting project files runs two probes: committed deletions and uncommitted working-tree deletions. The committed probe and the crash path already failed safe (retry with a fresh session), but a non-zero exit from the working-tree probe (an index lock grabbed between the two calls, or the process being killed) was silently ignored, so an executor that deleted files without committing them could pass undetected on that attempt. The working-tree probe now fails closed like its siblings.

## [0.2.1] - 2026-07-03

A pass over the per-agent guidance documents (the instructions each pipeline agent runs under) to fix contradictions and stale references, harden them against context compaction, and close two silent-signal gaps, plus a new read-side consumer for the planner's descope signal.

### Added
- **The planner's `scope_warning` is now recorded instead of discarded.** When the planner decides a phase is too large for one executor pass and narrows its scope, it emits a `scope_warning`. That signal previously had no consumer: nothing read it, so the operator never learned a phase had been quietly shrunk. The orchestrator now surfaces it on the planner-pass path as a `scope_warning` activity-feed event and a `scope_warning` field on the phase's metrics row (also passed through `GET /api/metrics-summary`). It stays advisory and never fails a gate.
- **A compact "Red Lines" section in each pipeline agent's guidance, re-injected after compaction.** The planner, executor, and reviewer each carry a short restatement of their non-negotiable output contract (permitted write targets, sentinel-written-last ordering, the project-root-relative path rule, never-`NO_REPLY`, and the role's highest-stakes rule). Because these sections are named in the post-compaction refresh set, they survive a mid-turn context compaction, the moment an agent is most likely to have lost the original contract from its window.
- **Secret-hygiene rules for the executor and reviewer.** Both agents, the ones that actually run project code with a populated `.env` in the tree, are now told never to read or print `.env` contents and never to let secret values reach smoke artifacts, captured logs, test fixtures, or output JSON. The executor also gained an "empty command output means success" rule (mirroring the reviewer's) to stop needless re-runs that can trip the tool-loop catcher.

### Fixed
- **Roadmap conversion could stall on a documentation mismatch.** The roadmap-converter's tool reference listed only two of the four files a base conversion must write, omitting the verification document and its sentinel, which the server waits for. An agent following that list would hang the conversion until timeout. The reference now matches the actual write contract.
- **The executor is now explicitly barred from git commands that change committed state.** Nothing previously told the executor not to commit, tag, or reset, yet the orchestrator owns all git state, and an executor-made commit defeats the automated recovery from the MiniMax file-deletion bug (which restores via a hard reset to `HEAD`). Added as an explicit denial with the reason.
- **The executor now knows what to do when the plan and the PRD disagree.** It was told to read the PRD and spot where the plan diverges, but never what to do about it. It is now instructed to implement to the PRD, matching the standard the reviewer already judges against.
- **Stale and contradictory references removed from the guidance.** The planner no longer references a removed `blame_context` field or an "anchor forms" count that disagreed with its own list; the executor's output schema no longer carries an unused `lessons_appended` field, and its description of the missing-test-path consequence now matches the gate's actual behaviour (a warning the reviewer adjudicates, not a hard failure). The reviewer's tool description no longer calls shell execution "read-only" while requiring it to run tests, servers, and verification recipes.
- **The planner now carries the same `NO_REPLY` guard as the other agents**, closing a gap where a planner non-response (no output, no sentinel) would burn a full retry cycle. The planner also now sees the prior-phase regression recipe, so it can flag plan steps that risk breaking already-shipped behaviour.

## [0.2.0] - 2026-06-29

Adds a deterministic in-turn tool-loop catcher and tightens roadmap verification, on top of a reliability pass on how the orchestrator stops in-flight agent sessions and recovers from reviewer failures. See **[`docs/archive/CHANGELOG-full.md`](docs/archive/CHANGELOG-full.md)** for the full engineering history.

### Added
- **Deterministic tool-loop catcher.** If an agent gets stuck re-running the same tool call with identical input inside one turn — a loop OpenClaw's own guard misses (it keys on identical input *and* output, defeated by jittered command output) and stall detection misses (the agent keeps its activity stamp fresh, so it looks busy) — the orchestrator now detects it within ~15–30 s, stops the looping session, and retries it fresh, escalating with a clear "tool loop" cause only if it keeps looping. Per-role sensitivity knobs (`TOOL_LOOP_REPEAT_LIMIT_{PLANNER,EXECUTOR,REVIEWER}`; executor defaults higher for headroom; set `0` to disable a role). Surfaces as a `tool_loop_detected` activity-feed event. Previously such a loop ran until the multi-hour infrastructure backstop.
- **Roadmap generator requires machine-checkable verification.** The roadmap-converter's "How we'll check" guidance now bans subjective, human-eyeball criteria ("visually confirm…") and requires a headless, programmatic pass/fail (e.g. a DOM / computed-style assertion for visual phases), so a generated check can't trap the reviewer in an unverifiable loop.
- **Orchestrator-control rules for pipeline agents.** The planner, executor, and reviewer now carry a standing "Orchestrator Control" instruction set: end the turn the instant the output sentinel is written, and treat any `[ORCHESTRATOR CONTROL]` message as an authoritative stop signal. These rules are also re-injected after context compaction, so a long run can't silently drop them.

### Changed
- The stop message the orchestrator sends to interrupt an agent is now a short, authoritative directive, replacing wording that some models misread as adversarial ("untrusted") content and acted on instead of obeying.

### Fixed
- `install.sh` now deploys all four roadmap-converter skills — the `format-correction` skill was previously omitted from the deploy loop and only reached the runtime via a manual copy.
- **"Reset Reviewer" now grants a full fresh retry budget.** After the reviewer's automatic retries were exhausted, clicking **Reset Reviewer** from the escalation panel previously gave the reviewer only a single attempt before it escalated again — the internal contract-failure and verification-retry counters survived the reset, so they were already at their limit (the counter was observed climbing 3 → 4 → 5 across three resets). Reset Reviewer now clears those counters, the same way **Reset Execution** already does for the executor, so each reset restores the reviewer's complete retry budget.
- **"Reset Execution" now also restores the reviewer's full retry budget.** Resetting execution from the escalation panel reruns the executor and then hands its brand-new output to the reviewer for a fresh review. The reviewer's own contract-failure and verification-retry counters previously survived that reset, so if they were already at their limit the reviewer escalated again on its very first verdict (the same "fast fail" symptom as the Reset Reviewer fix above, and visible as three already-failed reviewer attempts the instant review began). Reset Execution now clears those reviewer counters too, so the executor's fresh output gets a genuine, complete review budget.
- **Reviewer infrastructure failures are reported with their real cause.** When the reviewer's model server returns an error mid-review — for example a 500 from GPU contention or model eviction — rather than the reviewer genuinely failing to produce a verdict, the escalation now names that as the cause and carries a distinct error code, instead of the misleading "reviewer ended without a verdict (gave up or was cut off)." In this case the implementation is often correct, so the message points you at the model host rather than the code. Automatic fresh-session retries are unchanged.
- **Stalled or runaway agent sessions are now interrupted reliably.** The orchestrator decides whether an agent is still working by reading its session transcript rather than a short activity-timer heuristic — the old check could misread an agent that was mid–model-call as idle and skip the very interrupt it needed to perform. A still-streaming agent is now stopped; one that has genuinely finished is left alone (no gratuitous "stop" turn). All four interrupt paths (retry, stall/timeout, escalation, reviewer re-review) now share one mechanism.
- **Aborts no longer report a false "verify failed" in the activity feed.** After interrupting a session the orchestrator waits for it to actually go quiet instead of probing once immediately; the prior single-shot check tripped on the interrupt's own acknowledgement turn and flagged nearly every abort as failed. The warning now appears only for a genuine runaway that keeps streaming.
- **"Queue stalled" no longer floods the activity feed.** A halted queue records the stall once, when it happens, instead of re-emitting an identical event on every polling cycle (which could pile up dozens of duplicate rows over a long hold).
- **Abort outcomes are labelled correctly in the activity feed.** A skipped abort (the prior agent had already finished) now reads "already finished — no interrupt needed" instead of the misleading "Abort attempted", and an unconfirmed abort is shown as its own distinct state.
