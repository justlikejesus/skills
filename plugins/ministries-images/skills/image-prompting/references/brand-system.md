# JLJM Brand Design System & Hybrid Pillow Text Overlay

Official visual identity tokens distilled from the JLJM Design System, anti-AI-slop guardrails for ministry and school graphics, and the deterministic Python Pillow text-compositing fallback when AI typography drifts.

## Contents

- Official Color Palette
- Typography & Button Tokens
- Brand Lockups & Naming Rules
- Anti-AI-Slop Checklist
- Filename & Upload Hygiene
- Hybrid Pillow Deterministic Korean Text Overlay

---

## Official Color Palette

Warm editorial restraint inspired by modern Christian editorial design — flat matte surfaces, warm neutrals, and disciplined brand accents.

| Token | Hex | Role |
| --- | --- | --- |
| Canvas Light | `#FDFAF6` | Primary warm off-white canvas (posters, verse cards, web banners, documents) |
| Surface Card | `#F5EFE6` | Secondary flat card/panel surface — **no gradients** |
| Warm Espresso Ink | `#1A1510` | Primary dark text on light surfaces; warm editorial dark backdrop |
| Near-Black Base | `#0A0A08` | Deep poster/thumbnail backdrop and rectangular CTA fills |
| Dark Taupe | `#6B5D4F` | Secondary metadata, subtitles, muted buttons, scripture references |
| Logo Crimson | `#B91C1C` | Official JLJ crimson accent — use sparingly for focal accents only |
| Editorial Gold | `#B8985A` | Hairline rules, badges, eyebrows, and subtle warm accents on light or dark |
| Thumbnail Gold | `#C9A24D` / `#D8B66A` | Key-phrase highlight gold on black sermon thumbnails (never neon/lemon yellow) |

## Typography & Button Tokens

- **Korean headings & badges**: **에이투지체 (`A2Gche`)** when installed locally or in web CSS; in Linux/Pillow sandboxes where `A2Gche` is unavailable, fall back cleanly to **Noto Sans KR Bold** (`NotoSansCJK-Bold.ttc` / `NotoSansKR-Bold.otf`), **NanumSquare Bold**, or **Malgun Gothic Bold**.
- **Korean body & labels**: **본고딕 (`Source Han Sans K` / `Noto Sans KR`)**.
- **Interactive / UI badges & buttons**: Rectangular (clean minimal radius, no pill clutter), weight `500`, filled `#0A0A08` or `#6B5D4F` with crisp `#FDFAF6` text.
- **Explicitly forbidden**:
  - `Dancing Script` or generic playful brush fonts
  - Thick 3D beveled text, rainbow/neon gradients, heavy outer glow
  - Active-nav underline borders in UI mockups
  - Emojis inside formal ministry posters, letters, or brand visuals

## Brand Lockups & Naming Rules

| Context | Required Lockup | Forbidden |
| --- | --- | --- |
| General ministry branding | `Just Like Jesus Ministry` (compact thumbnails: `Just Like Jesus`) | `JLJM` as a standalone visual logo/lockup |
| Online Bible school | `Just Like Jesus School` | `JLJM SCHOOL` |
| Official emblem | Supplied `logo.png` via `manage-brand-assets` / `edit-image` | Redrawn or text-generated approximations |

- Reference founding scriptures (quote verbatim only when requested): **John 14:12**, **Isaiah 61:1**.

## Anti-AI-Slop Checklist

Reject and revise any draft exhibiting these failure modes:

- Glowing neon purple/blue/gold aura clouds behind speakers or floating AI sparkles
- Floating generic clip-art icons (glowing crosses, floating altars, praying-hands overlays)
- Glossy plastic skin smoothing or altered speaker age
- Crowded multi-font hierarchy or cramped edges (`< 3–5%` margin)
- Inconsistent letterforms or merged/broken Hangul jamo

Aim instead for flat matte contrast, crisp editorial grid alignment, 1–2 restrained motifs, real photography or clean duotone portraits, and generous breathing room.

