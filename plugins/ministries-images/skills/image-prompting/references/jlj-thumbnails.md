# JLJ 설교 유튜브 썸네일 스펙

제목과 설교자 이름만 받아도 브랜드 에셋(`manage-brand-assets` / 내장 설교자 사진 + 공식 로고)을 사용해 `edit-image`로 16:9 완성 썸네일 1장을 제작한다. 이번 요청이 기본 기준과 다르면 이번 요청을 우선한다. 프롬프트만 요청하면 이미지 생성 없이 프롬프트만 제공한다. 행사 포스터·전단·신청서 배너에는 이 스펙을 자동 적용하지 않는다.

## 목차

- 에셋 조회 및 설교자 카탈로그
- 실행 절차 (MCP · GPT Image 2.6)
- 기본 구도
- 제목과 이름 — 핵심 기준
- 인물 및 시리즈 다양성 규칙
- 영적 배경과 조명
- 수정 루프 차단 및 하이브리드 Pillow 폴백
- 프롬프트 템플릿

## 에셋 조회 및 설교자 카탈로그

**1단계 — 반드시 `manage-brand-assets({ action: "list" })` 먼저 호출:**
로고(`category: "logo"`)와 설교자 사진(`category: "portrait"`)을 먼저 조회한다. 저장된 URL이 있으면 그 URL을 최우선 사용한다.

**2단계 — 레지스트리에 없을 때의 기본 매핑 및 상시 설교자 목록:**

| 입력 이름 / 별칭 | 기본 표시 이름 | 조회 / 폴백 URL |
| --- | --- | --- |
| 김민한, 김민한목사, 김민한 목사님 | 김민한 목사님 | `manage-brand-assets` 우선 → 폴백: `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/speakers/kim-minhan.png` |
| 여수아, 여수아목사, 여수아 목사님 | 여수아 목사님 | `manage-brand-assets` 우선 → 폴백: `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/speakers/yeo-sua.png` |
| 권영미, 권영미대표, 영미권, Youngmi Kwon | 권영미 대표 | `manage-brand-assets` 우선 → 폴백: `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/speakers/kwon-youngmi.jpg` |
| 김성결, 김성결목사, 김성결 목사님 | 김성결 목사님 | `manage-brand-assets(search: "김성결")` 조회; 없으면 사진 업로드 후 `save` 제안 |
| 엄덕섭, 엄덕섭형제, 엄덕섭 목사 | 사용자 표기 우선 (기본: 엄덕섭 형제) | `manage-brand-assets(search: "엄덕섭")` 조회; 없으면 사진 업로드 후 `save` 제안 |
| 박정국, 박정국목사, 박정국 목사님 | 박정국 목사님 | `manage-brand-assets(search: "박정국")` 조회; 없으면 사진 업로드 후 `save` 제안 |
| 이희정, 이희정목사, 이희정 사모 | 사용자 표기 우선 (기본: 이희정 목사님) | `manage-brand-assets(search: "이희정")` 조회; 없으면 사진 업로드 후 `save` 제안 |
| 다니엘 아예테, Daniel Ayettey, Pastor Daniel Ayettey | 다니엘 아예테 목사 / Pastor Daniel Ayettey | `manage-brand-assets(search: "daniel")` 조회; 없으면 사진 업로드 후 `save` 제안 |
| JLJ 공식 로고 | 원본 로고 내부 문구 그대로 | `manage-brand-assets(category: "logo")` 우선 → 폴백: `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/logo.png` |

*(스킬 내부 `assets/` 폴더의 `logo.png`, `kim-minhan.png`, `yeo-sua.png`, `kwon-youngmi.jpg`는 런타임이 로컬 파일을 열 수 있을 때 시각 비교용으로 참조할 수 있다.)*

- 외모로 신원을 추측하거나 미등록 인물을 텍스트로 임의 생성하지 않는다.
- 사용자가 명시한 이름·호칭·언어 표기가 기본 표시 이름보다 항상 우선한다.
- 이번 요청에서 새 사진을 첨부했다면 `/mnt/user-data/uploads/` 확인 → `create-upload-url` + `curl`로 조용히 업로드한다(불가 시 `upload-image` + `check-uploaded-files`).
- 반복 출연 설교자의 새 사진을 처음 올렸으면 작업 완료 후 `manage-brand-assets({ action: "save", key, name, category: "portrait", url, tags })` 저장을 1줄로 제안한다.
- 기존 썸네일을 수정할 때는 기존 썸네일 URL을 `image 1`, 설교자 사진을 `image 2`, 로고를 `image 3`으로 두고 과거 썸네일의 옛 제목·다른 사람 이름을 복사하지 않는다.

