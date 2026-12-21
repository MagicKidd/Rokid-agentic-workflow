# 14-Image Illustration Prompt Kit (`biz-ops-review`)

> When **building from scratch or redesigning** a release page for **your own product**, never fake business scenes with crude SVG/CSS blocks, and never ship the benchmark's fictional demo illustrations. The 14-image list below is the **full top-spec setup** for replicating the benchmark 1:1; lighter single-page briefs can trim down to only the sections you need. Replace the `[...]` placeholders with your own product details, optionally attach the bundled standalone style reference images below, and run with any mainstream image generator.

## Bundled Standalone Style References (`../assets/style-refs/`)

So AI agents and image tools never have to parse giant base64 strings inside the 1.4 MB benchmark HTML, 4 lightweight style samples are extracted and ready to read or pass as style references for **both new pages and redesigns** (style/composition anchor only—do not ship these fictional demo scenes as your own product visuals):

| Matching Template | Reference Image | Purpose |
|---|---|---|
| Template 1: Hand-Drawn Business Scene | [scene-before-after.jpg](../assets/style-refs/scene-before-after.jpg) | Anchors 16:9 warm off-white `#FBF8F1`, bold black ink + `#6BFF4F` accent, and split before/after framing |
| Template 2: Hand-Drawn Flowchart | [flowchart-steps.jpg](../assets/style-refs/flowchart-steps.jpg) | Anchors 16:9 warm off-white rounded step panels, arrows, and clean short headline style |
| Template 3: Hero Mascot Portrait | [hero-mascot.jpg](../assets/style-refs/hero-mascot.jpg) | Anchors 1:1 deep navy `#151827`, soft lime rim glow, and casual 3D chibi look |
| Template 4: 4-Pose Floating Mascot | [companion-pose-hello.webp](../assets/style-refs/companion-pose-hello.webp) | Anchors transparent full-body proportions and cutout cleanliness |

For overall page layout and dark-canvas visual rhythm, inspect the 4-panel collage [preview-showcase.jpg](../assets/preview-showcase.jpg).

## Fallback When No Image-Generation Tool Is Available

Many local coding clients (such as default Claude Code or Codex setups) do not bundle an image generator. **Never fail with a "missing reference image / cannot generate images" error**:

1. **Deliver the full interactive draft first**: Build the complete HTML page with real copy, dark lime-accent visual craft, before/after toggles, frosted modals, `?` tooltips, and the `localStorage` checklist all working cleanly.
2. **Use clean aspect-locked Pending Illustration Placeholder Cards**: Keep exact 16:9 (scenes/flowcharts) or 1:1 (Hero) ratios showing only the slot ID, a one-line scene description, and target dimensions—never fake art with crude SVG/CSS shapes, and never masquerade placeholders as finished artwork.
3. **Provide the ready-to-paste prompt list**: Fill in the templates below for the exact slots this page needs so the user can generate images in any tool and pass them back for one-step compression and base64 embedding.

---

## Full 14-Image Slot Map

| # | Section | Type | Aspect / Format | Purpose |
|---|---|---|---|---|
| 1 | Hero | Mascot hero portrait | 1:1, deep navy `#151827` | Sets tone; blends smoothly into dark hero via radial mask |
| 2 | Prerequisites | Hand-drawn scene #1 | 16:9, warm off-white `#FBF8F1` | Shows exact setup steps required for activation |
| 3 | Core Capability 1 | Hand-drawn flowchart #1 | 16:9, warm off-white `#FBF8F1` | 3-step visual explaining how mechanism creates outcome |
| 4 | Core Capability 1 | Hand-drawn scene #2 | 16:9, warm off-white `#FBF8F1` | Split before/after customer pitch contrast |
| 5 | Core Capability 2 | Hand-drawn flowchart #2 | 16:9, warm off-white `#FBF8F1` | Branching diagram of response rhythm & control |
| 6 | Core Capability 2 | Hand-drawn scene #3 | 16:9, warm off-white `#FBF8F1` | Proactive follow-up vs instant stop control |
| 7 | Holistic UX | Hand-drawn scene #4 | 16:9, warm off-white `#FBF8F1` | Visualizes "coherent · human · intent-aware" flow |
| 8 | Guardrails | Hand-drawn flowchart #3 | 16:9, warm off-white `#FBF8F1` | Three parallel safety/compliance shields |
| 9 | Guardrails | Hand-drawn scene #5 | 16:9, warm off-white `#FBF8F1` | Before/after guardrail protection contrast |
| 10 | Speed & Scale | Hand-drawn scene #6 | 16:9, warm off-white `#FBF8F1` | Peak-hour reuse showing "more users, smoother flow" |
| 11–14 | Floating dock | 4-pose mascot | Transparent WebP (~360px tall) | Swaps poses: `hello` / `point` / `think` / `cheer` |

