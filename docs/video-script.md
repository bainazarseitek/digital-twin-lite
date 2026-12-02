# Demo video: shot list (2:00)

Record at 1080p with QuickTime (File → New Screen Recording) and narrate live. Before recording:
start the server (`uv run qaztwin`), pick **AstanaBetonProm** in the company list, **Sensors** → "Reset", browser
zoom 100 %, and a terminal ready with the emulator command.

| Time | What to do on screen | What to say |
|---|---|---|
| 0:00–0:15 | **Shop floor** opens; drag to turn the hall, scroll in | "A 16-person tile plant in Astana runs on Excel. This is its digital twin, built in a minute from that Excel and two PDF passports." |
| 0:15–0:35 | Press "Go to the problem": the press panel; scroll to "Money lost here" and "Maintenance forecast" | "The press is the bottleneck at 83 percent. It loses 730 thousand tenge a month to defects. The mould inspection is 5 hours overdue, and the wear model says vibration hits the limit in about 15 hours." |
| 0:35–0:50 | Click the "Defect rate" trend card: the chart and history | "Is today better than yesterday? Defects jumped to 7 percent five days ago; every point links to its rows in the log." |
| 0:50–1:05 | Type "add a packaging line after the press" and apply; then "work 3 shifts" | "Change the plant in words. The engine re-prices it: a third shift costs 3.8 million a month because demand does not grow." |
| 1:05–1:25 | Run the emulator in the terminal (or **Sensors** → "Simulate stream"); back on the floor the press turns red with the alarm | "Pro: sensors stream in. The press overheats, the floor shows the alarm, what it costs per hour, and the stop rule quoted from the passport." |
| 1:25–1:40 | Company list → "Шымкент Су", then "Караганда Металл Конструкция" | "Any industry: a water bottler where the filling line is the bottleneck, a metal works with copied meter readings." |
| 1:40–1:52 | **Assistant**: click "Which machine needs service first?" | "The assistant answers from the engine; every number is checked before you see it." |
| 1:52–2:00 | VS Code: `docs/claude-code-log.md`, terminal with `59 passed` | "Built today with Claude Code: 31 agents, a test hook that caught Claude's mistakes, and screenshots that caught the rest." |

If a take runs long, drop the Karaganda switch.
