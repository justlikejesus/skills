# Prompt Recipes by Deliverable (GPT Image 2.6)

Starting points for JLJM ministry deliverables and general image edits using `generate-image` and `edit-image` on **GPT Image 2.6**. Replace bracketed sections and keep the constraint lines. Always check `manage-brand-assets({ action: "list" })` first before referencing logos or speaker portraits.

## Contents

- Ministry Deliverables:
  - 1:1 ("9:9") KakaoTalk / Instagram square event poster
  - 16:9 → 1:1 poster reformat (edit)
  - 2:1 online registration form cover banner (`theme.coverImageUrl`)
  - Transparent gold script speaker name logo
  - JLJM School / editorial course thumbnail (anti-AI-slop)
  - 4:5 portrait event poster
  - Bible verse card
- General Generation:
  - Photorealistic candid portrait scene
  - Infographic / teaching diagram
  - Transparent logo / emblem
  - Presentation slide with real numbers
- Common Edits:
  - Speaker portrait cleanup (remove crowd / background / subtitles)
  - Translate text in place
  - Identity-preserving outfit change (series variety)
  - Combine references / place logo
  - Transparent product or subject cutout
  - Multi-turn localized refinement

---

## Ministry Deliverables

### 1:1 ("9:9") KakaoTalk / Instagram square event poster

`model: "gpt-image-2.6-sunburst"`, `size: "1024x1024"` (draft/web) or `"2048x2048"` (hi-res), `quality: "high"`, `complexity: "high"`, `outputFormat: "png"`. Use `edit-image` with `[speaker photo(s), JLJ logo]` when including real people or logo.

```text
Deliverable: 1:1 square church event poster for KakaoTalk and Instagram feed.
Image 1: supplied official JLJ logo; place small and crisp in the top-left corner, preserving exact shape, colors and internal text.
Scene & aesthetic: refined dark warm-charcoal (#0A0A08) or warm editorial beige (#FDFAF6) backdrop depending on mood, subtle restrained atmospheric light, zero neon glow or AI sparkles.
Composition: clear top-to-bottom visual hierarchy inside a square frame with generous 6% outer margins so nothing clips in KakaoTalk preview crops.
Text (EXACT, verbatim, Korean, each appears once):
Eyebrow (small, warm gold #B8985A): "[시리즈/주최명 예: 져스트라이크지저스 선교회]"
Main title (largest, clean bold gothic Hangul, centered): "[행사 제목]"
Subtitle (warm muted gold #C9A24D): "[부제 또는 핵심 주제]"
Details block (clean readable bottom band, smaller sans-serif):
"일시: [날짜 및 시간]"
"장소: [장소명]"
"문의/신청: [안내 문구]"
No other text, no extra logos, no watermarks, no broken Hangul characters.
```

### 16:9 → 1:1 poster reformat (`edit-image`)

`imageUrls: [existing 16:9 poster URL]`, `model: "gpt-image-2.6-sunburst"`, `size: "1024x1024"` (or `"2048x2048"`), `quality: "high"`, `complexity: "high"`.

```text
[Inputs]: Image 1 = existing 16:9 ministry event poster.
[Change]: Recompose the exact layout of Image 1 cleanly into a balanced 1:1 square poster format, extending the background seamlessly at top and bottom and comfortably reflowing spacing while preserving every line of text, speaker face, and official logo.
[Keep]: Preserve all Korean/English text verbatim with zero typos, preserve speaker facial likeness and real age, preserve the official JLJ logo unchanged, preserve the color palette and restrained visual style. No extra text or watermarks.
```

### 2:1 online registration form cover banner (`theme.coverImageUrl`)

`model: "gpt-image-2.6-sunburst"`, `size: "1536x768"` or `"2048x1024"`, `quality: "high"`, `complexity: "high"`, `outputFormat: "png"`.

```text
Deliverable: 2:1 wide header cover banner for an online ministry registration form.
Scene: [e.g., clean editorial warm beige (#FDFAF6) texture with subtle national flag motif of Thailand/Philippines/Uganda woven tastefully on the right, OR dignified dark charcoal (#0A0A08) sanctuary light with subtle warm gold accents].
Composition: keep all critical text and emblems inside the central safe band (middle 70% width, middle 65% height) so desktop and mobile form headers never clip edges.
Text (EXACT, verbatim, appears once):
Title (clean bold sans-serif): "[예: 2027 우간다 단기선교 신청서 / 2027 Uganda Mission]"
Subtitle (smaller, warm gold #B8985A or dark taupe #6B5D4F): "[예: 2027년 1월 12일(화) – 17일(주일)]"
Constraints: flat editorial clarity, zero clutter, no extra text, no watermarks.
```

*(If placing the official JLJ logo, pass it via `edit-image` as `Image 1` and assign its corner position.)*

