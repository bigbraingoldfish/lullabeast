# Lullabeast, zoomed

Lullabeast explained in levels, from one line down to the rules the code enforces, for v1.2.0 (`06ee88e`). This file holds levels 0 to 2. The repo's own [README](../../README.md) is still the place to start. Deeper levels: [DESIGN.md](DESIGN.md), then the two mechanics docs.

**State:** reviewed 2026-11-25 · **Kind:** shared

## Magic

- Magic. <!--claim L0-magic -->

## The pitch

- You describe an app, and it gets built. <!--claim L1-pitch -->

## What it does

- You describe an app in plain English. Lullabeast turns that into a plan of phases and builds it one phase at a time, in a real git repository. <!--claim L2-idea-to-app name="Idea to app" -->
- Three AI agents work on each phase. A planner plans it, an executor builds it, and a reviewer checks it. <!--claim L2-team name="Three agents" -->
- After every agent step, a plain Python check decides whether the work may move on. No AI is involved in that check. <!--claim L2-gates name="Plain checks" -->
- When the agents get stuck, Lullabeast stops and asks you, instead of guessing. <!--claim L2-stuck name="Stops and asks" -->
- Lullabeast does not run the AI models itself. The agents live in a separate program called OpenClaw, and Lullabeast drives them. <!--claim L2-openclaw name="Drives OpenClaw" -->
- A dashboard lets you start a build, watch it, line up more projects, and see what each phase cost. <!--claim L2-dashboard name="The dashboard" -->

## Docs

| Doc | What's in it |
|---|---|
| [DESIGN.md](DESIGN.md) | Level 3, how one run works, and level 4, the parts, for all of Lullabeast |
| [mechanics/phase-loop.md](mechanics/phase-loop.md) | Level 5 for the first slice: the rules of one phase going through its gates |
| [mechanics/idea-to-roadmap.md](mechanics/idea-to-roadmap.md) | Level 5 for the second slice: the rules from an idea to its roadmap |
| `zoom.json`, `zoom.lock.json` | Where the code is, and which claims were accepted against which code |
| `zoom.notes.jsonl` | Verdicts and notes on the claims |

The words are the repo's own [GLOSSARY.md](../../GLOSSARY.md).

## How the claims work

Each sentence that ends in a hidden claim marker, an HTML comment, is one claim. The marker names the claim one level up that it supports and, at levels 4 and 5, the code that makes it true. `zoom.lock.json` fingerprints that code as it was when the claim was accepted, so a change under a claim shows up as a claim to check again.
