---
name: verify-twin
description: End-to-end verification of QazTwin Lite before a commit or demo — runs tests, starts the server, imports the data pack via the API, checks the 3 reference losses, replays the IoT emulator and confirms an alarm. Use when asked to verify, check everything, or before pushing.
---
Run these steps from the repo root and report a PASS/FAIL table:

1. `uv run pytest -q` — all green.
2. Start the server in the background: `uv run qaztwin` (port 8000). Wait for `/api/health`.
3. Import: `curl -s -F files=@dataset/QazTwin_Lite_DataPack.xlsx http://localhost:8000/api/import`.
4. `curl -s http://localhost:8000/api/analysis` — losses within ±5% of 730 750 / 203 465 / 79 576, total 1 013 791 ₸.
5. `timeout 12 python3 dataset/iot_emulator.py --url http://localhost:8000/webhook --interval 1`
   then `curl -s http://localhost:8000/api/live` — node_2_vibropress must have status `alarm` with
   temperature, vibration and throughput violations.
6. Error handling: upload a bogus file (`-F files=@README.md`) → HTTP 400 with a Russian message.
7. Stop the server.