### Transparent gold script speaker name logo

`model: "gpt-image-2.6-sunburst"`, `size: "1536x768"` (or `"1024x1024"`), `quality: "high"`, `complexity: "high"`, `background: "transparent"`, `outputFormat: "png"`.

```text
Deliverable: standalone transparent-background gold typography name mark for overlay on dark event posters and promo videos.
Text (EXACT, verbatim, appears once):
Top line (small tracked uppercase sans-serif): "[예: PASTOR]"
Main line (refined thin italic calligraphic serif / elegant script — NOT thick bubbly brush or Dancing Script): "[예: Daniel Ayettey]"
Finish: understated brushed warm champagne gold (#C9A24D to #D8B66A) with clean legible strokes that read crisply over dark backgrounds.
Background: fully transparent alpha channel, generous padding on all sides, crisp edges, zero backdrop, zero checkerboard, zero drop shadow, zero sparkles or extra ornaments.
```

### JLJM School / editorial course thumbnail (anti-AI-slop)

`edit-image`, `imageUrls: [speaker portrait URL, JLJ logo URL]`, `model: "gpt-image-2.6-sunburst"`, `size: "1280x720"`, `quality: "high"`, `complexity: "high"`, `outputFormat: "png"`.

```text
Deliverable: 16:9 editorial online Bible school course thumbnail — monumental magazine typography, zero generic AI gradients or glowing icons.
Image 1: supplied instructor portrait; preserve exact facial likeness and real age, styled as a refined warm charcoal/duotone editorial portrait on the right ~38% of the frame.
Image 2: supplied official JLJ logo; place small and crisp in the top-left corner, unchanged.
Palette: warm editorial off-white (#FDFAF6) OR deep charcoal (#1A1510) flat matte surface, warm gold (#B8985A) thin hairline accent, zero glowing aura or floating SVG icons.
Text (EXACT, verbatim, each appears once):
Brand label next to logo (small tracked medium weight): "Just Like Jesus School"
Course title (left ~58%, large monumental editorial sans-serif, vertically centered): "[강의 제목]"
Instructor name below title (clean medium weight): "[강사명]"
Constraints: strictly "Just Like Jesus School" (never "JLJM SCHOOL"), flat editorial restraint, no gradients, no sparkles, no watermarks.
```

### 4:5 portrait event poster

`model: "gpt-image-2.6-sunburst"`, `size: "1024x1536"`, `quality: "high"`, `complexity: "high"`.

```text
Deliverable: vertical 4:5 church retreat / conference poster.
Scene: [photorealistic warm evening light over a calm lakeside or sanctuary, soft natural film grain, calm dark upper third reserved for title].
Text (EXACT, Korean, each appears once):
Title: "[행사 제목]" — largest, clean bold gothic Hangul, crisp white with subtle dark outline.
Subtitle: "[부제]" — below title, warm muted gold (#C9A24D).
Details (bottom band, smaller): "[날짜 · 장소]".
No other text, no watermarks, no extra logos.
```

*(Composite the JLJ logo in the same `edit-image` call or a clean follow-up `edit-image` with `imageUrls: [poster URL, logo URL]`.)*

### Bible verse card

`model: "gpt-image-2.6-sunburst"`, `size: "1024x1024"` (feed) or `"1024x1536"` (story), `quality: "high"`, `complexity: "high"`.

```text
Deliverable: calm editorial Scripture card for social media.
Scene: warm off-white fine paper surface (#FDFAF6), single thin warm gold (#B8985A) hairline rule, generous negative space; flat editorial design, no photography or glowing effects.
Text (EXACT, verbatim, appears once):
"[성경 구절 원문 그대로]"
Reference below, smaller: "[책명 장:절]"
Typography: refined serif or clean gothic in warm espresso ink (#1A1510), reference in dark taupe (#6B5D4F), centered with natural phrase line breaks.
No other text, no illustrations of people, no watermarks.
```

---

## General Generation

### Photorealistic candid portrait scene

`model: "gpt-image-2.6-sunburst"`, `size: "1024x1536"`, `quality: "medium"`, `complexity: "medium"`.

```text
Create a photorealistic candid photograph of [subject] [action] in [setting].
[Skin/fabric/material textures]. 35mm film aesthetic, medium close-up at eye level, 50mm lens, soft natural daylight, shallow depth of field, subtle film grain, true-to-life color balance.
Honest and unposed; real skin texture, natural materials. No glamorization, no plastic retouching.
```

### Infographic / teaching diagram

`model: "gpt-image-2.6-sunburst"`, `size: "1536x1024"` (landscape) or `"1024x1536"` (portrait), `quality: "high"`, `complexity: "high"`.

