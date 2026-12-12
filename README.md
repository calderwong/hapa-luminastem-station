# Hapa LuminaStem Station

[Interface coverage and verification](docs/FEATURE_PARITY.md)

Hapa LuminaStem Station is a local-first Hapa media/embodiment node: a React + Three.js music visualization workbench backed by a loopback FastAPI node that proxies Gemini calls behind bearer-token auth.

This README separates verified repository facts from inferred ecosystem role. Verified facts come from the files in this repository as of 2026-05-21; runtime status is only claimed where a command was run in this sweep.

## Verified repository shape

- `luminastem-3d/` — canonical Vite + React + Three.js frontend. The older `web/` tree is deprecated and should be ignored for active work.
- `hapa_luminastem_node/` — FastAPI backend package.
- `scripts/luminastem_station_ctl.py` — start/stop/status/restart/shell helper for the backend + frontend pair.
- `scripts/luminastem_station_shell.swift` — macOS Swift launcher that streams backend/frontend logs to the terminal.
- `.mind/Comms/PROTOCOL.md` — local multi-agent collaboration protocol.
- `campfire-readme.md` and `CAMPFIRE.md` — mythopoetic/campfire context for the station.
- `artifacts/runtime/` — generated runtime state/log output; intentionally gitignored.

## Inferred Hapa ecosystem role

Within Hapa, LuminaStem is best treated as an embodiment/media station: it turns audio, captured media, loops, and AI-generated analysis into spatial/visual interfaces for operators and Phamiliars. It is adjacent to Cymatica/media-generation work and to the local node mesh, but this repository itself currently verifies only the LuminaStem frontend plus its local Gemini proxy node.

Global wiki anchor: [[Nodes/Existing/hapa-luminastem-station]] in `${HAPA_SYSTEM_ROOT}/canon/wiki/hapa-worldbuilding-wiki/SOURCE`.

## Runtime surfaces

### Backend node

- Default URL: `http://127.0.0.1:8732`
- Default host is loopback-only unless `HAPA_LUMINASTEM_NODE_ALLOW_NON_LOOPBACK` or `HAPA_LUMINASTEM_ALLOW_NON_LOOPBACK` is truthy.
- Token source order: `HAPA_LUMINASTEM_NODE_TOKEN`, token file, generated token.
- Default token file: `.node_token` in the repository root.
- Public endpoint:
  - `GET /health`
- Bearer-token endpoints:
  - `GET /capabilities`
  - `POST /v1/gemini/generateContent`

### Frontend

- Canonical frontend directory: `luminastem-3d/`
- Dev server command: `npm run dev`
- Vite config pins dev host to `127.0.0.1` and port `3000`.
- Vite proxy routes:
  - `/__hapa/luminastem/*` -> LuminaStem backend, with `Authorization: Bearer <token>` injected when available.
  - `/__hapa/llada/*` -> optional LLaDA node target when configured.

## Inputs and outputs

Verified / documented inputs:

- Audio/video/media files imported in the frontend.
- Webcam, screen, and microphone captures through the Media Suite v2 UI.
- Optional backend-only Gemini API key via `GEMINI_API_KEY`, `HAPA_LUMINASTEM_GEMINI_API_KEY`, or `GOOGLE_API_KEY`.
- Optional node configuration via `HAPA_LUMINASTEM_NODE_*` environment variables.

Verified / documented outputs:

- Browser-side 3D scene state, media placements, stems, loop packs, and session/export bundles.
- Backend JSON responses from `/health`, `/capabilities`, and the Gemini proxy.
- Runtime logs/state under `artifacts/runtime/` when launched through `scripts/luminastem_station_ctl.py`.

## Quickstart

### 1. Backend setup

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and set GEMINI_API_KEY if Gemini proxy calls should work
python3 -m hapa_luminastem_node
```

The backend writes `.node_token` on first run when no token already exists.

### 2. Frontend setup

From `luminastem-3d/`:

```bash
npm install
npm run dev
```

Open the Vite URL shown in the terminal, normally `http://127.0.0.1:3000`.

### 3. Station launcher

From the repository root:

```bash
python3 scripts/luminastem_station_ctl.py start
python3 scripts/luminastem_station_ctl.py status
python3 scripts/luminastem_station_ctl.py stop
```

On macOS, the shell launcher can stream both processes in one terminal:

```bash
python3 scripts/luminastem_station_ctl.py shell
# or directly:
swift scripts/luminastem_station_shell.swift
```

## Verification commands

Cheap checks used for this documentation/licensing sweep:

```bash
python3 -m compileall hapa_luminastem_node scripts
cd luminastem-3d && npm run build
```

Runtime smoke test, after the backend is running:

```bash
python3 -m hapa_luminastem_node.self_test
```

Require Gemini proxy success:

```bash
python3 -m hapa_luminastem_node.self_test --require-gemini
```

## Collaboration protocol

Before editing high-collision files, read `.mind/Comms/PROTOCOL.md` and leave a session note in `.mind/Comms/`. Hot files include `luminastem-3d/App.tsx`, `luminastem-3d/vite.config.ts`, `luminastem-3d/package.json`, `hapa_luminastem_node/server.py`, `hapa_luminastem_node/config.py`, and `requirements.txt`.

## License and attribution

Project-level license: MIT, copyright Hapa.ai / Calder Wong. See `LICENSE`.

Third-party packages retain their own licenses. Do not remove dependency license notices from `node_modules`, package metadata, generated bundles, vendored code, or other upstream materials.

