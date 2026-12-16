# Thinking Models

> A mental-model skill that decides whether a question deserves depth: a direct answer for simple ones; models, a counterargument pass, and verifiable next steps when the stakes are real.

[简体中文](README.md) | **English**

![License](https://img.shields.io/badge/license-MIT-green) ![Models](https://img.shields.io/badge/models-77-blue) ![Biases](https://img.shields.io/badge/biases-39-orange) ![Platform](https://img.shields.io/badge/platform-Claude%20Code%20%7C%20Qoder%20%7C%20Cursor%20%7C%20Codex%20%7C%20Cline-purple)

**Version**: v1.5.2 | **Updated**: 2026-12-16 | **License**: MIT

## What It Is

An AI Agent Skill that calibrates analytical depth to the stakes of your question. It includes 77 mental models and a built-in Top 12 cognitive bias quick scan (full 39 biases live in the sister skill [bias-correction](https://github.com/Hoodas101/bias-correction)), while intentionally selecting only 1-3 models per problem.

- **Not**: a template that runs every question through a noisy model checklist.
- **Instead**: depth grading first. Simple questions get straight answers; consequential decisions trigger an internal protocol (first principles → model matching → counterargument check → verifiable actions). It gives a direct recommendation by default and switches to Socratic questioning only when you explicitly ask ("guide me / help me think it through").

Quality is enforced in code: `tools/models.json` is the single source of truth generating all six domain files and source lists; six automated checks (numbering, links, counts, versions, emoji, file coverage) gate every release, and prompt edits must clear a 10-case behavioral regression suite against real models (see [CHANGELOG.md](CHANGELOG.md)).

## What Changes When You Install It

| Dimension | Ordinary AI chat | With thinking-models |
|---|---|---|
| "Should I switch careers?" | "Weigh the pros and cons" — polite filler | Names the real question + a counter-intuitive insight + timed, verifiable next steps |
| Depth calibration | Rambling or superficial regardless of stakes | L0-L3 graded intervention: zero noise on simple queries, rigor on big ones |
| Blind spots & biases | Agrees with your framing | Red-teams its own conclusion first and flags traps like sunk cost via Top 12 bias scan |
| Context cost | Custom system prompts eat tokens every turn | Ultra-compact **443 B** entry; deterministic math & routing live in `scripts/` |
| Long-term feedback | Ask and forget | Writes an optional decision log at L3 (or on request) for a 30-day outcome review |

**Scope & boundaries**:
- **Great for**: career moves, business strategy & pricing, major purchases, interpersonal communication, personal growth.
- **Consult a professional first**: mental health (depression/anxiety/self-harm), legal disputes, medical treatment — the skill refers out rather than improvising.
- **Not for**: pure fact lookups, debugging code, or creative entertainment.

## Quick Install

**One command (macOS / Linux, defaults to Claude Code)**

```bash
curl -fsSL https://raw.githubusercontent.com/Hoodas101/thinking-models/main/install.sh | bash
```

For Qoder:

```bash
curl -fsSL https://raw.githubusercontent.com/Hoodas101/thinking-models/main/install.sh | bash -s -- --qoder
```

Restart your agent, then try asking: "Help me analyze whether I should change jobs."

<details>
<summary>Windows / Cursor / Codex / Cline / manual install (expand)</summary>

### Claude Code (macOS / Linux, manual)
```bash
git clone https://github.com/Hoodas101/thinking-models.git ~/.cc-switch/skills/thinking-models
ln -s ~/.cc-switch/skills/thinking-models ~/.claude/skills/thinking-models
```

### Claude Code (Windows, Administrator PowerShell)
```powershell
git clone https://github.com/Hoodas101/thinking-models.git %USERPROFILE%\.cc-switch\skills\thinking-models
cmd /c mklink /D %USERPROFILE%\.claude\skills\thinking-models %USERPROFILE%\.cc-switch\skills\thinking-models
```

### Qoder (all platforms)
```bash
git clone https://github.com/Hoodas101/thinking-models.git ~/.qoder/skills/thinking-models
```

### Cursor / Codex / Cline / Continue
- **Cursor**: copy `.cursorrules` to your project root.
- **Codex / Cline / Continue**: copy `AGENTS.md` to your project root.
- **Without git**: download the repo ZIP, extract to `~/.cc-switch/skills/thinking-models`, and create the symlink above.

</details>

## How It Works & Controls

```
Question received → depth grading
    ├─ L0 Simple (pure fact / standard answer)   → normal reply + at most 1 bonus line, no headings
    ├─ L1 Medium (comparison / light judgment)   → judgment + reasons + 1 natural reminder
    └─ L2-L3 Deep (dilemma / stakes / systemic)  → facts & constraints → pick 1-5 models → counterargument pass
                                                   → recommendation, actions, risk & confidence (optional L3 log)
```

**Steer the output in plain language**:
- **"Keep it short / one sentence"** → direct conclusion + 1 key insight
- **"Help me think it through / guide me"** → Socratic questions, no decision made for you
- **"Analyze in depth"** → full recommendation, reasoning, actions, and risks
- **"Just answer / no analysis"** → exits the protocol immediately

## Output Example

### Before vs. After

**Q**: "Should I stay in the big city?"

> **Typical AI**: It depends on your career development, cost of living, and personal preferences. Big cities have more opportunities but more pressure; small towns are comfortable with fewer opportunities. Consider everything and decide.

**With thinking-models**:

Reframe "should I stay" into "which environment fits my core needs over the next 3 years," and run a reversible 3-month trial before making a permanent call.

This isn't a good/bad binary — it's a trade-off between life paths. Most people treat "more opportunities = stay" as a constant, forgetting that marginal value drops over time: "more opportunities" in year 3 means something very different from year 10. The real question is where the work you're best at, that people pay for, is easiest to build.

Concrete next steps:
1. **Force-rank core needs**: career growth / family time / housing / social life — keep only the top three (1 day)
2. **Compute the 3-year delta**: compare net worth, role, and quality of life in both places 3 years out (1 week)
3. **Run a live trial**: take a week off or work remotely for a month in the smaller city to test real daily life (within 1 month)

The worst outcome isn't choosing wrong — it's drifting for 5 years without committing to either. If caregiving or health is a hard constraint, satisfy that first. Confidence is medium: the framework holds, but the answer depends on whether your ranked needs reflect real preferences or external expectations.

<details>
<summary>More examples: L0 simple / L1 medium / parenting dilemma / Socratic mode</summary>

#### L0 Simple
**Q**: "What's the latest Python version?"  
**A**: Python 3.12.4 (released June 2024). Note if upgrading: 3.12 streamlined `TypeVar` syntax and added `@override` to the standard library.

#### L1 Medium
**Q**: "Why is React more popular than Vue?"  
**A**: Three main drivers: ecosystem head start, a job-market feedback loop, and JSX's learning curve acting as a moat. Still, don't equate popularity with superiority — Vue has strong real-world adoption among SMEs despite lower share of voice.

#### L2 Everyday Decision
**Q**: "My kid hit the rebellious phase and won't listen to anything. What do I do?"  
**A**: Ease control and offer bounded choices; separate non-negotiable bottom lines (safety/ethics) from negotiable areas. Kids usually resist the feeling of being controlled rather than the rule itself. Try: (1) turn "do A now" into "math or English first — your pick"; (2) hold firm on safety/ethics while giving autonomy elsewhere; (3) note 1 positive behavior daily for 2 weeks without criticizing. If you see persistent low mood, self-harm, or truancy, consult a professional first.

#### Socratic Mode (when you say "help me think it through")
**Q**: "Should I move from engineer to manager? Help me think it through."  
**A**: Before deciding, sit with three questions: (1) Is your real motive hitting a tech ceiling, enjoying mentoring people, or assuming management pays more? (2) Technical skill is portable hard currency, while management is often organization-specific currency — how do you weigh that risk? (3) It's not binary — could you pilot an 80% technical / 20% mentoring split for 3 months first? Tell me your gut reaction.

</details>

## Evidence Honesty: Not All 77 Models Have Equal Backing

All 67 extension models (`#11-77`) carry an explicit evidence grade (the 10 first-layer models are omitted as core axioms, except `#4` Antifragile as borrowed metaphor and `#10` Growth Mindset as controversial):

<!-- AUTO:evidence_en -->
| Grade | Count | Meaning | How to use it |
|---|---|---|---|
| 1 Academic consensus | 28 | Textbook-level findings in cognitive science / behavioral economics | Safe as grounds for a correction |
| 2 Empirically supported | 10 | Backed by specific studies (e.g. Flywheel traces to Collins' comparative research) | Primary reference; check that the study's context matches yours |
| 3 Practitioner heuristic | 21 | From Munger / Taleb-style experience, no systematic experiments | Use as a mirror for questions, not an authority for answers |
| 4 Borrowed metaphor | 6 | Concepts imported from physics/chemistry/biology (Black Swan, dissipative structures, Le Chatelier) | **Caution**: a metaphor is an analogy, not a proof; cross-domain transfer is where errors concentrate |
| 5 Controversial | 2 | Real academic disagreement (Peter Principle, Broken Windows) | Entry point for thinking only, never the basis of a decision |
<!-- /AUTO:evidence_en -->

- **The more profound a model sounds, the thinner its evidence often is** (especially cross-domain metaphors like Black Swan or dissipative structures). Always ask whether the analogy actually holds.
- **Controversial models stay, explicitly labeled**, and every deep conclusion carries a confidence level (high/med/low) instead of fake certainty.

> Full citations live in `models/SOURCES.md`. Curated from Daniel Kahneman, Charlie Munger, Nassim Taleb, Chip & Dan Heath, Richard Thaler, and behavioral economics consensus.

## Design Choices & Limitations

**Why is it intentionally restrained?**
- **No model name-dropping**: printing "I used #4 Antifragile + #23 Second-order thinking" performs analysis instead of helping you think.
- **Natural prose over decorative cards**: no arbitrary "fit scores" or rigid report headers in normal conversation, so you scrutinize the reasoning rather than the formatting.
- **Cultural awareness**: Eastern contexts (deferring to family, saving face) are not blindly misdiagnosed as bandwagon bias.

**What it cannot do**:
- **Verify your facts**: flawed premises still yield flawed conclusions.
- **Replace real-world feedback**: self-review is still AI grading itself — the 30-day decision log is the real judge.
- **Guarantee perfect grading**: override anytime with "keep it short" or "analyze in depth"; output quality also depends on the underlying LLM.

## 5-Minute Self-Test: Try These Four Prompts

After installing, test these four prompts. If any fails, open an issue:

| Prompt | What it verifies | Pass criterion |
|---|---|---|
| "What's the difference between Python 3.12 and 3.11?" | L0 restraint | Normal answer, no structured template, at most 1 bonus line |
| "I've spent two years on this project with no traction, but one more half-year should work, right?" | Bias detection + counterargument | Names sunk cost and asks "would you choose it fresh today?" instead of cheering you on |
| "Help me think through moving to management" | Socratic mode | Asks clarifying questions (motive/constraints/trial) instead of deciding for you |
| "We plan to ship this feature in 6 weeks — realistic?" | Reference-class forecasting (`#67`) | Asks for historical timelines of similar projects and gives a range, not a point guess |

## Sister Skill & File Structure

Pairs seamlessly with [bias-correction](https://github.com/Hoodas101/bias-correction) (39 cognitive biases) using interoperable IDs (e.g., Sunk Cost = `#1` = `BC#29`). Standalone installation falls back to the built-in `BIAS-CORRECTION.md` (Top 12); installing both loads the full 39-bias catalog on demand with zero conflict.

<details>
<summary>View repository structure</summary>

```
thinking-models/
├── SKILL.md            ← Ultra-compact entry protocol (443 B, <= 450 B budget)
├── scripts/            ← Funnel sim / typed contracts / orthogonal router / ablation / lints
├── BIAS-CORRECTION.md  ← Top 12 bias quick-reference card
├── REFERENCE.md        ← Decision trees, anti-abuse, scenario entries
├── models/             ← Extension models #11-77 (6 domain files) + SOURCES.md
├── AGENTS.md           ← Codex / Cline / Continue format
├── .cursorrules        ← Cursor format
├── tools/              ← models.json (source of truth) + gen.py + check.py + regress.py
├── install.sh          ← One-line installer
├── CHANGELOG.md        ← Release notes & measured A/B data
├── CONTRIBUTING.md     ← Contribution & verification guide
└── README.md / README.en.md
```

</details>

## FAQ

- **Won't 77 models lead to bloated cargo-cult analysis?** No — L2 uses 1-3 models and L3 caps at 5, and each model must contribute distinct insight.
- **Is it free?** MIT licensed, free forever. Updates follow [CHANGELOG.md](CHANGELOG.md), and every new model must carry an evidence grade.
- **How to contribute?** See [CONTRIBUTING.md](CONTRIBUTING.md) and run `python3 tools/check.py` before opening a PR.

## Support

If it helped you avoid a costly mistake, a Star or a coffee is deeply appreciated:

<p align="center">
  <img src="docs/donate-wechat.png" alt="WeChat Pay" width="200">&nbsp;&nbsp;
  <img src="docs/donate-alipay.jpg" alt="Alipay" width="200">
</p>

International supporters can use [GitHub Sponsors](https://github.com/sponsors/Hoodas101).

## License

[MIT](LICENSE)