```text
Create a clean instructional diagram titled "[title]" for [audience].
Show the flow: [step 1] → [step 2] → [step 3] with clear arrows and verbatim labels: [exact labels].
Flat editorial vector aesthetic, warm off-white (#FDFAF6) or crisp white background, consistent minimal icons, readable typography, generous white space. No decorative clutter or tiny unreadable text.
```

### Transparent logo / emblem

`model: "gpt-image-2.6-sunburst"`, `size: "1024x1024"`, `quality: "high"`, `background: "transparent"`, `outputFormat: "png"`, `n: 2` or `4`.

```text
Create an original, timeless mark for "[name]", a [ministry/program description].
Flat vector geometry, strong silhouette, balanced negative space, readable at small icon and large banner sizes, minimal strokes, no gradients or 3D shadows.
Fully transparent alpha background, single centered mark with generous padding, crisp edges, no backdrop, no checkerboard, no watermark.
```

### Presentation slide with real numbers

`model: "gpt-image-2.6-sunburst"`, `size: "1536x864"`, `quality: "high"`, `complexity: "high"`.

```text
Create one 16:9 presentation slide titled "[title]".
Clean warm-white (#FDFAF6) or white canvas, crisp sans-serif typography, minimal editorial layout. Include:
- [chart or comparison visual] with exact verbatim data: [label: value, ...]
- Small source footnote: "[source]"
Clear data hierarchy, tabular numbers, generous padding. No clip art, stock photos, gradients, or drop-shadow clutter.
```

---

## Common Edits (`edit-image`)

Use `size: "auto"` unless reframing; `model: "gpt-image-2.6-sunburst"`; `quality: "high"` whenever text or faces are involved; `complexity: "low"` for simple local removals.

### Speaker portrait cleanup (remove crowd / background / subtitles)

`imageUrls: [raw photo URL]`, `quality: "high"`, `complexity: "medium"`.

```text
[Inputs]: Image 1 = candid stage/ministry photograph of the speaker.
[Change]: Cleanly remove [the background crowd / worship team / stage cables / lower-third subtitles] and replace the backdrop with a calm, softly blurred neutral dark sanctuary background suitable for ministry posters.
[Keep]: Strictly preserve the speaker's exact facial features, real age, skin texture, glasses, hair, expression, pose, clothing, and hands. Natural edge lighting; no heavy white cutout halo; no extra text or logos.
```

### Translate text in place

`imageUrls: [source image URL]`, `quality: "high"`, `complexity: "high"`.

```text
Translate all visible text in Image 1 to [Korean / English] using natural Christian ministry terminology.
Keep the exact layout, typography hierarchy, colors, imagery, logos, and proportions unchanged. Do not leave untranslated fragments.
```

### Identity-preserving outfit change (for series diversity)

`imageUrls: [speaker photo URL, optional garment reference URL]`, `quality: "high"`, `complexity: "high"`.

```text
[Inputs]: Image 1 = supplied speaker photograph; [Image 2 = target garment reference (optional)].
[Change]: Change ONLY the speaker's jacket/shirt to [describe clean tasteful outfit, e.g., a tailored deep navy blazer over a crisp charcoal crew-neck / or Image 2's clothing], fitted naturally to the existing posture with realistic fabric drape and matched studio lighting.
[Keep]: Do NOT alter the speaker's face, real age, skin tone, hair, glasses, expression, body proportions, pose, hands, or image sharpness. No added accessories, text, or watermarks.
```

### Combine references / place official logo

`imageUrls: [base artwork URL, JLJ logo URL]`, `quality: "high"`, `complexity: "low"`.

```text
[Inputs]: Image 1 = approved base artwork; Image 2 = official JLJ logo.
[Change]: Place Image 2 cleanly in the [top-left / bottom-right] corner at small subtle scale with clear padding, preserving its exact shape, colors, and internal text.
[Keep]: Do not alter any text, face, lighting, color, or composition in Image 1.
```

### Transparent subject cutout

`imageUrls: [source image URL]`, `background: "transparent"`, `outputFormat: "png"`, `quality: "high"`.

```text
Extract ONLY the [subject/product/person] from Image 1 onto a fully transparent alpha background. Crisp natural edges around hair and clothing, zero halos or fringing, zero backdrop, checkerboard, or cast shadow. Preserve exact likeness, geometry, and details without restyling.
```

### Multi-turn localized refinement

1. Pass `[previous output URL]` as `imageUrls` (plus original portrait/logo URLs if protecting identity or logo).
2. Request **one** concrete adjustment in `[Change]`.
3. Restate every critical `[Keep]` invariant (exact quoted text, face/age, logo).
4. If Korean typography or centering still drifts after 2 edit passes, stop iterating and switch to the Hybrid Pillow overlay workflow in `references/brand-system.md`.