## Filename & Upload Hygiene

- Before uploading local files via `create-upload-url` or referencing them in scripts, copy/rename non-ASCII filenames (e.g., `로고.png` → `logo.png`) to lowercase ASCII to avoid path-validation issues across tool runtimes.
- Downscale images larger than `8 MB` or wider than `2048 px` before uploading to `edit-image`.

---

## Hybrid Pillow Deterministic Korean Text Overlay

**Trigger condition (2-edit circuit breaker):** After 2 `edit-image` passes, if vertical centering, line spacing, speaker-name horizontal centering, or Hangul glyphs still drift, stop prompting text in the diffusion model and composite text deterministically:

1. Generate/edit a **text-free** artwork (`1280x720` or `2048x2048`) containing ONLY the background, speaker portrait, and official JLJ logo (`"No text anywhere in the image"`).
2. Download or use the local image file (or if `r2.dev` is blocked in sandbox, use local base / ask user if needed; when sandbox can access the base image, overlay directly).
3. Render exact Korean text using Pillow `ImageDraw.textbbox()` so the combined `title + speaker name` group is **mathematically centered vertically** (`y_start = (H - total_h) // 2`) and the speaker name is **mathematically centered horizontally** on the title block (`x_center = left_margin + title_block_w // 2`).
4. Inspect the rendered PNG visually, then upload via `create-upload-url({ mimeType: "image/png" })` + `curl` (or deliver the file directly).

### Reference Pillow Overlay Pattern (`1280x720` Sermon Thumbnail)

```python
from PIL import Image, ImageDraw, ImageFont

def render_sermon_overlay(
    bg_path: str,
    out_path: str,
    title_lines: list[tuple[str, str]],  # [(text, "#FFFFFF" | "#C9A24D"), ...]
    speaker_name: str,
    font_path: str,  # e.g. /usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc
    title_size: int = 84,
    speaker_size: int = 44,
    block_left: int = 56,
    block_right: int = 860,  # ~67% of 1280px width
) -> None:
    img = Image.open(bg_path).convert("RGBA")
    w, h = img.size
    draw = ImageDraw.Draw(img)
    title_font = ImageFont.truetype(font_path, title_size)
    speaker_font = ImageFont.truetype(font_path, speaker_size)

    line_gap = int(title_size * 0.28)
    speaker_gap = int(title_size * 0.48)
    x_center = (block_left + block_right) // 2

    title_boxes = [draw.textbbox((0, 0), t, font=title_font, stroke_width=3) for t, _ in title_lines]
    spk_box = draw.textbbox((0, 0), speaker_name, font=speaker_font, stroke_width=2)
    title_hs = [b[3] - b[1] for b in title_boxes]
    spk_h = spk_box[3] - spk_box[1]
    total_h = sum(title_hs) + line_gap * (len(title_hs) - 1) + speaker_gap + spk_h

    # Exact vertical center of the combined title + speaker block
    y = (h - total_h) // 2
    for (text, color), box, lh in zip(title_lines, title_boxes, title_hs):
        tw = box[2] - box[0]
        tx = x_center - tw // 2 - box[0]
        ty = y - box[1]
        draw.text((tx + 3, ty + 4), text, font=title_font, fill=(0, 0, 0, 140))
        draw.text((tx, ty), text, font=title_font, fill=color, stroke_width=3, stroke_fill=(10, 10, 8, 220))
        y += lh + line_gap

    y = y - line_gap + speaker_gap
    sw = spk_box[2] - spk_box[0]
    sx = x_center - sw // 2 - spk_box[0]
    sy = y - spk_box[1]
    draw.text((sx + 2, sy + 3), speaker_name, font=speaker_font, fill=(0, 0, 0, 140))
    draw.text((sx, sy), speaker_name, font=speaker_font, fill="#D8B66A", stroke_width=2, stroke_fill=(10, 10, 8, 220))
    img.convert("RGB").save(out_path, "PNG")
```
