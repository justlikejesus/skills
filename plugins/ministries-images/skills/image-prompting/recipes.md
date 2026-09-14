# Prompt recipes by use case

Starting points, adapted from the official GPT Image 2.5 guide plus ministry deliverables. Replace bracketed parts; keep the constraint lines. Settings are given as `generate-image` / `edit-image` arguments.

## Contents

- Generation: event poster / Instagram card · Bible verse card · photorealistic portrait scene · infographic / process diagram · ad with exact tagline · logo on transparent background · slide with real numbers · scientific / teaching diagram · comic strip · app UI mockup · historical scene · holiday card · collectible / packaging
- Edits: translate in place · style transfer · identity-preserving outfit change · combine references · transparent product cutout · sketch → photoreal · remove an object · insert a person into a scene · swap one object in a room · multi-turn refinement · consistent character across pages

---

## Generation

### Event poster / Instagram card (Korean text)

`size: "1024x1536"`, `quality: "high"`, `model: "gpt-image-2.5-sunburst"` when the text is the point.

```
Deliverable: Instagram portrait poster for a church youth retreat.
Scene: warm evening light over a lakeside campground, a small group of young adults seen from behind around a campfire, soft film grain, gentle bokeh; photorealistic photograph.
Composition: dark, calm area across the top third reserved for the title; the scene fills the rest.
Text (EXACT, Korean, each appears once):
Title: "2026 청년 수련회" — largest, bold gothic Hangul, white with a thin dark outline.
Subtitle: "다시, 처음 사랑" — below the title, warm gold, slightly smaller.
Details, small, bottom band: "8월 14일(금)–16일(주일) · 양평 수양관".
No other text. No watermarks, no logos.
```

Add the JLJ logo with a follow-up `edit-image` on the result: `imageUrls: [poster URL, logo URL]`, "Image 2: supplied official JLJ logo; place it small in the bottom-right, preserving shape and colors. Do not change anything else."

### Bible verse card

`size: "1024x1024"` (feed) or `"1024x1536"` (story), `quality: "high"`.

```
Deliverable: square Scripture card for social media.
Scene: minimal, calm — soft paper texture in warm off-white, a single thin gold line ornament, generous negative space; flat design, no photography.
Text (EXACT, verbatim, appears once):
"[verse text exactly as given]"
Reference below it, smaller: "[book chapter:verse]"
Typography: clean serif for the verse, small sans-serif for the reference, both charcoal (#333). Centered, comfortable line breaks at phrase boundaries.
No other text, no illustrations of people, no watermarks.
```

### Photorealistic portrait scene

`size: "1024x1536"`, `quality: "medium"`.

```
Create a photorealistic candid photograph of [subject] [doing what] in [place].
[Skin/material texture details]. Shot like a 35mm film photograph, medium close-up at eye level, 50mm lens, soft daylight, shallow depth of field, subtle film grain, natural color balance.
Honest and unposed; real skin texture, worn materials, everyday detail. No glamorization, no heavy retouching.
```

### Infographic / process diagram

`size: "1024x1536"`, `quality: "high"`.

```
Create a detailed infographic explaining [process] for [audience].
Show the flow from [stage 1] → [stage 2] → … with arrows, and label every part: [labels, verbatim].
Clean flat vector style, white background, consistent icon set, readable labels, enough white space to scan. No decorative clutter.
```

Verify labels and arrows, not just looks.

### Ad with exact tagline

`size: "1024x1536"`, `quality: "medium"`.

```
[Campaign description: brand, audience, mood, setting, poses, color direction].
Render the tagline "[tagline]" exactly once, clearly and legibly, integrated into the layout.
No extra text, no watermarks, no unrelated logos.
```

### Logo on transparent background

`size: "1024x1024"`, `quality: "medium"`, `background: "transparent"`, `outputFormat: "png"`, `n: 4` for variations.

```
Create an original, non-infringing logo for "[name]", a [what it is].
Warm, simple, timeless; clean vector-like shapes, strong silhouette, balanced negative space. Favor simplicity so it reads at small and large sizes. Flat design, minimal strokes, no gradients unless essential.
Fully transparent background. Single centered logo with generous padding, clean alpha edges, no solid backdrop, scenery, checkerboard or watermark.
```

### Slide with real numbers

`size: "1536x864"`, `quality: "high"`.

```
Create one presentation slide titled "[title]".
White background, modern sans-serif (Inter-like), crisp minimal layout. Include:
- [chart or diagram type] with these exact values: [label: value, …]
- Footnote, small: "[source text]"
- Small logo placeholder bottom-right.
Highly readable text, clear data hierarchy, polished spacing. No clip art, stock photos, gradients, shadows or decoration.
```

### Scientific / teaching diagram

`size: "1536x1024"`, `quality: "high"`.

```
Create a simple [subject] diagram titled "[title]" for [audience].
Show [components] connected with arrows; label: [labels, verbatim].
Clean classroom handout look: white background, simple icons, clear labels, easy-to-read text. Avoid tiny text, extra decoration, or anything that makes it hard to understand.
```