### Bananas attribution option

Contributors may opt into Bananas work-contribution tracking for attribution. Bananas is an attribution/accounting layer for recognizing human and agent contributions; opting in is not required to receive the MIT license grant and does not replace normal commit history, issue references, or third-party license obligations.


<!-- HAPA-README-QUALITY-PASS-2026-05-22 -->

## Hapa ecosystem context

<p>
  <img src="docs/assets/hapa-ecosystem-context/overview.jpg" alt="Hapa ecosystem context visual showing modular nodes, human and AI-agent interfaces, Hapa Cards, avatar-agents, Second Brain, and wiki enrichment loop" width="100%">
</p>

### Shared ecosystem pattern

Hapa is built as a constellation of modular nodes. Each node owns a focused capability, but participates in a shared protocol for provenance, handoff, cards, memory, and operations.

Every node is designed for both human operators and AI agents. The target contract is three surfaces: a UI for direct human review/control, an API for node-to-node and agent calls, and a CLI for scripted runs, audits, and handoffs. Individual repos may be at different maturity levels, but the public contract is that humans and agents can inspect, operate, and verify the node.

Hapa nodes power AI agents and avatar-agents that build new nodes and enhance existing ones. As work moves through the ecosystem, it is mined for utility, wisdom, and repeatable logic, then distilled into Hapa Cards: portable packets of skills, context, memories, and operational patterns.

Humans and AIs use Hapa Cards to discuss, ideate, prototype, and deploy increasingly complex workflows through a playable, card-collecting mechanic. Collaboration history, skills, work artifacts, and canonical decisions are stored in [hapa-second-brain](https://github.com/calderwong/hapa-second-brain), enriched into [Hapa Worldbuilding Wiki](https://github.com/calderwong/hapa-worldbuilding-wiki) entries, and converted back into cards. Avatar-agents can also be combined or specialized into purpose-built identities with their own storage, lore, canon, card decks, skills, and protocols.

### Purpose

Prototype station for 3D/audio stem visualization and media-suite experiments linking Cymatica-style spatial media with Hapa UI patterns.

### Current status

- Status: **prototype media station**.
- Local source root: `${HAPA_NODE_ROOT}`.
- This README is intended to be useful to both human operators and future agents: it should explain what the node is for, what it consumes, what it emits, how it connects to other Hapa nodes, and what should stay out of git.

### Inputs

- Audio stems, media-suite prompts/configuration, prototype zip/source assets

### Outputs

- 3D/stem visualizations, prototype UI builds, media-capture artifacts

### Interfaces

- Vite/React/Three prototype assets
- Static web entrypoints
- Prototype documentation

### Related Hapa nodes

- [Hapa AG / Dev Proto](https://github.com/calderwong/hapa-dev-proto-private) — Primary local-first app; many nodes feed it cards, assets, chat, debug, or projection data.
- [Hapa Worldbuilding Wiki](https://github.com/calderwong/hapa-worldbuilding-wiki) — Canonical Markdown graph for lore, nodes, names, cards, systems, and provenance.
- [Overwatch](https://github.com/calderwong/overwatch) — Operations map: inventory, source index, task inbox, protocols, and runbooks.
- [Hapa Telemetry Node](https://github.com/calderwong/hapa-telemetry-node) — Discovery/monitoring hub for node health, capabilities, launchers, and relationships.
- [Hapa Keys Node](https://github.com/calderwong/hapa-keys-node) — Local key vault used by authenticated nodes and tools.
- [Hapa Lore Node](https://github.com/calderwong/hapa-lore-node) — Chronicle/canon service for daily progress, lore, and searchable wisdom.
- [Hapa Anvil Node](https://github.com/calderwong/hapa-anvil-node) — Card standardization/evaluation/forge node for turning raw card ideas into usable artifacts.
- [Hapa Janus World Node](https://github.com/calderwong/hapa-janus-world-node) — World-state truth kernel and event tape for Janus/desktop simulation work.
- [Hapa MLX Station](https://github.com/calderwong/hapa-mlx-station) — Apple Silicon media-generation station that produces visual/audio assets for cards, wiki, and production runs.
- [Hapa Lance Node](https://github.com/calderwong/hapa-lance-node) — Local indexing/projection layer for cards, wiki chunks, embeddings, and multimodal records.

### Operating contract

- Treat generated media, local databases, model weights, dependency folders, build outputs, app bundles, and secrets as runtime artifacts unless this README explicitly says otherwise.
- Prefer loopback/local operation first; expose network services only with explicit auth and operator intent.
- When this node produces artifacts for another node, record enough provenance for the receiving node or wiki page to recover the source path, command, prompt, or API request.
- Keep `README.md`, `LICENSE`, `NOTICE.md` where applicable, and repo-local screenshots current as the node evolves.

<!-- HAPA_NODE_ATLAS_DEMO:START -->
## See It In Action

<a href="https://calderwong.github.io/hapa-node-atlas/">
  <img src="https://calderwong.github.io/hapa-node-atlas/assets/atalas-hero-loop-poster.jpg" alt="Hapa Node Atlas live demo" width="360">
</a>

[Open the Hapa Node Atlas demo](https://calderwong.github.io/hapa-node-atlas/)
<!-- HAPA_NODE_ATLAS_DEMO:END -->

See the [interface contract](docs/INTERFACES.md) for local setup and behavior.
