# JLJ 설교 유튜브 썸네일 스펙

제목과 설교자 이름만 받아도 내장 자료(설교자 사진 + 공식 로고 URL)를 사용해 `edit-image`로 완성 썸네일 1장을 제작한다. 이번 요청이 기본 기준과 다르면 이번 요청을 우선한다. 프롬프트만 요청하면 이미지 생성 없이 프롬프트를 제공한다. 행사 포스터·전단·헌금봉투에는 이 스펙을 자동 적용하지 않는다.

## 목차

- 자료 선택
- 실행 절차 (MCP)
- 기본 구도
- 제목과 이름 — 핵심 기준
- 인물
- 영적 배경과 조명
- 수정과 확인
- 프롬프트 템플릿

## 자료 선택

| 입력 이름/별칭 | 참조 URL | 기본 표시 이름 |
| --- | --- | --- |
| 김민한, 김민한목사, 김민한 목사님 | `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/speakers/kim-minhan.png` | 김민한 목사님 |
| 여수아, 여수아목사, 여수아 목사님 | `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/speakers/yeo-sua.png` | 여수아 목사님 |
| 권영미, 권영미대표, 영미권, Youngmi Kwon | `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/speakers/kwon-youngmi.jpg` | 권영미 대표 |
| JLJ 공식 로고 | `https://pub-1dcee32739aa4ce6890a464a384e12ab.r2.dev/assets/jlj/logo.png` | 원본 로고 내부 문구 그대로 |

- 위 매핑은 사용자가 지정한 것이다. 외모로 신원을 추측하지 않는다.
- 사용자가 명시한 이름·호칭·언어 표기를 기본 표시 이름보다 우선한다.
- 이번에 지정한 사진 URL이나 로고가 있으면 그 자료를 우선한다. 스킬 원본을 영구 교체하려면 별도 업데이트가 필요하다.
- 이름이 없고 대화에서도 알 수 없으면 이름만 묻는다. 미등록 인물은 사진 URL을 요청한다. 대체 인물을 텍스트로 만들어 진행하지 않는다.
- 기존 썸네일을 수정할 때는 그 썸네일 URL을 image 1(편집 원본)로 쓰고, 필요하면 인물 사진을 정체성 참고로 추가한다. 요청 없이 사진을 교체하지 않으며, 과거 썸네일의 옛 제목·다른 사람 이름을 복사하지 않는다.

## 실행 절차 (MCP)

1. `edit-image` 호출. `imageUrls` = `[설교자 사진 URL, 로고 URL]` (이 순서 = image 1, image 2). 기존 썸네일 수정이면 `[썸네일 URL, 사진 URL, 로고 URL]`로 두고 프롬프트의 입력 번호를 실제 순서에 맞춘다.
2. `size: "1280x720"` (유튜브 기본). 고해상도 원본이 필요하면 `"2560x1440"`. 1920x1080은 API가 거부한다.
3. `quality: "high"` (한글 제목 가독성 필수). 얼굴이 어색하거나 글자가 깨지면 `model: "gpt-image-2.5-sunburst"`로 재시도. 구도만 빨리 볼 때는 flare + `medium`.
4. `outputFormat: "png"`.
5. 프롬프트에 아래 문장을 그대로 포함한다 (입력 번호는 실제 순서에 맞춤):
   `Image 1: supplied speaker photograph; preserve this exact person's facial features, hairstyle, glasses, clothing and pose. Image 2: supplied official JLJ logo; place this actual logo visibly in the upper-left, preserving its shape and colors. Composite the supplied portrait and logo into the thumbnail; do not invent a replacement person or omit the logo.`
6. 호출 직전에 인물과 로고 URL이 모두 `imageUrls`에 들어 있는지 확인한다. 다른 인물 사진을 동시에 넣지 않는다.
7. 결과를 원본과 비교한다. 얼굴이 명백히 다르거나 로고가 빠졌으면 완료로 취급하지 않고, 결과 URL을 image 1로, 사진·로고를 다시 image 2·3으로 넣어 해당 부분만 수정한다. 한 번의 수정 후에도 해결되지 않으면 실패를 솔직히 알린다.