## 실행 절차 (MCP · GPT Image 2.6)

1. `edit-image` 호출: `imageUrls: [설교자 사진 URL, 로고 URL]` (기존 썸네일 수정 시 `[썸네일 URL, 사진 URL, 로고 URL]`).
2. 권장 인자:
   - `model: "gpt-image-2.6-sunburst"` (구도만 빠르게 볼 때만 `"gpt-image-2.6-flare"` + `quality: "medium"`)
   - `size: "1280x720"` (유튜브 기본; 고해상도 원본은 `"2560x1440"`; `1920x1080`은 거부됨)
   - `quality: "high"` (한글 가독성 필수; 미흡 시 `"max"`)
   - `complexity: "high"` (단순 부분 수정 시 `"low"`)
   - `outputFormat: "png"`
3. 프롬프트에 아래 입력 역할 문장을 실제 `imageUrls` 순서에 맞춰 그대로 포함한다:
   `Image 1: supplied speaker photograph; preserve this exact person's facial features, real age, hairstyle, glasses, clothing and pose. Image 2: supplied official JLJ logo; place this actual logo visibly in the upper-left, preserving its exact shape, colors and internal text. Composite the supplied portrait and logo into the thumbnail; do not invent a replacement person or omit the logo.`
4. 호출 직전 설교자 사진과 로고 URL이 모두 들어 있는지 확인한다(다른 인물 사진 혼입 금지).
5. 반환된 인라인 이미지(또는 `inlinePreview: true` 축소 프리뷰)를 확인한다.

## 기본 구도

- 가로 16:9. 검정 중심의 깨끗하고 품격 있는 배경에 절제된 영적 삽화. 네모난 사진 패널이나 콜라주 경계 없이 하나의 연결된 장면으로 구성한다.
- **제목이 최우선이다.** 왼쪽 약 65~70%에 제목, 오른쪽 약 30~35%에 인물. 인물이 너무 작아 알아보기 어렵지 않게 균형을 맞춘다.
- **제목+이름 블록은 반드시 화면 세로의 정중앙(vertical center)에 배치한다.** 위쪽이나 아래쪽으로 치우치지 않게 하고, 가장자리 여백은 약 3~5% 유지한다.
- 공식 로고는 좌측 상단에 작고 선명하게 배치한다. 필요 시 영문 `"Just Like Jesus"`만 절제하여 병기할 수 있으며, 임의의 `"JLJM"` 약어 표기나 홍보 문구는 넣지 않는다.

## 제목과 이름 — 핵심 기준

- 제공된 제목의 단어·숫자·편수·언어를 100% 보존한다(임의 번역·축약·부제·성경 구절 추가 금지).
- 선명하고 깔끔한 고딕체로 제목 영역을 안정감 있게 채우되, 지나치게 뚱뚱하고 답답한 극굵기(ultra-heavy) 폰트는 피한다.
- 의미 단위로 2~3줄 분절하고 단어 중간을 끊지 않는다. 사용자가 지정한 줄바꿈이 최우선이다.
- 핵심 구절은 차분하고 따뜻한 금색(`#C9A24D` / `#D8B66A`), 나머지는 흰색. 형광 노랑·레몬색 금지. 주요 줄 크기를 고르게 유지하고 조사·어미(`있습니다`, `아닙니다`)만 과도하게 키우지 않는다.
- 줄 간격은 답답하지 않게 충분히 확보하되 하나의 제목 덩어리로 읽히게 한다. 얇은 어두운 외곽선과 부드러운 그림자만 사용하고 두꺼운 3D 입체·네온 번짐을 피한다.
- **이름과 호칭은 제목 바로 아래에 크고 선명하게 배치하며, 이름의 가로 중심을 제목 블록의 가로 중심(예: x=4~68%라면 x=36%)에 맞춘다.** 화면 전체 중앙이나 인물 아래에 두지 않는다.

## 인물 및 시리즈 다양성 규칙

- **실제 나이 보존 (Anti-aging guard)**: 설교자의 실제 나이, 얼굴 윤곽, 피부 질감, 머리, 안경, 표정을 그대로 유지한다. 요청 없이 늙게 만들거나 지나치게 젊게/플라스틱처럼 보정하지 않는다.
- 얼굴·목·어깨·상반신을 함께 비례 조절한다. 과도한 붉은·주황 기운만 줄여 자연스러운 중립 피부 톤으로 보정한다.
- 원본 손과 마이크는 자연스럽게 유지하고 불필요한 손·손가락을 추가하지 않는다. 배경은 자연스럽게 블렌딩하고 두꺼운 흰 테두리를 넣지 않는다.
- **시리즈 의상·배경 반복 금지**: 같은 설교자의 연속 시리즈(예: `축복의 원리 3-1편 → 3-2편`)에서는 **이전 편과 동일한 의상·배경 분위기·색감을 그대로 재사용하지 않는다.** 배경 영적 상징과 보조 색감(예: 깊은 남색, 어두운 자주, 짙은 에메랄드, 따뜻한 앰버 등)을 회차마다 달리하고, 새 사진이 있으면 우선 사용하거나 요청 시 의상 톤을 변경한다.

