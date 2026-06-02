# Hapa LuminaStem Station Agent Guide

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

## Verification

```bash
python3 -m compileall hapa_luminastem_node scripts
cd luminastem-3d && npm run build
```

Run Gemini-required self-tests only when credentials are configured intentionally.