생성 모델의 얼굴·로고 재현이 픽셀 단위로 동일하다고 보장하지 않는다.

## 기본 구도

- 가로 16:9. 검정 중심의 깨끗하고 품격 있는 배경에 절제된 영적 삽화. 하나로 연결된 화면으로 만들고 네모난 사진 패널이나 콜라주 경계를 피한다.
- 제목이 가장 중요하다. 왼쪽 약 65~70%에 제목, 오른쪽 약 30~35%에 인물. 조절 가능한 기준이며 인물을 알아보기 어려울 만큼 작게 만들지 않는다.
- 제목과 이름 묶음을 화면의 중간 높이 근처에 안정적으로 놓고 위아래로 치우치지 않게 한다. 과한 빈 공간을 피하고 가장자리 여백은 약 3~5%.
- 공식 로고는 좌측 상단에 작고 선명하게. 원래 형태·비율·색상·내부 문구 보존. 별도 브랜드 문구나 홍보 문장을 임의로 추가하지 않는다.

## 제목과 이름 — 핵심 기준

- 제공된 제목의 단어·숫자·언어를 보존한다. 임의 번역·축약·부제·성경 구절을 넣지 않는다.
- 두껍고 선명한 고딕체로 제목 영역을 충분히 채운다. 의미 단위로 2~3줄, 단어 중간을 끊지 않는다. 지정된 줄바꿈을 우선한다.
- 핵심 구절은 차분하고 따뜻한 금색 계열(기준색 `#C9A24D`, 부드러운 밝은 금색 `#D8B66A`), 나머지는 흰색. 형광 노랑·레몬색·과도하게 밝은 노란색은 피한다. 금색도 검정 배경에서 충분히 읽히게 유지한다. 주요 줄 크기는 비슷하게 유지하고 '있습니다', '아닙니다'만 과하게 확대하지 않는다. 부제나 시리즈명을 작게 지정하면 그 위계를 따른다.
- 줄 간격은 조금 넉넉하되 한 제목으로 읽히게. 얇은 어두운 외곽선과 약한 그림자로 가독성 확보, 두꺼운 입체 효과·번짐은 피한다.
- **이름과 호칭은 제목 바로 아래, 이름의 가로 중심을 제목 블록의 가로 중심에 맞춘다. 화면 전체의 중앙이나 인물 아래가 아니다.** 제목 영역이 x=4~68%라면 이름 중심은 약 x=36%.
- 이름은 제목보다 작되 작은 화면에서도 읽힐 만큼 충분히 크고 굵게, 밝은 흰색/금색. 자연스러운 간격을 두고 이름만 화면 바닥에 멀리 떨어뜨리지 않는다.

## 인물

- 실제 얼굴 특징, 나이, 머리, 안경, 표정, 의상 유지. 요청 없이 정면으로 재생성하거나 젊게 만들지 않는다.
- 얼굴·목·어깨·몸을 함께 자연스럽게 비례 조절. 얼굴만 확대·이동하여 목과 어긋나게 하지 않는다.
- 과한 붉은색·주황색 기운을 줄여 자연스럽게 밝은 중립 피부 톤으로 보정. 원래 피부색과 질감을 유지하고 새하얗게 날리거나 플라스틱처럼 만들지 않는다.
- 원본 손과 마이크는 자연스럽게 유지하고 불필요한 손·손가락을 추가하지 않는다. 손 제거 요청은 지정된 손에만 적용.
- 사진 배경은 정리하고 가장자리를 자연스럽게 연결. 두꺼운 흰 테두리를 넣지 않는다.

## 영적 배경과 조명

