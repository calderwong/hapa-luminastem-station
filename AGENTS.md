# Hapa LuminaStem Station Agent Guide

<!-- HAPA_ECOSYSTEM_AGENT_CONTEXT_START -->
## Ecosystem stage and claim discipline

- Treat this repository's Hapa-facing work as **First Pass / Prototype Stage** unless the owning docs explicitly declare a narrower, evidence-backed maturity for the capability in scope. Never imply a general stability, compatibility, availability, support, or production-readiness guarantee.
- `Core` means important to current ecosystem operation, not production-ready. Preserve explicit local states such as released, verified, MVP, scaffold, deprecated, or archive/reference, and keep each claim bounded to its evidence.
- Use Hapa as an artist kit: apps/nodes are work surfaces or specialized paints, Cards/Decks are reusable swatches and recipes, agents are paintbrushes, and protocols keep the canvas attributable and reversible. Begin from the nearest existing app, Card, agent pattern, or protocol as a jump-off point; inspect it, adapt it, verify it, and write useful evidence back.
- Preserve origin ownership, custody, authority, privacy, licenses, upstream attribution, and lineage. Hapa presence or integration never transfers upstream ownership.
- The open invite to for-profit and nonprofit teams is exploratory. Do not imply partnership, endorsement, acceptance, compatibility, decentralization, funding, nonprofit status, commerce capability, or commercial terms without separate evidence and explicit human approval.
- Canonical guidance: `$HAPA_FRONT_DOOR_ROOT/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md` ([public copy](https://github.com/calderwong/hapa/blob/main/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md)).
<!-- HAPA_ECOSYSTEM_AGENT_CONTEXT_END -->

## Node Role

`hapa-luminastem-station` is a local media/embodiment station for 3D audio, stems, media capture, and Gemini-backed analysis through a loopback FastAPI proxy. The canonical frontend is `luminastem-3d/`.

## Source Of Truth

- `README.md` defines verified repo shape, runtime surfaces, ports, auth, and checks.
- `luminastem-3d/` owns the active React/Three/Vite app.
- `hapa_luminastem_node/` owns the local FastAPI backend and Gemini proxy.
- `scripts/luminastem_station_ctl.py` and `scripts/luminastem_station_shell.swift` own station lifecycle helpers.
- `.mind/Comms/PROTOCOL.md`, `CAMPFIRE.md`, and `campfire-readme.md` preserve collaboration and context.
- `SECURITY.md` defines publication secret checks.

## Safe Edit Boundaries

- Keep backend and frontend dev servers loopback-first.
- Do not commit `.env`, `.node_token`, Gemini/API keys, media captures, generated loop packs, runtime logs, or build outputs.
- Treat the older `web/` tree as deprecated unless a task explicitly revives it.
- Preserve media provenance and session/export metadata when moving artifacts to `hapa-vault`.
- Read `.mind/Comms/PROTOCOL.md` before editing high-collision files.

## Hapa Connectivity

- Reads audio/video/media files, webcam/screen/mic captures, prompts, Gemini proxy config, and optional LLaDA proxy settings.
- Produces 3D scene state, media placements, stem/loop/session bundles, backend JSON responses, and runtime logs.
- Related nodes: `hapa-mlx-station`, `hapa-song-registry`, `hapa-llada-node`, `hapa-telemetry-node`, Hapa wiki, Cymatica, and Overwatch operations.
- Heavy captures and media exports belong in the vault; source/docs and tiny fixtures belong in Git.

## Completion Commit Protocol

- A source or documentation task is not complete until its intended changes are verified and recorded in a focused commit.
- Before committing, inspect the worktree and staged diff, then stage only the files intended for the task.
- Never commit credentials, runtime databases, logs, generated media, build outputs, private payloads, or workstation-specific absolute paths.
- Use a focused commit message, preserve the repository's configured identity, and never rewrite global Git identity settings.
- A commit does not authorize a push, merge, deployment, or other external action; those require the task's explicit authority.
- If required verification fails, the task is not complete: keep the failure visible and report the blocker.

## Verification

```bash
python3 -m compileall hapa_luminastem_node scripts
cd luminastem-3d && npm run build
```

Run Gemini-required self-tests only when credentials are configured intentionally.


## New Application Build Gate

Whenever an agent picks up, resumes, or receives a handoff for a new application build task, it MUST complete this gate before implementation:

1. Re-read `$HAPA_FRONT_DOOR_ROOT/docs/HAPA_PROTOCOL_STANDARDS.md` on every pickup, resume, or handoff; a prior task review does not carry forward.
2. Confirm the intended app root and repository boundary. Every new standalone app MUST be initialized as its own Git repository before implementation files are created. If the app intentionally belongs in a monorepo, verify that the app path is tracked by that repository before implementation; do not create an accidental nested repository.
3. Inspect `git status --short --branch`, then establish or update the app README and `AGENTS.md` so Hapa standards remain visible inside the repository.
4. Record the standards review and verified repository root in the task, handoff, session note, or append-only board evidence.
