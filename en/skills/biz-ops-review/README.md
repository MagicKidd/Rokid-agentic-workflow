# biz-ops-review · Business & Ops Launch Review & Release Page Builder Skill

A ready-to-use Agent Skill that turns your AI into an **impatient, zero-tech-background business & operations reviewer** who brutally audits product release pages, launch copy, HTML showcases, and rollout plans—and also lets you **build from scratch or redesign** single-file offline release pages using the bundled **standalone visual style references, 7-block design standard, 14-image prompt kit, and full-fidelity offline benchmark HTML**.

## Showcase Preview

![biz-ops-review benchmark showcase preview](assets/preview-showcase.jpg)

## One-Sentence Beginner Install & Use Prompt

> **Paste this directly into Claude Code, Codex, Cursor, or Antigravity:**
>
> `Please clone https://github.com/MagicKidd/Rokid-agentic-workflow and copy the entire en/skills/biz-ops-review folder (including references/, assets/style-refs/, assets/preview-showcase.jpg, and assets/reference-benchmark.html) into my local AI skills directory (~/.claude/skills/biz-ops-review for Claude Code or ~/.codex/skills/biz-ops-review for Codex), verify all files are present, and confirm it is ready so whenever I ask for a "business review" or to "build/redesign a release page with biz-ops-review", you apply it directly.`

## Contents

```text
biz-ops-review/
├── SKILL.md                                     # Dual-mode (Review + Build/Redesign) rules, 5 gates & no-image fallback
├── agents/
│   └── openai.yaml                              # Codex / Agent Skills display metadata
├── references/
│   ├── release-page-standard.md                 # 7-block release page design standard
│   └── illustration-prompt-kit.md               # 14-image prompt templates + fallback when no image tool is installed
├── assets/
│   ├── preview-showcase.jpg                     # 4-panel visual overview screenshot (visual anchor)
│   ├── style-refs/                              # 4 standalone lightweight style references (direct AI / image-gen input)
│   │   ├── scene-before-after.jpg               # Hand-drawn business scene sample (16:9)
│   │   ├── flowchart-steps.jpg                  # Hand-drawn flowchart sample (16:9)
│   │   ├── hero-mascot.jpg                      # Hero mascot portrait sample (1:1)
│   │   └── companion-pose-hello.webp            # Transparent floating mascot sample
│   └── reference-benchmark.html                 # Full-fidelity single-file offline benchmark HTML (9 sections, 8 modals, 14 base64 images)
└── README.md                                    # Quick installation & usage guide
```

## Quick Install

Copy the **entire `biz-ops-review` folder** (not just `SKILL.md`) into your AI client's skills directory:

- **Claude Code**: `~/.claude/skills/biz-ops-review` (or project-level `.claude/skills/biz-ops-review`)
- **Codex**: `~/.codex/skills/biz-ops-review`
- **Antigravity / Cursor / other Agent Skills clients**: your global or project `skills/biz-ops-review` directory

## Usage Examples

- **Mode A | Review / critique (read-only)**:
  - `Use /biz-ops-review to audit this release page: path/to/release.html` (Claude Code)
  - `Use $biz-ops-review to review this launch pitch from a sales & ops angle; no pricing or unreleased features allowed` (Codex)
- **Mode B | Build from scratch / redesign to benchmark**:
  - `Using biz-ops-review's bundled style references, standard, and benchmark HTML, build a brand-new single-file offline launch page from this release note`
  - `Redesign this existing promo HTML to match the biz-ops-review benchmark`
  - > **Works even without an image-generation tool**: If your client cannot generate images directly, the skill will never fail—it delivers the complete interactive page with clean aspect-locked placeholder cards plus a ready-to-paste prompt list, and embeds your images into a single offline HTML file once you supply them.