---

## Template 1: Hand-Drawn Business Scene (6 slots)

> Style reference: [scene-before-after.jpg](../assets/style-refs/scene-before-after.jpg)

```text
Generate a crisp 16:9 editorial hand-drawn cartoon illustration on a clean warm off-white (#FBF8F1) paper background, using bold clean black ink outlines and minimal bright lime-green (#6BFF4F) accent fills (modern tech doodle style, spacious breathing room, crisp readable labels).
Scene: [Describe the concrete before/after or workflow moment in plain words, e.g., a split before/after panel where "Before" shows a stressed presenter carrying a giant stack of 30-page PDFs while a client yawns, and "After" shows a smiling presenter tapping one clean highlight card as the client gives a lime-green thumbs-up].
No cluttered backgrounds, no watermarks, no tiny unreadable text.
```

## Template 2: Hand-Drawn Mechanism Flowchart (3 slots)

> Style reference: [flowchart-steps.jpg](../assets/style-refs/flowchart-steps.jpg)

```text
Generate a crisp 16:9 editorial hand-drawn cartoon flowchart on a clean warm off-white (#FBF8F1) paper background, using bold clean black ink outlines and minimal bright lime-green (#6BFF4F) accent fills (modern tech doodle style, spacious, crisp readable labels).
Top title: "[Short plain-language heading, 4-8 words]".
Layout: [Describe 3 horizontal rounded panels connected by arrows or 1-to-3 branching pills, with short 3-6 word labels on each node].
No clutter, no watermarks.
```

## Template 3: Hero Mascot Portrait (1 slot)

> Style reference: [hero-mascot.jpg](../assets/style-refs/hero-mascot.jpg)

```text
Generate a clean 1:1 upper-body 3D chibi-style studio portrait of a cheerful brand guide mascot: [Define your brand character's hair, casual hoodie/jacket outfit (no stiff suit), and a minimalist glowing prop representing your product].
Isolated against a smooth deep dark navy background (#151827) with a subtle soft lime-green (#6BFF4F) rim glow behind the character. Clean minimalist keynote aesthetic, no text, no watermark.
```

## Template 4: 4-Pose Floating Companion Mascot (`hello` / `point` / `think` / `cheer`)

> Style reference: [companion-pose-hello.webp](../assets/style-refs/companion-pose-hello.webp)

Keep the character description identical across all four generations so the face and outfit stay consistent, changing only the pose line:

- **Fixed base**: `Full-body 3D chibi-style cheerful mascot character ([exact same hair, face, and casual outfit as Hero, accented with #6BFF4F]). Centered full body, crisp silhouette, isolated on a completely flat pure solid white (#FFFFFF) background with ZERO floor shadow so it can be cleanly cut out as a transparent sticker.`
- **Pose 1 (`hello`)**: `Pose: waving cheerfully with one hand, warm welcoming smile.`
- **Pose 2 (`point`)**: `Pose: pointing enthusiastically upward/sideways with index finger to highlight a key rule, confident smile.`
- **Pose 3 (`think`)**: `Pose: slight head tilt, one finger resting thoughtfully on chin, curious friendly smile, tiny glowing lime-green lightbulb icon nearby.`
- **Pose 4 (`cheer`)**: `Pose: cheering happily with both arms raised up in celebration, joyful laughing expression, tiny lime-green star sparkles nearby.`

---

## Compression & Single-File Embedding Tips

1. **Editorial scenes & flowcharts**: Resize to `1200–1280px` wide, JPEG `quality=82–85` (~60–110 KB each).
2. **4-pose transparent mascot**: Flood-fill background removal from pure white outer borders (preserving white clothing), resize to `320–360px` tall, save as transparent WebP (~15–25 KB each).
3. **Inline bundle**: Embed all images as base64 data URIs inside a single offline HTML file (~1.0–1.5 MB total for all 14 images) so it opens instantaneously anywhere with zero broken images.
