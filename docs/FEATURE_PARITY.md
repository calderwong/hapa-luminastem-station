# LuminaStem Station interfaces

The [station helper](../scripts/luminastem_station_ctl.py) manages lifecycle. The [backend](../hapa_luminastem_node/server.py) handles provider calls. The [development proxy](../web/vite.config.ts) can supply the node bearer token to requests under `/__hapa/luminastem/`. Keep both listeners on trusted interfaces and provider keys on the backend.

**Provider cost and data boundary.** The [self-test](../hapa_luminastem_node/self_test.py) can send a real Gemini request whenever health reports `gemini_configured`, even without `--require-gemini`. For an inspection without provider access, read only health and capabilities. Do not use generation to test connectivity.

| Capability | API | CLI | UI | Data source | Auth | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Check station state | `GET /health` | `python3 scripts/luminastem_station_ctl.py status` | Workbench opens separately | Backend settings and process state | Public health, local access for helper | Compare the backend address and status. The configured flag only describes key availability. | partial |
| Inspect engines | `GET /capabilities` | No dedicated capability command confirmed | No dedicated engine inventory confirmed | Backend capability list | Node bearer | Check the advertised engines and compare with configuration without invoking them. | partial |
| Analyze content | `POST /v1/gemini/generateContent` | Self-test can issue a sample request | [Gemini service](../web/services/geminiService.ts) through the proxy | Submitted content and external provider response | Node bearer, backend key and permission to transmit and spend | Inspect the proxy rewrite and expected response using a fixture. Live provider success remains unverified. | partial |
| Arrange stems | No corresponding backend route | `npm --prefix web run build` checks packaging only | [Workbench](../web/App.tsx) playback and stem controls | Browser audio buffers and session state | Local access to authorized inputs | Test playback and positioning with a synthetic clip. A successful build leaves playback untested. | partial |
