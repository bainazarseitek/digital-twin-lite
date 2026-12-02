# What wins hackathons; README and video

- Round: 2
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 3, WebFetch × 2, ToolSearch × 1
- Duration: 45 s
- Started: 2026-12-02T10:50:00.574Z

## Prompt given to the agent

```text
Research (web search) what wins AI/agent hackathons in 2025–2026, especially Anthropic / Claude Code hackathons and "Claude Code Build Day" events, and Astana Hub hackathons in Kazakhstan. Find winning project write-ups, judges' notes, organizer guidance, and common reasons teams lose points.

The team's event scores: working solution 30 (end-to-end on realistic data, no stubs or hidden manual steps), technical quality 20 (launch strictly per README, input errors handled, results verifiable), use of Claude Code 20 (concrete significant contributions, verified and corrected; uses what the current model does well), value 15 (named user, clear problem, demonstrated improvement vs current approach), demo video ≤2 min 15 (judge can retell track, problem, Claude's contribution). Jury evaluates alone from the repo with no team present.

Deliver (max 700 words + Sources):
1. Patterns of winning submissions and of losing ones.
2. A README structure that scores maximum on "technical quality" when the jury runs it alone (sections, exact commands, troubleshooting, feature-to-brief mapping table, screenshots).
3. Best practices for a 2-minute demo video (structure, screen recording tools on macOS, captions, pacing), and how to show "Claude's contribution" convincingly (e.g., showing CLAUDE.md, hooks, subagents, tests catching an error, git history).
4. How judges can tell "real Claude Code usage" from superficial claims.
Do not write files.
```

## Report handed back (verbatim)

Caveat first: my searches found no published rubric or judges' notes for Astana Hub hackathons, and the Anthropic winner write-ups are secondary sources. Items marked [general] come from generic hackathon advice, not Anthropic or Astana Hub sources. Items marked [inference] are my extrapolation from your own rubric.

**1. Winning and losing patterns**

Winners, from the Opus 4.6 and 4.7 Anthropic hackathons:
- **Named domain user and real workflow.** CrossBeam was built by a lawyer for California permitting. MedKit scores medical students against published guidelines. Wrench Board serves independent electronics repair shops. ARIA targets equipment failures and work orders.
- **Measured before/after.** CrossBeam cut processing from 35 to 15 minutes by reading only the 3–5 relevant files out of 28.
- **Architecture that fits what the model is good at.**
  - CrossBeam used an orchestrator, 13 skills and 3 concurrent subagents.
  - Conductr kept the slow AI call off the fast audio loop and had a rule-based fallback.
- **Heavy tests and specs.** Elisa was built solo in a week with over 1,500 tests, and its author argues specs and tests matter more than the code.
- **Rubric weights.** One unverified copy of the Opus 4.6 rules lists Demo 30%, Impact 25%, creative use of Opus 25%, Depth and Execution 20%. If that is right, it points the same way as your rubric: a working demo, a real problem and real use of the model.

Losers [general]:
- A missing required item, such as the video or repo link.
- A README that does not run, or a demo that shows slides.
- A single giant commit at the end, which reads as suspicious.
- Stubs or hidden manual steps.
- Claims of AI use with no evidence.
- An unclear user or problem.

**2. README structure for "technical quality"**

Build the README around these sections, in order:
1. **One-paragraph pitch:** named user, problem, and a before/after number.
2. **Prerequisites with exact versions:** OS, Python/Node, and whether an API key is needed.
3. **Quick start:** copy-paste commands only, from `git clone` through install, `.env.example` copy, start, and the URL to open. State the expected output of each step and the expected run time (about 5 minutes).
4. **Run the tests:** one command, with the expected output (for example "N passed").
5. **Jury walkthrough:** numbered clicks or API calls using the shipped data pack, with the expected numbers. For QazTwin that means the 3 reference losses and the alarm after IoT replay, each with a tolerance.
6. **Feature-to-brief mapping table:** columns are brief requirement | where implemented (file or endpoint) | how to verify | status. [inference]
7. **Input error handling:** a table of bad input (wrong file, missing sheet, bad values), the response the user sees, and the test that covers it.
8. **Troubleshooting:** port in use, missing key, wrong Python version, blocked network. Each entry gives the symptom, the cause and the fix.
9. **Architecture:** a diagram or short description, plus known limitations stated honestly.
10. **Screenshots or GIFs** of each main screen, and the demo video link.
11. **Claude Code usage:** see section 4.

