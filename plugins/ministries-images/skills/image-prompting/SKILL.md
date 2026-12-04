---
name: image-prompting
description: Visual design, prompting, and brand-asset guide for JLJM admin MCP image tools (generate-image and edit-image on OpenAI GPT Image 2.6). Use when creating, editing, retouching, translating, or combining ministry images — YouTube sermon thumbnails (설교 썸네일), 1:1 KakaoTalk/Instagram event posters (행사 포스터, 9:9 정사각형), 2:1 form cover banners (신청서 커버 배너), transparent logos (투명 로고), Bible verse cards (말씀 카드), slides, diagrams, or speaker portrait edits.
---

# Image Prompting for JLJM Admin MCP

Describe the finished visual, not the process: subject, composition, palette, lighting, exact quoted text, and what must remain unchanged. For edits, change one element per turn and inspect every result before the next call.

## 1. Tools & GPT Image 2.6 Parameters

Both tools live on the JLJM admin MCP (`mcp.justlikejesus.life`) and run OpenAI **GPT Image 2.6** (`gpt-image-2.6-sunburst` default, `gpt-image-2.6-flare` fast variant).

| Tool | Use for | Key inputs |
| --- | --- | --- |
| `generate-image` | New image from text only | `prompt`, `n` (1–4) |
| `edit-image` | Edit, composite, restyle, or place logos/portraits | `prompt`, `imageUrls` (1–16 public URLs, numbered image 1, image 2, …) |

Shared parameters: `model`, `size`, `quality`, `complexity`, `background`, `outputFormat`, `outputCompression`.

- Every output is stored permanently on R2 and returned as a public `url`. **To iterate, pass that `url` back into `edit-image`** — never regenerate from scratch to fix a small detail.
- When a full-res PNG exceeds the inline response budget, the server returns a compressed inline preview (`inlinePreview: true`) while preserving the full-resolution file at `url` so you can still inspect typography and layout.
- Runtime ceiling is ~5 minutes: **never combine `quality: "max"` with 4K (`3840x2160`)**.

| Parameter | Recommended setting | When to adjust |
| --- | --- | --- |
| `model` | `gpt-image-2.6-sunburst` (MCP default) | Use `gpt-image-2.6-flare` for quick draft composition checks; switch to `sunburst` for faces, Hangul text, multi-image composites, and finals |
| `quality` | `high` for Hangul, thumbnails, posters, banners; `low`/`medium` for drafts | Use `xhigh` or `max` (MCP default) only when `high` drops fine fidelity — never with 4K |
| `complexity` | `high` (MCP default) for dense text or complex layouts | Use `low` for small localized single-element edits to save latency |
| `size` | Explicit platform `WIDTHxHEIGHT` (table below) | Use `"auto"` only on `edit-image` when keeping the input aspect ratio |
| `outputFormat` | `png` (default) | Photos for web → `jpeg` + `outputCompression` 80–90; transparency → `png`/`webp` + `background: "transparent"` |

Custom `size` rules: each edge must be a multiple of 16 and `<= 3840`, aspect ratio `<= 3:1`, total pixels `655,360–8,294,400`. **`1920x1080` is rejected (`1080` is not divisible by 16).**

| Platform / Deliverable | Recommended `size` |
| --- | --- |
| YouTube 16:9 sermon / course thumbnail | `1280x720` (standard) · `2560x1440` (hi-res master) |
| 1:1 ("9:9") KakaoTalk / Instagram square poster | `1024x1024` (standard) · `2048x2048` (hi-res share/print) |
| 4:5-ish portrait poster / Instagram feed | `1024x1536` |
| 2:1 online registration form cover (`theme.coverImageUrl`) | `1536x768` · `2048x1024` |
| 16:9 slide / wide banner | `1536x864` · `2048x1152` |
| Transparent logo / speaker name mark / cutout | `1024x1024` or `1536x768`, `background: "transparent"`, `png` |

## 2. Input Assets & Upload Routing

Never describe the JLJ logo or a real person from memory. Follow this exact lookup order before calling `edit-image`:

1. **Brand asset registry first**: For any ministry logo ("우리 로고", "선교회 로고") or recurring speaker ("목사님 사진", "대표님 프로필"), call `manage-brand-assets({ action: "list" })` (filter by `category: "logo"` or `"portrait"`, or `search`). Fall back to the seeded R2 URLs in [references/jlj-thumbnails.md](references/jlj-thumbnails.md) only if the registry returns no match.
2. **User-attached files (zero-widget path first)**: When the user attached images in chat and `/mnt/user-data/uploads/` (or local disk) is accessible via shell:
   - Check the file on disk (downscale with Pillow if `> 8 MB` or wider than `2048 px`; rename Korean filenames to ASCII before tool uploads if needed).
   - Call `create-upload-url({ mimeType })` once per image.
   - Silently run the returned `curl` command with `<LOCAL_FILE>` replaced by the file path (do not show the presigned `uploadUrl` or `curl` command to the user).
   - Pass the returned `publicUrl` into `edit-image`.
3. **Automatic fallback**: If shell access is unavailable, the file is not on disk, `curl` fails with HTTP 403/proxy/TLS/DNS egress errors, or the user has not attached files yet, immediately call `upload-image` (multi-file supported; shows widget + 15-minute signed Korean web link), then call `check-uploaded-files({ sessionId })` once the user says they finished uploading.
4. **Save new recurring assets**: After a new recurring speaker portrait or logo is uploaded, offer to save it via `manage-brand-assets({ action: "save", key, name, category, url, description, tags })` so future chats need zero uploads.

