---
name: image-prompting
description: Prompting guide for the JLJM admin MCP image tools — generate-image and edit-image, backed by OpenAI GPT Image 2.5 (flare/sunburst). Covers model, quality, size and format choices, prompt recipes for generation and edits, exact Korean text rendering, the JLJ official logo and speaker portrait URLs, and the JLJ sermon YouTube thumbnail spec. Use whenever the user asks to create, generate, draw, design, edit, retouch, restyle, translate, or combine images — thumbnails, posters, Instagram/social cards, logos, banners, slides, diagrams, product cutouts — or asks which model/quality/size to use.
---

# Image prompting for the JLJM admin MCP

Describe the result, not the process: subject, composition, style, constraints. For edits, say what changes and list what must stay. Change one thing per turn and inspect every result before the next.

## The tools

Both live on the JLJM admin MCP connector (`mcp.justlikejesus.life`) and always use GPT Image 2.5.

| Tool | Use for | Inputs |
| --- | --- | --- |
| `generate-image` | new image from text | `prompt`, `n` 1–4 variations |
| `edit-image` | change / combine / restyle existing images | `prompt` + `imageUrls` (1–16 public URLs, referred to as image 1, image 2, …) |

Shared parameters: `model`, `size`, `quality`, `background`, `outputFormat`, `outputCompression`.

- Every result is stored permanently and returned as a public URL. **To iterate, pass that URL back into `edit-image`** — never retype a prompt from scratch to "fix" a detail.
- Inputs must be public `http(s)` URLs (results of these tools, R2 assets below, any public image). Images attached in chat cannot be forwarded; ask for a URL or generate a base first.
- On claude.ai the result renders inline; elsewhere open the URL. Look at it before reporting — the returned JSON includes model, size, quality and usage.
- Runtime: ~10–20 s (flare, low) to several minutes (sunburst, xhigh/max, 2K+). The server cuts requests at ~5 minutes: **never combine `max` quality with 4K sizes.**

## Workflow

```
- [ ] 1. Pin the deliverable: purpose, platform, aspect ratio, exact text (and its language), what must be preserved
- [ ] 2. Pick model / quality / size / format (table below)
- [ ] 3. Write the prompt with the recipe (generation or edit)
- [ ] 4. Call the tool; for edits list every input URL and assign each a role by number
- [ ] 5. Check the result (checklist below); fix one thing per follow-up edit using the returned URL
```

If the user only wants a prompt, write the prompt and stop — do not generate.

## Model, quality, size, format

| Decision | Default | Change when |
| --- | --- | --- |
| `model` | `gpt-image-2.5-flare` | faces/identity, exact or dense text, fine product detail, final print/hero assets → `gpt-image-2.5-sunburst` |
| `quality` | `low` for drafts and concept checks; `medium` for final social/web | small text, Hangul, diagrams, slides, thumbnails → `high`. `xhigh`/`max` only when `high` fails a requirement |
| `size` | match the platform (below) | never `auto` for a fixed-format deliverable |
| `outputFormat` | `png` | photos for web → `jpeg` + `outputCompression` 80–90; transparency → `png` (or `webp`) + `background: "transparent"` |

Custom `size` rules: each edge a multiple of 16 and ≤ 3840, aspect ≤ 3:1, 655,360–8,294,400 pixels. **1920x1080 is rejected (1080 ∤ 16).**

| Platform | `size` |
| --- | --- |
| YouTube thumbnail | `1280x720` (native) · `2560x1440` hi-res master |
| Instagram feed / poster | `1024x1536` (4:5-ish portrait) or `1024x1024` |
| Instagram story / reels cover | `1024x1536` → crop, or `1088x1920` |
| Slide / banner / wide | `1536x864` · `2048x1152` |
| Logo / icon / cutout | `1024x1024`, transparent PNG |

Start with flare + low to validate composition and text, then re-run the approved prompt at the final model/quality. Flare is often enough; keep sunburst for when its quality advantage is visible.

## Brand assets (global)

Public URLs on the MCP's R2 bucket. Pass them in `imageUrls` and name their role in the prompt. The same files sit in `assets/` under the same basenames (`logo.png`, `kim-minhan.png`, `yeo-sua.png`, `kwon-youngmi.jpg`) for visual comparison when the runtime can open files.

| Asset | URL | Role sentence to include |
| --- | --- | --- |
| Official JLJ logo | `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/logo.png` | `Image N: the supplied official JLJ logo; place this actual logo, preserving its shape, colors and internal text. Do not redraw it or add other brand text.` |
| 김민한 목사님 | `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/speakers/kim-minhan.png` | `Image N: supplied speaker photograph; preserve this exact person's facial features, hairstyle, glasses, clothing and pose. Do not invent a replacement person.` |
| 여수아 목사님 | `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/speakers/yeo-sua.png` | same as above |
| 권영미 대표 | `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/speakers/kwon-youngmi.jpg` | same as above |

