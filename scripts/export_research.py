#!/usr/bin/env python3
"""Export Claude Code research-subagent transcripts into docs/research/.

Each research subagent run by Claude Code leaves a JSONL transcript. This script pulls out, for every agent,
the exact prompt it was given and the final report it handed back, plus how many searches and tool calls it made,
and writes one Markdown file per agent and an index. Usage: python3 scripts/export_research.py <tasks-dir>
"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

AGENTS = [  # (round, agent id, slug, title)
    (1, "a8c0541e5a896ba05", "global-market", "Global market: lite twins and startups"),
    (1, "a7e0bf8901759021a", "kazakhstan-sme-context", "Kazakhstan SME manufacturing context"),
    (1, "ad3747e2b68b6a635", "llm-math-hybrid-patterns", "Technical patterns: LLM + deterministic maths"),
    (1, "afcf4233cf27f4138", "judge-critique", "Skeptical judge: risks, scope, demo script"),
    (2, "a75ad4e2515dc12f6", "competitor-ux-teardown", "UX teardown of competitor products"),
    (2, "ae2f95275c37cec1d", "domain-concrete-metal-flour", "Domain knowledge: precast concrete, metal, flour"),
    (2, "a9f871d039f3a230a", "claude-api-features", "Claude API features for our agents"),
    (2, "a2d61d3649060da92", "data-pack-insights", "Every insight computed from the data pack"),
    (2, "abfa9b211eaee636b", "differentiation-ideas", "Differentiation ideas, scored"),
    (2, "addddbfcecb95a4b3", "digital-twin-concepts", "Digital twin concepts and simulation"),
    (2, "ae74941497c8eb99d", "winning-hackathons", "What wins hackathons; README and video"),
    (2, "a12dc764c3baecb80", "iot-1c-business-model", "IoT, 1C integration and business model"),
    (3, "aded92ecec80832c0", "enterprise-twins-feature-map", "Enterprise twins: what $100k buys"),
    (3, "a817dd9e021051cb4", "ai-native-startups", "AI-native factory startups 2023-2026"),
    (3, "aaca5d6f2fa15e330", "research-papers", "Research papers: LLMs and digital twins"),
    (3, "aaeb56715432ec0a3", "sme-user-research", "User research: SME manufacturers"),
    (3, "a2d27570b1fc753c3", "generative-visuals-motion", "Generative visuals and motion options"),
    (3, "a26a9458e1532fbfe", "lite-versions-of-enterprise-features", "Lite versions of 14 enterprise capabilities"),
    (3, "a2f9877d169b4149d", "why-twins-fail", "Why digital twins fail; SME adoption"),
    (3, "ab8dbcc6793c17ff2", "open-source-building-blocks", "Open-source building blocks"),
    (4, "afb49999fff033247", "market-size-willingness-to-pay", "Customers, market size and willingness to pay"),
    (4, "a71bca117ee439f8c", "plant-equipment-integration-security", "Plant equipment, integration and OT security"),
    # round 5: beyond the brief (requested by the team at 17:10)
    (5, "a4d6e608813885081", "enterprise-vendors-in-detail", "Siemens, Dassault, Ansys, PTC, NVIDIA, Microsoft, AWS, Bentley"),
    (5, "aba67aa54b6cc85d5", "industrial-operations-vendors", "GE Vernova, Siemens Energy, Ericsson, Nokia, Cognite, Hitachi, Accenture, Oracle"),
    (5, "afccc5e8ae8642e89", "twin-startups-in-detail", "17 digital-twin startups, incl. Dualizer and Verno"),
    (5, "a40eac40d8e0260de", "video-to-visual-twin", "Phone video to a visual twin with a local VLM (tested on this Mac)"),
    (5, "ae31577b56415519b", "messy-excel-ingestion", "Messy Excel: research and a measured prototype"),
    (5, "a28a880d728a8eab2", "higgsfield-pattern", "Higgsfield: how it works and what carries over to plant twins"),
    # round 6: independent review and build agents
    (6, "a893aad6b10ee22ea", "reference-audit", "Independent audit of every figure against the data pack"),
    (6, "afdfa4694b9dc97fa", "security-review", "Security review of routes and parsers"),
    (6, "a8377073f6f932122", "ui-redesign", "English UI redesign in a separate git worktree"),
]


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")


def scrub(s: str) -> str:
    return re.sub(r"/Users/[^/\s]+/Developer/claude_code_hackathon/hack-[\w-]+", "<repo>", s)


def main(tasks_dir: str) -> None:
    out_dir = Path(__file__).parent.parent / "docs" / "research"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for n, (rnd, aid, slug, title) in enumerate(AGENTS, 1):
        path = Path(tasks_dir) / f"{aid}.output"
        if not path.exists():
            continue
        recs = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        prompt, report, model, tools = "", "", "", Counter()
        stamps = [r["timestamp"] for r in recs if r.get("timestamp")]
        for r in recs:
            msg = r.get("message") or {}
            if r.get("type") == "user" and not prompt:
                prompt = text_of(msg.get("content", ""))
            if r.get("type") == "assistant":
                model = msg.get("model") or r.get("requestedModel") or model
                for b in msg.get("content", []) or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        if b["name"] == "SubagentHandback":
                            vals = [v for v in (b.get("input") or {}).values() if isinstance(v, str)]
                            report = max(vals, key=len) if vals else report
                        else:
                            tools[b["name"]] += 1
        if not report:
            print(f"skip {slug}: still running")
            continue
        dur = ""
        if len(stamps) > 1:
            t0, t1 = (datetime.fromisoformat(s.replace("Z", "+00:00")) for s in (stamps[0], stamps[-1]))
            dur = f"{(t1 - t0).total_seconds():.0f} s"
        tool_str = ", ".join(f"{k} × {v}" for k, v in tools.most_common()) or "none (reasoning only)"
        name = f"{n:02d}-{slug}.md"
        (out_dir / name).write_text(
            f"# {title}\n\n"
            f"- Round: {rnd}\n- Model: `{model}`\n- Tool calls: {tool_str}\n- Duration: {dur}\n"
            f"- Started: {stamps[0] if stamps else ''}\n\n"
            f"## Prompt given to the agent\n\n```text\n{scrub(prompt).strip()}\n```\n\n"
            f"## Report handed back (verbatim)\n\n{scrub(report).strip()}\n", encoding="utf-8")
        rows.append((n, rnd, title, name, model, sum(tools.values()),
                     tools.get("WebSearch", 0) + tools.get("WebFetch", 0), dur, len(report.split())))
    lines = ["# Research agents: index (generated by scripts/export_research.py)", "",
             "| # | Round | Agent | Model | Tool calls | Web calls | Duration | Report words |",
             "|---|---|---|---|---|---|---|---|"]
    lines += [f"| {n} | {r} | [{t}]({f}) | `{m}` | {tc} | {w} | {d} | {wd} |" for n, r, t, f, m, tc, w, d, wd in rows]
    lines += ["", f"Total: {len(rows)} agents, {sum(r[5] for r in rows)} tool calls, "
                  f"{sum(r[6] for r in rows)} web searches/fetches, {sum(r[8] for r in rows)} words of findings."]
    (out_dir / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-1:]))
    print(f"wrote {len(rows)} reports")


if __name__ == "__main__":
    main(sys.argv[1])