## 영적 배경과 조명

- 제목에 어울리는 영적 상징 1~2개만 절제해 선택한다(회개→십자가·끊어진 사슬, 말씀→열린 성경, 열매→열매 맺는 나무, 우주/영광→은은한 성운과 작은 별빛).
- 제목 뒤는 단순하고 어둡게 유지해 가독성을 최우선한다.
- 인물 머리 뒤에 강한 후광(halo)을 두지 말고 가장 밝은 빛은 인물과 떨어진 영적 상징 쪽에 둔다.
- 피할 것: 큰 기도 손 클로즈업, 복잡한 군중, 과도한 불꽃·렌즈플레어, 나이트클럽 색채, 번잡한 AI 빛가루.

## 수정 루프 차단 및 하이브리드 Pillow 폴백

- 수정 프롬프트는 `[Change]`와 `[Keep]`을 분리해 한 번에 한 요소만 수정한다.
- **2회 차단 규칙**: `edit-image`로 한글 오탈자·제목 세로 중앙 정렬·이름 가로 중앙 정렬을 수정했는데도 **2회 이내에 해결되지 않으면 AI 텍스트 재시도를 즉시 중단한다.**
- 대신 `references/brand-system.md`의 **하이브리드 Pillow 텍스트 오버레이** 절차로 전환한다:
  1. `edit-image`로 **텍스트가 전혀 없는** 배경 + 설교자 인물 + 좌상단 로고 합성본 1장을 생성한다.
  2. Python Pillow로 한글 제목(금색 강조구절 포함)과 설교자 이름을 `textbbox()` 기준 정확한 세로 중앙·블록 가로 중앙 좌표로 합성한다.
  3. 최종 PNG를 `create-upload-url` + `curl`로 업로드(또는 직접 전달)하고 완성 URL을 보고한다.

## 프롬프트 템플릿

`edit-image`, `model: "gpt-image-2.6-sunburst"`, `imageUrls: [사진 URL, 로고 URL]`, `size: "1280x720"`, `quality: "high"`, `complexity: "high"`, `outputFormat: "png"`.

```text
Create a 16:9 YouTube thumbnail for a Korean sermon.

Image 1: supplied speaker photograph; preserve this exact person's facial features, real age, hairstyle, glasses, clothing and pose. Image 2: supplied official JLJ logo; place this actual logo visibly in the upper-left, preserving its exact shape, colors and internal text. Composite the supplied portrait and logo into the thumbnail; do not invent a replacement person or omit the logo.

Layout: one continuous scene, no photo panels or collage borders. Title block on the left ~65–70% of the width, speaker on the right ~30–35%, waist-up, cleanly blended into the scene with natural edges (no thick white outline). The combined title-and-name block is strictly vertically centered in the frame; ~3–5% outer margins.

Title text (EXACT, verbatim, Korean, appears once):
"[1행]"
"[2행]"
"[3행 — 선택]"
Clean bold gothic (sans-serif) Hangul — prominent and sharp, not ultra-heavy or cramped — broken at meaning boundaries, balanced font sizes per line, generous line spacing, thin dark outline and soft drop shadow, no thick 3D bevel or neon glow. Key phrase "[핵심 구절]" in warm muted gold (#C9A24D / #D8B66A); all other title text crisp white. No neon or lemon yellow.

Name (EXACT, appears once): "[여수아 목사님]" directly below the title, large enough to read on mobile, bold bright white or warm gold, horizontally centered on the title block (NOT on the whole frame and NOT under the speaker).

Background: black-dominant, clean and dignified, with 1–2 restrained spiritual symbols matching the title ([예: 십자가 / 열린 성경]) placed away from the speaker; brightest light sits on the symbol, not behind the speaker's head. Keep the area behind the title simple and dark. Distinct visual mood from previous episodes in the same series.

Speaker: strictly preserve real age (do not age up or rejuvenate), natural skin texture, hair, glasses, expression and clothing; scale face, neck, shoulders and body together; gently neutralize excess red/orange cast without washing out or plastic smoothing; keep original hands and microphone, add no extra hands.

No other text, no watermarks, no additional logos, no oversized praying hands, no crowds, no flames or lens-flare clutter.
```
