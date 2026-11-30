# Hapa LuminaStem Station Interfaces

The backend is loopback-first at `http://127.0.0.1:8732`; the active React +
Three.js UI is `luminastem-3d/` and normally serves locally on port `3000`.

| Surface | Entry | Boundary |
| --- | --- | --- |
| API | `GET /health`, bearer `GET /capabilities`, bearer `POST /v1/gemini/generateContent` | Gemini use requires an explicitly configured local key. |
| UI | `cd luminastem-3d && npm run dev` | Canonical visualization/capture workbench; the older `web/` tree is deprecated. |
| Lifecycle | `python3 scripts/luminastem_station_ctl.py start|status|stop` | Helper, not yet a documented stable node CLI contract. |

Run `python3 -m compileall hapa_luminastem_node scripts` and
`cd luminastem-3d && npm run build` for the source gate. Do not treat a
frontend build as proof of Gemini runtime access.