Use the logo wherever JLJ branding belongs (thumbnails, posters, cards, slides, covers) — always as an input image via `edit-image`, never described from memory. Aliases: 김민한/김민한목사, 여수아/여수아목사, 권영미/권영미대표/Youngmi Kwon. The user's own wording of the name and title wins over the defaults. Unregistered people: ask for a photo URL; never guess identity from appearance.

## Generation prompt recipe

Write labeled sections; keep each concrete.

```
Deliverable: [what it is + where it will be used, e.g. Instagram portrait poster for a youth retreat]
Scene / composition: [layout, focal point, framing, aspect]
Subject & details: [materials, lighting, colors, medium; "photorealistic photograph" or "flat vector illustration" stated explicitly]
Text (exact, verbatim): "…" — position, typography, appears once. No other text.
Constraints: original artwork, no watermarks, no logos other than the supplied one, no extra text
```

- Put every required string in quotes and say it appears once; spell unusual names letter by letter. Ask for "no extra text", then verify.
- People: body framing ("waist-up", "full body, feet included"), gaze, hands interacting with a named object.
- Style words alone drift; name palette, light, texture, and camera framing instead.
- Diagrams/infographics/slides: list the labels and numbers verbatim in the prompt; ask for a white background, readable type, no decoration; use `high`.
- Logos/cutouts: "single centered subject, generous padding, clean alpha edges, fully transparent background, no backdrop, checkerboard or shadow" + `background: "transparent"` + png.

## Edit prompt recipe

```
[Change]: Change only X … (one change, described concretely)
[Keep]: Do not change anything else: face, identity, pose, expression, hairstyle, clothing, background, lighting, colors, layout, text, logo.
[Inputs]: Image 1 = …; Image 2 = … (role, and where each element goes)
```

- Numbered roles are mandatory when there are 2+ inputs (subject / style reference / background / clothing / logo).
- Identity edits: state what stays (facial features, skin tone, body shape, expression, proportions) and require matching light, shadows and color temperature so nothing looks pasted on.
- Style transfer: "Use the same style as image 1 and generate …" — describe the new subject separately.
- Translate in place: "Translate the text in the image to Korean. Do not change any other aspect of the image."
- Multi-turn: pass the previous output URL, request one change, restate the critical constraints each turn (they drift). If a region must be pixel-identical, composite it back from the original instead of prompting.
- `size: "auto"` follows the input; set an explicit size only to reframe.

## Korean text

- Quote the exact Hangul copy and its line breaks; ask for "bold, clean gothic (sans-serif) Hangul, no broken or misspelled characters". Use `quality: "high"` (Hangul at `low` is unreliable) and prefer sunburst when the text is the point.
- Keep it short: 2–3 lines for titles, ≤ 10 characters per line where possible. Long Korean sentences rarely render intact — put secondary text (dates, venues) in a smaller separate line and verify each.
- Never let the model translate or paraphrase; if the user gives English and Korean, quote both separately and say which goes where.
- Bible verses: quote the verse text and reference exactly as given; do not let the model recall it.

## Check the result before reporting

1. Text: every quoted string present, spelled right, once, legible at target size.
2. Identity/product: face, body, glasses, hands, label, geometry unchanged where required.
3. Only the requested change happened (edits).
4. Transparency: real alpha, not a painted checkerboard.
5. Layout matches the platform (nothing important in crop zones).

Report the URL, describe what you see, and flag mismatches before the user asks. Fix a mismatch with one narrow `edit-image` call on the returned URL.

## Common mistakes

| Mistake | Fix |
| --- | --- |
| Describing the logo or a person from memory | Pass the asset URL as an input and assign its role |
| "Make it better" / regenerating from scratch to fix a detail | `edit-image` on the returned URL with one concrete change |
| `size: "auto"` for a thumbnail or poster | Explicit platform size from the table |
| Hangul at `low` quality | `high`, sunburst if it still fails |
| `max` + 3840x2160 | Times out; `high` at 2560x1440 or `xhigh` at 2K |
| Text without quotes, or multiple copies requested implicitly | Quote it, "appears exactly once", "no other text" |
| Skipping the visual check | Always inspect; the model told the user it succeeded is not evidence |

## References (one level deep)

- **Use-case recipes** (posters, cards, logos, infographics, slides, comics, UI mockups, edits): [recipes.md](recipes.md)
- **JLJ sermon YouTube thumbnail spec** (Korean; layout, colors, name placement, speaker/logo procedure): [jlj-thumbnails.md](jlj-thumbnails.md)
- **OpenAI's official GPT Image 2.5 prompting guide** (full text, example prompts and settings): [openai-gpt-image-2.5-prompting-guide.md](openai-gpt-image-2.5-prompting-guide.md)
