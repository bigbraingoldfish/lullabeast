<p align="center">
  <img src="docs/assets/branding/banner-twilight.png" alt="Lullabeast" width="100%">
</p>

<div align="center">

[![Website: lullabeast.ai](https://img.shields.io/badge/website-lullabeast.ai-7c3aed.svg)](https://lullabeast.ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/bigbraingoldfish/lullabeast/actions/workflows/ci.yml/badge.svg)](https://github.com/bigbraingoldfish/lullabeast/actions/workflows/ci.yml)
[![Runs on OpenClaw](https://img.shields.io/badge/runs%20on-OpenClaw-c9962e.svg)](https://docs.openclaw.ai)
![Version](https://img.shields.io/badge/version-1.3.0-7c3aed.svg)
![Status](https://img.shields.io/badge/status-beta-orange.svg)
![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey.svg)

</div>

Lullabeast is an open-source, autonomous development pipeline built to get real, tested apps from local and cheap open-weight models such as Qwen, DeepSeek, Kimi, MiniMax, and GLM. Describe what you want to build in plain English, and your team of agents (planner, executor, reviewer) implements it phase by phase against a real git repository, with deterministic gate scripts checking every step, cost and token tracking per phase and per agent as it runs (when your models report usage), and an escalation path back to you when the agents get stuck.

**See what it builds:** [Simple PII](https://github.com/bigbraingoldfish/simple-pii), a data privacy tool you can [try in your browser](https://bigbraingoldfish.github.io/simple-pii/). Lullabeast wrote all of its code and tests, running DeepSeek V4.1 Flash: 83 phases, 432 tests and $12.98 in model costs, with [every round documented](https://github.com/bigbraingoldfish/simple-pii/blob/main/docs/BUILD-HISTORY.md). [Six more builds](#more-builds) are below.

Lullabeast runs on [OpenClaw](https://docs.openclaw.ai/) and requires it: Lullabeast is the pipeline and dashboard, while the agents themselves run inside OpenClaw's runtime environment. The Docker image bundles a pinned, pre-configured OpenClaw, so the install path below needs nothing but Docker and an API key.

https://github.com/user-attachments/assets/084f1abd-6b5d-408e-b0b8-05046f2ac6c6

> **Beta, and honest about it.** Lullabeast builds working tools end to end, hard phases escalate to you by design, and bigger projects take more rounds. Most of what still goes wrong traces back to the spec, not the code: Simple PII worked as intended for $2.73, and the other 79% of its cost went into audit-driven rounds that made it release-ready. So your review of the PRD and roadmap counts most, and a spec review before the build is the next improvement to make. It's a single-user tool for a trusted machine, protected by a locally generated access token. Frontier one-shot models (the latest GPT, Gemini, and Claude) cost more and suit a different architecture, so it isn't built for them. Bug reports and suggestions are welcome.

---

## Why it exists

Open-weight models like Qwen, DeepSeek, Kimi, MiniMax, and GLM now write real software at a fraction of frontier prices, and some run on your own hardware. They're good, not flawless: they still trail the frontier, and benchmarks flatter them. Lullabeast gives them the structure to deliver, with gates around every phase. The structure is for the models; the gates are a safety net for the misses:

| What the safety net catches | How Lullabeast handles it |
|---|---|
| A file **disappears** without being declared | Every deletion has to be declared up front. If a file disappears that wasn't, the gate flags it and the phase re-runs. |
| The build **drifts from the spec** as it grows | Context is cleared between tasks and each one stays atomic, so focus stays narrow against a clear definition of done; the reviewer then confirms those principles held across the whole phase. |
| A phase **claims it's done** before the tests pass | A phase can't close until the gate confirms every required test exists, is structured correctly, and passes. |
| An agent **goes quiet** mid-turn | Each agent gets three real attempts before anything is flagged to you, and timeouts catch an agent that never starts or hangs, so one dropped turn never sinks the run. |

---

## How it works

<p align="center">
  <img src="docs/assets/diagrams/workflow.png" alt="How a run works. Setup, once per project: the idea, in plain English; a PRD, which prd-creator turns it into; a roadmap of ordered phases, which roadmap-converter builds. Per phase, until the roadmap is done: the planner writes the plan and specifies the phase's tests up front; the executor writes those tests, then the code that makes them pass, and runs them; the reviewer checks the result behaves and passes it forward or sends it back to the executor. A plain-Python gate checks the evidence after each step, and a phase the reviewer passes is committed and merged. When a gate can't be satisfied, the run stops and asks you. An optional completion report closes the roadmap." width="1008">
</p>

One orchestrator runs this loop and owns git: it commits and merges each phase the reviewer passes. Queue several projects and Lullabeast works them in order, honoring dependencies between them.

---

## Examples

### Flagship: Simple PII

<p align="center">
  <a href="https://bigbraingoldfish.github.io/simple-pii/"><img src="docs/assets/demos/simple-pii.png" alt="Simple PII cleaning a support-ticket file: names, emails and phone numbers swapped for placeholders like [NAME_1], and a possible card number waiting for the user to decide" width="720"></a>
</p>

One offline web page that finds personal details in a file, swaps them for placeholders before the file goes to an AI, and puts the real values back in the AI's answer. It's the first project Lullabeast took from idea to open-source release: one build, then eight rounds, each scoped from an audit or review of the round before. Of its 83 phases, 69% passed on the first try and one escalated, in 37 hours of active build time.

[Try it](https://bigbraingoldfish.github.io/simple-pii/) · [Repository](https://github.com/bigbraingoldfish/simple-pii) · [How it was built, round by round](https://github.com/bigbraingoldfish/simple-pii/blob/main/docs/BUILD-HISTORY.md)

### More builds

These six come from my benchmark suite, and DeepSeek V4.1 Flash wrote all of them. Each finished app was then scored by acceptance tests the agents never saw: **208 of 217 passed**. Under each: phases, active build time, billed model cost, and hidden tests passed.

<table>
<tr>
<td width="50%" valign="top"><img src="docs/assets/demos/seabeast.webp" alt="SeaBeast III: a loaded container ship riding a rough sea at golden hour"><br>
<b>SeaBeast III</b>: a container ship in open sea, its waves, motion, foam and spray computed live in the browser.<br><sub>19 phases · about 34 h · about $10 · 35/42 tests</sub></td>
<td width="50%" valign="top"><img src="docs/assets/demos/sandbeast.webp" alt="SandBeast II: a pixel volcano pouring lava into a lake beside a cabin, with the palette of elements on the left"><br>
<b>SandBeast II</b>: a falling-sand lab with 26 elements, 54 reactions and a recipe book to fill in.<br><sub>10 phases · 2.9 h · $0.58 · 55/55 tests</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="docs/assets/demos/flowbeast.webp" alt="FlowBeast: an eleven-step order workflow lighting up green as its run is replayed"><br>
<b>FlowBeast</b>: a workflow builder with nine node types, versioned saves and step-by-step run replay.<br><sub>16 phases · 6.5 h · $2.42 · 28/29 tests</sub></td>
<td width="50%" valign="top"><img src="docs/assets/demos/runbeast.webp" alt="RunBeast: a playhead crossing a timeline of planner, executor and reviewer turns, with the active agent highlighted below"><br>
<b>RunBeast</b>: replays real Lullabeast runs, showing who was working, what a gate stopped and what each phase cost.<br><sub>11 phases · 2.5 h · $0.63 · 26/26 tests</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="docs/assets/demos/deskbeast.webp" alt="DeskBeast II: a support queue sorted by SLA, with breached tickets in red and tickets at risk in amber"><br>
<b>DeskBeast II</b>: a service desk living through a simulated day, with SLA countdowns and rules you can edit.<br><sub>15 phases · 4.0 h · $0.91 · 29/29 tests</sub></td>
<td width="50%" valign="top"><img src="docs/assets/demos/foliobeast.webp" alt="FolioBeast: a portfolio overview with value, returns, an allocation donut and a chart against the benchmark"><br>
<b>FolioBeast</b>: portfolio reporting, with returns against a benchmark and a printable client report.<br><sub>13 phases · 3.4 h · $0.68 · 35/36 tests</sub></td>
</tr>
</table>

SeaBeast III was the hard one: it escalated five times and still misses seven hidden tests. The other five never escalated.

### Local and earlier builds

<table>
<tr>
<td width="50%" valign="top"><img src="docs/assets/demos/multilife.webp" alt="MultiLife: four colored teams of Game of Life cells fighting for territory"><br>
<b>MultiLife</b>: Conway's Game of Life as a war between teams. A local Qwen 3.6 27B built it in 3.5 hours, and all 11 phases passed on the first try. <a href="https://lullabeast.ai/living-proof">Play it</a> beside the same spec built on cloud models.</td>
<td width="50%" valign="top"><img src="docs/assets/demos/pictionary.webp" alt="SVG Pictionary: a model drawing a rainbow in live SVG while other models and a human guess"><br>
<b>SVG Pictionary</b>: one model draws in live SVG while the others, and you, race to guess, with several LLM calls running at once. Built on GLM 5.2 and Kimi K2.7 Code.</td>
</tr>
</table>

[`examples/`](examples/) has the exact PRD and roadmap behind both, plus [GridBeast](examples/gridbeast/PRD.md) and [Regex Tester](examples/regex/PRD.md), also built locally, and [2048](examples/2048-api/PRD.md).

---

## Run it your way

Lullabeast is model-agnostic. OpenClaw owns all model configuration, so you choose the cost/quality trade-off:

| Mode | What runs the agents | Trade-off |
|---|---|---|
| **Budget cloud** (best results so far) | Open-weight multi-modal models via your OpenRouter key (e.g. DeepSeek, MiniMax, GLM, Kimi, Qwen) | Cheap per token; your key, your provider |
| **Fully local** | Validated on a single RTX 4090 (48GB, modded) with `unsloth/Qwen3.6-27B-MTP-GGUF` & `llamacpp/Qwen3.6-27B` (both q8_0); [wiring guide](deploy/README.md#local-models-on-the-host) | No cloud in the loop; front-end (UI) phases are the weak spot, with the most failures and retries |
| **Hybrid** | Local for **escalation + executor** (where most of the work, and the cost savings, happen), cloud for **planner and/or reviewer** (cheap to build a strong foundation and review thoroughly) | Often the best cost/quality balance; still being tuned |

**Model notes.** The **executor** and **reviewer** require a **multi-modal** model (the reviewer checks UI phases from screenshots), and the **planner** benefits from one. Give the **roadmap-converter** your strongest model: it runs only for conversion, so that's where an expensive model pays off. Keep the idea-to-PRD chat (`prd-creator`) on a cloud model, where its drafts are noticeably better.

---

## Quick start

### Requirements

- **Docker** with the Compose plugin, v2.24 or newer (`docker compose version`).
- **A model provider**: an [OpenRouter key](https://openrouter.ai/keys) (the shipped defaults; a few dollars of credit is enough) or a [local model server](deploy/README.md#local-models-on-the-host). No file editing needed: the dashboard asks on first boot.
- **Hardware**: 2 CPU cores, 2-4 GB RAM (Playwright/Chromium is the heaviest resident), and a few GB of disk for the image, state, and generated project repos. No GPU unless you run models locally.

Everything else (OpenClaw, Python, Node, Chromium) ships inside the image, pinned and pre-configured.

### Install & run

```bash
git clone https://github.com/bigbraingoldfish/lullabeast.git && cd lullabeast/deploy
cp .env.example .env    # optional: the dashboard asks for the key if you skip it
mkdir -p projects && docker compose up -d && docker compose logs -f
```

On Windows, run these lines in Git Bash with Docker Desktop running ([Windows notes](deploy/README.md#windows-notes)).

The container runs detached, so Ctrl+C in the log view stops the view, not the container. When the log ends with the doctor's verdict (the built-in health check) and a banner holding your dashboard URL, open that URL on the machine running Docker; it carries your access token and keeps your browser signed in for 30 days. First boot is slower and sends one tiny agent run on your key. The doctor only checks that the gateway accepted it, so a key your provider rejects still boots green, with the error in the log.

The full container contract (environment variables, volumes, upgrades, customization, hardening) is in **[deploy/README.md](deploy/README.md)**.

> **Spend warning:** agent pipelines are token-hungry. Cache reads dominate and bill at a fraction of fresh input, but bills are real; watch the Monitor's cost strip on your first runs.

### Your first run

The repo bundles a known-good sample project, a deliberately tiny single-file Snake game ([examples/first-run-snake](examples/first-run-snake)), and the dashboard loads it for you with one click. No terminal, no file authoring:

1. **Open the dashboard** at the tokenized URL from the boot log.
2. **Enter your key if asked.** Without a key in `deploy/.env`, the dashboard opens a short setup wizard: paste an OpenRouter key (there's a link to create one; it needs a small credit balance) or pick a detected local model server, check the prefilled agent assignments, and finish. The model gateway restarts and unlocks the pipeline on its own.
3. **Take the welcome tour.** It shows the Snake project's three documents: the PRD (what to build), the roadmap (the phased plan), and the verification contract (how success is checked). Click **Load the demo project**, confirm the repository on Setup & Preflight, run preflight, and add it to the queue; the automatic queue starts the build. Replay the tour any time from **Settings**.
4. **Watch it build** in the **Pipeline Monitor** as it plans, builds, and reviews each phase.
5. **Play it.** The finished game lands at `projects/first-run-snake/index.html` on your computer (the `./projects` folder next to `docker-compose.yml` is mounted into the container).

### Developing Lullabeast

Contributors develop in the **[development container](deploy/README.md#development-container)**: the same sandboxed environment users run, with the working tree mounted live and its own ports and state, so it runs beside a normal install. **[SETUP.md](SETUP.md)** is the reference for any running instance: the project contract, failure playbooks, OpenClaw configuration, and cost metrics.

---

## The dashboard

<p align="center">
  <img src="docs/assets/screenshots/pipeline-monitor.png" alt="Pipeline Monitor, the live planner, executor, reviewer loop mid-run" width="720">
  <br><em>The Pipeline Monitor mid-run: live planner, executor, reviewer loop, per-phase metrics, activity feed.</em>
</p>

**Look before you install.** **[Tour the dashboard](https://lullabeast.ai/walkthrough)**. It's a snapshot preview of the interface from the MultiLife (Conway) build.

- **Project Ideas:** chat an idea into a PRD, then generate the roadmap + verification contract.
- **Setup & Preflight:** point at a project repo, run preflight checks, launch the pipeline.
- **Settings:** pick each agent's model, refresh a local server's models, and check your install on the **Health** card, with a fix hint for anything red.
- **Pipeline Monitor:** watch the live planner, executor, reviewer loop, per-phase metrics, and a real-time activity feed; recover from git errors or answer escalations.
- **Queue:** line up multiple projects with dependency ordering; Lullabeast runs them sequentially.
- **Cost & token visibility:** per-phase and per-agent cost/token breakdowns, live during a run and recallable after, in both the Monitor and the Queue (shown when your models report usage).

---

## Security

- **The dashboard and `/api/*` require an access token** (`AUTODEV_UI_TOKEN`, generated at container boot). Open the tokenized URL printed at startup to authorize your browser; scripts send the token as a `Bearer` header. This is single-user, local-tool auth: one shared token, no accounts, roles, or audit trail.
- **Stay on loopback anyway.** Bind to **`127.0.0.1`** (the default); the server refuses non-loopback requests unless a token is configured. Never expose the raw port to the internet; anything beyond a trusted LAN belongs behind a reverse proxy + TLS. See [SECURITY.md](SECURITY.md) and [SETUP.md: Security and network exposure](SETUP.md#security-and-network-exposure).
- The pipeline **executes agent-written code on the host** under your user account. Treat Lullabeast as operator tooling for a trusted machine, not a multi-tenant service.
- Secrets (the dashboard token `AUTODEV_UI_TOKEN` and the webhook Bearer token `AUTODEV_HOOKS_TOKEN`) live in `.env` (gitignored). Never commit them in `ui/config.json` or any tracked file.

---

## Troubleshooting

Start with the doctor: it checks every known silent-failure mode in one pass and prints a fix hint for each red item. It renders as the **Health** card on the dashboard's Settings screen, or run it from a shell:

```bash
docker compose exec lullabeast python -m autodev.installer.doctor
```

Common symptoms and their fixes are in [SETUP.md](SETUP.md#common-symptoms), with the deeper [silent failure modes](SETUP.md#silent-failure-modes-four-cases) after them.

---

## Project layout

The pipeline lives in `autodev/` (orchestrator, gate scripts, skill library, agent identities, and the OpenClaw plugin), the FastAPI server and single-file React dashboard in `ui/`, and the Docker install in `deploy/`. Pipeline state lives in `<repo>/.autodev/`, and OpenClaw's config and agent workspaces under `~/.openclaw`. `ui/server.py` and `autodev/pipeline/orchestrator.py` are intentionally single-file to keep control flow auditable; read [CLAUDE.md](CLAUDE.md) before refactoring either. The full spec is [autodev/docs/PIPELINE-SPEC.md](autodev/docs/PIPELINE-SPEC.md).

---

## Documentation

| Doc | What it covers |
|---|---|
| [deploy/README.md](deploy/README.md) | The Docker install: env contract, volumes, upgrades, customization, hardening, the development container |
| [SETUP.md](SETUP.md) | Reference: project contract, failure playbooks, openclaw.json requirements, doctor, cost metrics |
| [GLOSSARY.md](GLOSSARY.md) | Dashboard terminology (pipeline/queue states, skills, metrics) |
| [CLAUDE.md](CLAUDE.md) | Complete contributor orientation and architecture deep-dive |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Dev setup, PR conventions, adding skills |
| [SECURITY.md](SECURITY.md) | Security model and vulnerability reporting |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Community expectations for participation (Contributor Covenant) |
| `autodev/docs/PIPELINE-SPEC.md` | The architecture spec / single source of truth |

---

## License

[MIT](LICENSE) © 2026 Lullabeast contributors.
