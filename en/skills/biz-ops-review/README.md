# biz-ops-review · Business & Ops Launch Review Skill

A ready-to-use Agent Skill that turns your AI into an **impatient, zero-tech-background business & operations reviewer** who brutally audits product release pages, launch copy, HTML showcases, and rollout plans—bundled with a complete **7-block release-page design standard, 14-image illustration prompt kit, and full-fidelity single-file offline benchmark HTML**.

## Showcase Preview

![biz-ops-review benchmark showcase preview](assets/preview-showcase.jpg)

## One-Sentence Beginner Install & Use Prompt

> **Paste this directly into Claude Code, Codex, Cursor, or Antigravity:**
>
> `Please clone https://github.com/MagicKidd/Rokid-agentic-workflow and install the en/skills/biz-ops-review folder into my local AI skills directory (~/.claude/skills/biz-ops-review for Claude Code or ~/.codex/skills/biz-ops-review for Codex), then confirm it is ready so whenever I say "run a business review" or "use biz-ops-review", you apply it directly.`

## Contents

```text
biz-ops-review/
├── SKILL.md                             # Reviewer persona, 5 review gates, output format & 3-round convergence
├── agents/
│   └── openai.yaml                      # Codex / Agent Skills display metadata
├── references/
│   ├── release-page-standard.md         # 7-block release page design standard
│   └── illustration-prompt-kit.md       # 14-image prompt templates for custom product visuals & 4-pose mascot
├── assets/
│   ├── reference-benchmark.html         # Full-fidelity single-file offline benchmark HTML (9 sections, 8 modals, 14 base64 images)
│   └── preview-showcase.jpg             # Showcase preview screenshot
└── README.md                            # Quick installation & usage guide
```

## Quick Install

Copy the `biz-ops-review` folder into your AI client's skills directory:

- **Claude Code**: `~/.claude/skills/biz-ops-review` (or project-level `.claude/skills/biz-ops-review`)
- **Codex**: `~/.codex/skills/biz-ops-review`
- **Antigravity / Cursor / other Agent Skills clients**: your global or project `skills/biz-ops-review` directory

## Usage Examples

- **Review / critique**:
  - `Use /biz-ops-review to audit this release page: path/to/release.html` (Claude Code)
  - `Use $biz-ops-review to review this launch pitch from a sales & ops angle; no pricing or unreleased features allowed` (Codex)
- **Build or redesign to benchmark**:
  - `Using biz-ops-review's standard and benchmark HTML, turn this release note into a single-file offline launch page`