### Comic strip

`size: "1024x1536"`, `quality: "medium"`.

```
Create a vertical comic-style strip with [N] panels.
Panel 1: [one concrete visual beat].
Panel 2: …
Consistent character design across panels. [Style]. No speech text unless quoted here.
```

### App UI mockup

`size: "1024x1536"`, `quality: "medium"`.

```
Create a realistic mobile app UI mockup for [product]. Show [screen contents: header, list with small photos and categories, a "[section]" section, basic info].
Practical and easy to use: white background, subtle accent colors, clear typography, minimal decoration. It should look like a real, well-designed shipped app. Place the mockup in an iPhone frame.
```

### Historical scene

`size: "1024x1536"`, `quality: "medium"`.

```
Create a realistic [scene] in [place] on [date]. Photorealistic, period-accurate clothing, staging and environment.
```

Inspect clothing, objects and setting for anachronisms.

### Holiday card

`size: "1024x1536"`, `quality: "medium"`.

```
Create a [holiday] card illustration.
Scene: [concrete scene]. Mood: [warm, nostalgic…]. Style: premium card photography, soft cinematic lighting, realistic textures, shallow depth of field, print-quality composition.
Include ONLY this card text (verbatim): "[text]"
Original artwork only; no trademarks, watermarks or logos.
```

### Collectible / packaging

`size: "1024x1536"`, `quality: "medium"`.

```
Create a collectible [object] in [packaging type]. Concept: [idea]. Style: premium product photography, realistic materials, studio lighting, shallow depth of field, sharp label printing.
Include ONLY this packaging text (verbatim): "[text]". Original design; no trademarks, watermarks or logos.
```

---

## Edits

All via `edit-image` with `imageUrls`; `size: "auto"` unless reframing; `quality: "medium"` for photos, `"high"` when text is involved.

### Translate in place

```
Translate the text in the image to Korean. Do not change any other aspect of the image.
```

Check for words left untranslated and for altered layout.

### Style transfer

`imageUrls: [style reference]`

```
Use the same style from image 1 and generate [new subject] on a [background]. Do not copy the subject of image 1.
```

### Identity-preserving outfit change

`imageUrls: [person, garment 1, garment 2, …]`

```
Dress the person in image 1 using the clothing in images 2–[N]. Do not change their face, facial features, skin tone, body shape, pose, expression, hairstyle or proportions. Replace only the clothing, fitting the garments naturally to the existing pose with realistic fabric behavior. Match lighting, shadows and color temperature so the outfit integrates photorealistically. Do not change the background, camera angle, framing or image quality; add no accessories, text, logos or watermarks.
```

### Combine references

`imageUrls: [scene, element source]`

```
Place the [element] from image 2 into the setting of image 1, [where], matching lighting, composition and background style. Do not change anything else.
```

### Transparent product cutout

`background: "transparent"`, `outputFormat: "png"`

```
Extract the product from image 1 and isolate it on a fully transparent background. Centered product, crisp silhouette, no halos or fringing. Preserve product geometry and label legibility exactly. Light polishing only. Do not add a backdrop, checkerboard, scenery or shadow; do not restyle the product.
```

Verify the alpha channel (edges, glass, shadows). For later edits, repeat "keep the transparent background".

### Sketch → photoreal

```
Turn this drawing into a photorealistic image. Preserve the exact layout, proportions and perspective. Choose realistic materials and lighting consistent with the sketch's intent. Do not add new elements or text.
```

### Remove an object

```
Remove the [object] from [where]. Do not change anything else.
```

### Insert a person into a scene

`imageUrls: [person photo]`

```
Generate a highly realistic scene where this person is [action] in [place]. It should look like a real photograph someone took, not a cinematic poster. Keep this person's exact facial features, proportions, hair and skin tone; [framing: centered, waist-up, looking away…]; [clothing]. [Time of day], natural lighting and realistic colors; grounded and unstyled. Avoid cinematic lighting, dramatic color grading or stylized composition.
```

### Swap one object in a room

`size: "1536x1024"` or `"auto"`

```
In this room photo, replace ONLY the [object] with [replacement]. Preserve camera angle, room lighting, floor shadows and surrounding objects. Keep all other aspects unchanged. Photorealistic contact shadows and material texture.
```

### Multi-turn refinement

1. Generate or edit the base; inspect.
2. `edit-image` with `imageUrls: [previous result URL]` and one change ("Make it look like a winter evening with snowfall."), restating anything critical ("keep the text and logo exactly as they are").
3. Compare against the previous result before adding another instruction.

### Consistent character across pages

Establish the character once (full design: proportions, outfit, palette, expression, style), then for each new page pass the established image as image 1:

```
Continue the story using the same character from image 1.
Scene: [new scene].
Character consistency: same [outfit], same facial features, proportions and color palette, same personality.
Style: [same style line as the first page].
Do not redesign the character. No text, no watermarks.
```