제목에 어울리는 영적 상징 1~2개만 선택한다. 회개에는 십자가·끊어진 사슬, 말씀에는 열린 성경, 열매에는 열매 맺는 나무 등. 매번 모든 상징을 넣지 않는다. 우주 분위기가 어울리면 검정 바탕에 은은한 보라빛 성운과 작은 별빛.

제목 뒤는 단순하고 어둡게 유지한다. 인물 머리 뒤에 강한 후광을 넣지 않고 가장 밝은 빛은 인물에서 떨어진 영적 상징 쪽에 둔다. 얼굴은 알아볼 수 있게 하되 제목보다 눈에 띄게 과노출하지 않는다. 예수님이 등장하도록 요청받으면 배경 장면의 중심은 예수님이 되게 하고 강연자를 신성화하는 조명을 피한다.

피할 것: 배경의 큰 기도 손 클로즈업, 복잡한 사람 무리, 과한 불꽃·광선·장식, 나이트클럽 같은 색채, 얼룩덜룩한 효과.

## 수정과 확인

수정 프롬프트에 변경할 항목과 유지할 항목을 구분한다. 이름 위치만 수정하면 얼굴·배경·제목 크기·줄 간격·로고를 유지한다. 새 제목 요청은 필요한 줄바꿈과 관련 배경을 조절하되 승인된 스타일은 유지한다.

결과에서 확인: 제목·이름의 오탈자/누락, 제목 아래 이름 중심 정렬, 글씨 잘림, 인물 비율, 손 왜곡, 로고 변형, 과도한 후광. 명백한 오류가 있으면 해당 부분만 수정한다. 완성 이미지 1장(URL)을 제공하고 장황한 디자인 설명을 붙이지 않는다. 다른 출력 형식을 요청하지 않으면 별도 문서·코드·PDF는 만들지 않는다.

## 프롬프트 템플릿

`edit-image`, `imageUrls: [사진 URL, 로고 URL]`, `size: "1280x720"`, `quality: "high"`, `outputFormat: "png"`.

```
Create a 16:9 YouTube thumbnail for a Korean sermon.

Image 1: supplied speaker photograph; preserve this exact person's facial features, hairstyle, glasses, clothing and pose. Image 2: supplied official JLJ logo; place this actual logo visibly in the upper-left, preserving its shape and colors. Composite the supplied portrait and logo into the thumbnail; do not invent a replacement person or omit the logo.

Layout: one continuous scene, no photo panels or collage borders. Title block on the left ~65–70% of the width, the speaker on the right ~30–35%, waist-up, cleanly cut out from the original background and blended into the scene with natural edges (no thick white outline). Title and name group sit near the vertical middle; ~3–5% margins.

Title text (EXACT, verbatim, Korean, appears once):
"[1행]"
"[2행]"
"[3행 — 선택]"
Bold, clean gothic (sans-serif) Hangul filling the title area, 2–3 lines broken at meaning boundaries, similar size per line, slightly generous line spacing, thin dark outline and soft shadow, no thick 3D bevel or glow. Key phrase "[핵심 구절]" in warm muted gold (#C9A24D / #D8B66A); all other title text white. No neon or lemon yellow.

Name (EXACT, appears once): "[여수아 목사님]" directly under the title, smaller but bold and readable, bright white or gold, horizontally centered on the title block (not on the frame, not under the speaker).

Background: black-dominant, clean and dignified, with 1–2 restrained spiritual symbols that fit the title ([예: 십자가 / 열린 성경]) placed away from the speaker; the brightest light sits on the symbol, not behind the speaker's head. Keep the area behind the title simple and dark. Optional faint purple nebula and small stars if a cosmic mood fits.

Speaker: keep real age, hair, glasses, expression and clothing; scale face, neck, shoulders and body together; reduce excess red/orange cast to a natural neutral skin tone without washing out; keep original hands and microphone, add no extra hands.

No other text, no watermarks, no additional logos, no oversized praying hands, no crowds, no flames or lens-flare clutter.
```
