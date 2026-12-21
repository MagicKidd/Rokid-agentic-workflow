# Release Page HTML Reference Standard (`biz-ops-review`)

> Distilled from multiple real-world iterations of product release pages, sales enablement pages, and external HTML showcases, paired with the visual overview [preview-showcase.jpg](../assets/preview-showcase.jpg), standalone style samples in `../assets/style-refs/`, and the self-contained offline benchmark [reference-benchmark.html](../assets/reference-benchmark.html) (zero external links, zero CDNs, all 14 images base64-embedded). Use this standard and the bundled visual references equally when **reviewing, redesigning, or creating new release pages from scratch**.

## 1. Audience & Tone
- Readers are sales, BD, marketing, operations, and external clients. Assume zero technical background and very short attention spans: design for **"understand in a 3-second mobile skim"**.
- Write conversationally with concrete stories, never abstract prose. Use cross-industry before/after examples grounded in real facts.
- **Highlight holistic experiential leaps**: Explicitly articulate improvements like "more coherent", "feels human", and "gets intent right away" that cannot be shown by a single UI button.

## 2. Content Red Lines
- **Zero tolerance for forbidden terms**: Any term banned by the brief (such as pricing, unit cost, cost savings, token counts, billing, or internal codenames) must grep to `0` before delivery. Speed, smoothness, and high-concurrency stability are fair game.
- **Strict release boundary**: Document only capabilities shipped in the current release; never sneak in unmerged branches, roadmap items, or internal experiments. Put full measurement methodology in a collapsible footer drawer.
- **Real measured numbers only**: State real sample sizes and outcomes clearly; pair key metrics (e.g., cache hit rate, P90 response time) with inline `?` plain-language tooltips.
- **Preserve real business causality in rules**: Explain input conditions, thresholds, and outcomes accurately instead of oversimplifying into catchy slogans that mislead frontline ops.

## 3. Prominent Prerequisites
- Whenever activation depends on multi-step setup (e.g., enabling a backend toggle + upgrading clients) or affects resource priority, give it a **dedicated screen near the top** spelling out every required step and the exact consequence of skipping one.
- Pair the bottom of the page with a **step-by-step operations setup guide** and a **5-minute pre-demo checklist** persisted via `localStorage` with a reset button.

## 4. Radical Subtraction
- Cut **65%–70%** of surface body copy compared to conventional product docs. **One screen = one point**; headlines stay short and scannable.
- Move deep details (industry cases, full transcripts, setup accordions, checklists, methodology) into tabs, modals, or drawers—never crowd the first screen.
- **No top navigation bar**: A single-page launch brief looks sharper and avoids mobile header overlap without a fake portal navbar.

## 5. Visual System (Anchored on `preview-showcase.jpg` & `reference-benchmark.html`)
- **Keynote minimalism**: Large display headings, generous negative space, clear section rhythm. Replace busy card stacks with **hairline grids** and restrained dark glass surfaces.
- **Verdant Glass palette**:
  - Deep navy-slate canvas (`#1B1E31` / `#151827`) + bright tech lime-green (`#6BFF4F` family);
  - Use lime-green **strictly as focal accent**, never as a full-screen flood;
  - Keep secondary text crisp and bright (60%–80% white luminance/opacity); **never pair dull yellow with saturated green**.
- **Typography & interactive affordances**:
  - Eyebrows use the same sans-serif family as headlines (17–20px) rather than jarring tiny neon monospace;
  - Modals use Apple-style frosted glass (`backdrop-filter: blur + saturate`, thin highlight border, large corner radius);
  - Make clickable triggers unmistakable: pill buttons with arrows, explicit expand/collapse state labels on drawers, native keyboard-focusable buttons for image zoom lightboxes, and inline `?` buttons for any potentially unfamiliar term.

## 6. Illustrations & Companion Mascot
- **Hand-drawn editorial cartoons & flowcharts**: Use consistent black-ink + lime-green-accent editorial illustrations matching the standalone samples [scene-before-after.jpg](../assets/style-refs/scene-before-after.jpg) and [flowchart-steps.jpg](../assets/style-refs/flowchart-steps.jpg) (generated via image tools using [illustration-prompt-kit.md](illustration-prompt-kit.md); **never fake complex scenes with crude SVG/CSS blocks**).
- **Graceful fallback when no image tool or custom art is available (never fail new-page creation)**:
  - If the environment has no image-generation tool or the user has not provided artwork yet, **do not abort with a missing-image error**, and do not paste the benchmark's fictional demo illustrations as final product art;
  - Deliver the complete interactive draft HTML with aspect-locked (16:9 / 1:1) **Pending Illustration Placeholder Cards** (slot ID + brief) alongside a ready-to-paste prompt list, and clearly mark the draft as pending custom illustrations before final external sharing.
- **Strict aspect ratio preservation**: Always render full illustrations uncropped (`width:100%; height:auto; object-fit:contain`).
- **Chibi companion mascot (optional for long pages)**:
  - Casual friendly outfit (no stiff suit), transparent cutout floating directly in the corner (no circular border frame; style samples: [hero-mascot.jpg](../assets/style-refs/hero-mascot.jpg) and [companion-pose-hello.webp](../assets/style-refs/companion-pose-hello.webp));
  - Comic speech bubble (solid white fill, thick dark border, hard offset shadow, pointer tail) with a one-click mute option;
  - Swaps across 4 poses (`hello` / `point` / `think` / `cheer`) on scroll sections, idle nudges, and `?` tooltip clicks.

## 7. Offline Packaging & Pre-Ship Checklist
- **Single-file offline HTML**: Zero CDN dependencies; inline all CSS, JS, and base64 images so the file opens cleanly straight out of chat apps.
- **Never touch production code repos** unless explicitly authorized.
- **Mandatory pre-ship checks**:
  1. Real browser check at desktop (`1440`) and mobile (`390`) with `0` horizontal overflow;
  2. `0` console/page errors, `0` external network requests, `0` 404s;
  3. Full-text grep confirming `0` forbidden terms.
- **Report verification boundaries honestly**: Separate desktop/mobile browser checks from untested real-device or in-app webview environments, and clearly list any pending illustration slots.