Add a one-command verify script, such as `make verify`. That is the strongest answer to "results verifiable". [inference]

**3. The 2-minute demo video**

Structure (about 120 seconds) [general]:
- 0:00–0:15: track, named user and problem. Judges form an opinion in the first 30 seconds.
- 0:15–1:20: the real product on realistic data, live and end to end, with no slides. Show a number that is checked and an input error being handled.
- 1:20–1:45: Claude's contribution, as proof clips (see below).
- 1:45–2:00: before/after value and a one-line recap of track, problem and Claude's role.

Production:
- **Recording on macOS:** QuickTime Player (File > New Screen Recording) or Cmd+Shift+5, or free OBS, or Loom.
- **Quality:** export at 1080p. Do not speed up footage and do not record on a phone.
- **Audio:** use a decent mic and a quiet room, and speak slowly. Burned-in captions help for muted viewing. Cut dead time. Avoid text-over-music with no narration.
- **Delivery:** script it, rehearse it, and submit early (30 or more minutes before the deadline), because uploads can fail.

Showing Claude's contribution, as short clips [inference]:
- CLAUDE.md on screen.
- A hook firing, such as the test hook.
- Subagents running, such as reference-auditor and ui-tester.
- A test or auditor catching a wrong number, then the fix.
- `git log` showing many incremental commits.
- One before/after diff of something Claude got wrong and you corrected.

**4. Telling real Claude Code use from a claim**

Judges looking at a repo alone can check [inference]:
- Is CLAUDE.md specific to the project (commands, conventions, gotchas), or generic?
- Is there a `.claude/` folder with working hooks, subagents and skills that match the code?
- Is the git history incremental and well messaged, with Co-Authored-By trailers?
- Is there a short "Claude log" in the README? It should list 3–5 concrete contributions (file or module), 2 or more errors Claude made and how they were caught (a test, the auditor, manual review), and what was changed by hand.
- Do the tests have real assertions against the reference numbers?
- Does the architecture use model strengths, such as subagents, long context or spec-driven work, in the way the winners did?
- Are the claims verifiable? Superficial claims are vague ("built with Claude"), with no corrections and one big commit.

**Astana Hub:** no rubric was found. The official pages are astanahub.com and decentrathon.ai, so check those for each event. The sources list Astana Hub Battle, Decentrathon 4.0 and HackAlem AI, none of which had criteria. The HackAlem result dated 2026-09-23 is unverified.

Sources:
- [Opus 4.7 winners (EdTech Innovation Hub)](https://www.edtechinnovationhub.com/news/a-doctor-a-carpenter-and-a-teacher-win-anthropics-global-opus-47-hackathon)
- [Claude Code hackathon winners write-up](https://kaels-lab.pages.dev/ai/claude-code-hackathon-winners/)
- [Hackathon rules copy (unverified)](https://huggingface.co/datasets/introvoyz041/postvisit/blob/main/data/docs/hackathon-rules.md)
- [Anthropic hackathon news (NewsBytes)](https://www.newsbytesapp.com/news/science/anthropics-1st-global-hackathon-draws-13000-applicants/tldr)
- [Astana Hub Battle (Astana Times)](https://astanatimes.com/?p=107151)
- [Decentrathon 4.0 (Astana Hub)](https://astanahub.com/en/article/decentrathon-4-0-krupneishii-oflain-khakaton-kazakhstana-okhvatit-20-gorodov)
- [Digital Bridge 2025 (Astana Hub)](https://astanahub.com/en/article/digital-bridge-2025-kto-stanet-luchshim-v-ii-startapakh-i-tsifrovykh-resheniiakh)
- [Devpost submission tips (DEV)](https://dev.to/jacklynbiggin/how-to-make-your-devpost-submissions-not-suck-37i0)
- [Hackathon tips (DEV)](https://dev.to/ajeetraina/top-5-tips-to-win-the-futurestack-genai-hackathon-2025)
- [Hackathon tips (HackerEarth)](https://www.hackerearth.com/blog/10-tips-win-hackathon)
- [Devfolio judging guide](https://guide.devfolio.co/docs/guide/participating-in-hackathons/judging-1)