## 3. Workflow

```
- [ ] 1. Confirm deliverable: purpose, platform size, exact verbatim copy (Korean/English), required assets
- [ ] 2. Resolve inputs: manage-brand-assets(list) first; upload attachments via create-upload-url + curl (fallback: upload-image)
- [ ] 3. Select model / quality / complexity / size / format (GPT Image 2.6)
- [ ] 4. Draft structured prompt (generation or numbered-role edit); if user asked for prompt only, stop here
- [ ] 5. Inspect result against verification checklist; fix one issue per follow-up edit (max 2 text-fix edits → Pillow fallback)
```

## 4. Prompt Structure

### Generation (`generate-image`)

```text
Deliverable: [asset type + platform, e.g., 1:1 KakaoTalk square event poster]
Scene / composition: [layout, focal point, reserved clean text zone, framing]
Subject & details: [medium ("photorealistic photograph" or "flat editorial design"), palette, lighting, materials]
Text (EXACT, verbatim): "..." — placement, typography, appears once. No other text.
Constraints: original artwork, no watermarks, no extra logos, no extra text
```

### Edit / Composite (`edit-image`)

```text
[Inputs]: Image 1 = [role]; Image 2 = [role + placement]
[Change]: Change only [one concrete change]
[Keep]: Preserve everything else — exact face, real age, skin texture, glasses, hair, expression, pose, layout, text, logo, lighting
```

- **Numbered roles are mandatory** with 2+ `imageUrls`.
- **Restate critical constraints** on every follow-up edit turn so faces, logos, and text do not drift.

## 5. Non-Negotiable House Guardrails

- **Series visual diversity**: Across episodes of the same sermon series (e.g., `축복의 원리 3-1편 → 3-2편`), **never reuse the exact same speaker outfit or background vibe/palette**. Rotate spiritual motif and background atmosphere while keeping the JLJ typography grid.
- **Anti-aging & identity lock**: Explicitly preserve the speaker's **real age**, facial structure, natural skin texture, hair, glasses, and expression. Never age up, rejuvenate, or plastic-smooth faces.
- **Korean typography**: Quote every Hangul string and explicit line break verbatim. Use `gpt-image-2.6-sunburst` with `quality: "high"` (or `"max"`). Keep title lines concise (2–3 lines, `<= 10` chars/line when practical). Never let the model translate, paraphrase, or recall Bible verses from memory.
- **Hybrid Pillow deterministic Korean text overlay (2-edit circuit breaker)**: If AI rendering still drifts Korean spelling, vertical centering, line spacing, or speaker-name alignment after **2 edit attempts**, stop looping on `edit-image`. Generate a **text-free** portrait + background + logo composite, render the Korean title and speaker name deterministically in Python Pillow (`textbbox()` vertical centering), and deliver/upload that PNG. See [references/brand-system.md](references/brand-system.md) for exact tokens and Pillow code.

## 6. Pre-Delivery Verification Checklist

Inspect the returned inline image (or preview) before reporting:

1. **Text**: Every quoted Hangul/English string, number, date, and verse reference is spelled accurately, appears exactly once, and sits inside safe margins.
2. **Identity & age**: Speaker's face, real age, glasses, hands, and body proportions match the supplied photo with no extra hands or heavy halo behind the head.
3. **Brand fidelity**: Official JLJ logo matches the supplied asset (never redrawn); lockups say `"Just Like Jesus Ministry"` or `"Just Like Jesus School"` (never `"JLJM"` / `"JLJM SCHOOL"`).
4. **Edit isolation**: Only the requested change occurred; transparent assets have true alpha, not a painted checkerboard.

Report the `url`, briefly confirm what you inspected, and proactively flag any discrepancy before the user notices.

## 7. Common Mistakes

| Mistake | Fix |
| --- | --- |
| Passing an invalid or outdated model name | Use only `gpt-image-2.6-sunburst` or `gpt-image-2.6-flare` |
| Asking the user to use `upload-image` when attachments are in `/mnt/user-data/uploads/` | Upload silently via `create-upload-url` + `curl` first; fall back to `upload-image` only if blocked |
| Skipping `manage-brand-assets({ action: "list" })` | Always check saved ministry logos/portraits first |
| Repeating `edit-image` 5+ times to fix Korean alignment | Trigger the Hybrid Pillow text-overlay fallback after 2 failed text edits |
| Reusing identical outfit/background across series episodes | Vary motif, palette, and outfit cues per episode |
| Passing `1920x1080` or combining `max` + `3840x2160` | Use `1280x720` / `2560x1440` and cap 4K at `high` |

## 8. References (One Level Deep)

- **JLJ sermon YouTube thumbnails & 8-speaker catalog**: Read [references/jlj-thumbnails.md](references/jlj-thumbnails.md) whenever designing or editing a sermon YouTube thumbnail or looking up speaker presets.
- **Prompt recipes by deliverable** (1:1 KakaoTalk posters, 2:1 form cover banners, transparent gold script logos, editorial course thumbnails, edits): Read [references/recipes.md](references/recipes.md) before writing prompts for non-thumbnail assets.
- **JLJM brand design system & Hybrid Pillow overlay**: Read [references/brand-system.md](references/brand-system.md) when matching official JLJM colors/fonts/lockups, avoiding AI slop, or rendering deterministic Korean text via Pillow.
