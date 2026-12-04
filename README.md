<div align="center">

# ✝️ Just Like Jesus Skills

**예수님을 닮아가는 사역과 교육을 위한 Claude Code 스킬 마켓플레이스**

_Just Like Jesus Ministries · Just Like Jesus School_

[![Marketplace](https://img.shields.io/badge/Claude%20Code-Marketplace-7C3AED?style=for-the-badge)](https://docs.claude.com/en/docs/claude-code/plugin-marketplaces)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](#)
[![Made with Love](https://img.shields.io/badge/Made%20with-❤️-red?style=for-the-badge)](#)

</div>

---

## 📖 소개

**Just Like Jesus Skills**는 사역(Ministries)과 학교(School) 두 영역을 하나의 마켓플레이스에서 관리하는 통합 저장소입니다. 모든 플러그인은 `category`와 `tags`로 구분되어 있어, 필요한 영역의 도구를 쉽게 찾고 설치할 수 있습니다.

> _"내가 너희에게 행한 것 같이 너희도 행하게 하려 하여 본을 보였노라" — 요한복음 13:15_

---

## ✨ 제공 플러그인

### 🎓 School (학교)

#### [`school-seeders`](./plugins/school-seeders) — 쓰기 전용 시드

`school-monorepo`의 Neon 데이터베이스에 콘텐츠를 시드(seed)하는 도구입니다. 모든 스킬은 **두 단계 출력(데이터 파일 + 실행기)** + **단일 트랜잭션** + **재실행 가능(idempotent)** 패턴을 따릅니다.

| 스킬 | 설명 |
| :--- | :--- |
| [`seed-bible-translation`](./plugins/school-seeders/skills/seed-bible-translation) | OSIS XML, USFM, Zefania, JSON, CSV/TSV, SQLite 등 모든 일반적인 성경 포맷을 자동 인식하여 `bible_translations` / `bible_books` / `bible_verses` 테이블에 시드합니다 |
| [`seed-course-from-srt`](./plugins/school-seeders/skills/seed-course-from-srt) | SRT 자막으로부터 한국어 + 영어 이중 언어의 강의 초안(제목, 설명, 챕터, 레슨, 강사 소개, TipTap `detail_page_json`, 비디오 챕터, 성경 구절 마커)을 생성하고 시드합니다. 슬러그가 이미 존재하면 _evaluate-and-feedback_ 모드로 전환됩니다 |
| [`seed-quiz-from-srt`](./plugins/school-seeders/skills/seed-quiz-from-srt) | 기존 챕터에 부담 없는 시청 확인용(KO + EN) 퀴즈를 시드합니다. `multiple_choice` / `true_false` / `fill_blank`만 사용하며, 강조된 자막 구간을 근거로 합니다 |

#### [`school-evaluators`](./plugins/school-evaluators) — 읽기 전용 감사

기존 콘텐츠가 규약과 일치하는지 감사하는 **읽기 전용(read-only)** 도구입니다. **DB를 절대 변경하지 않습니다.**

| 스킬 | 설명 |
| :--- | :--- |
| [`course-content-lint`](./plugins/school-evaluators/skills/course-content-lint) | 기존 강의를 18개 등록 전환(enrollment-conversion) 규칙과 구조 규약에 대해 감사합니다. 6개 관점 점수표(전환·교수법·신학적 정합성·이중언어 균형·신뢰·일관성)와 표면별 위반 목록을 마크다운으로 출력합니다 |
| [`quiz-content-lint`](./plugins/school-evaluators/skills/quiz-content-lint) | 기존 챕터 퀴즈를 15개 기계적 규칙·문항 유형별 규칙·자문 평가표(advisor rubric)에 대해 감사합니다. 6개 관점 점수표(문항 메커니즘·공정성/Bloom·자막 근거·커버리지/순환·이중언어 균형·교수법적 가치)와 문항별 위반 목록을 마크다운으로 출력합니다 |

### ⛪ Ministries (사역)

#### [`ministries-images`](./plugins/ministries-images) — 이미지 생성·편집 및 브랜드 디자인 가이드

JLJM admin MCP의 `generate-image` / `edit-image` 도구(OpenAI GPT Image 2.6)와 브랜드 자산 카탈로그를 일관되게 활용하기 위한 가이드입니다.

| 스킬 | 설명 |
| :--- | :--- |
| [`image-prompting`](./plugins/ministries-images/skills/image-prompting) | GPT Image 2.6 (`sunburst`/`flare`) 모델·품질·크기 선택 기준, `manage-brand-assets` 우선 조회 및 8인 설교자 카탈로그, 설교 유튜브 썸네일 스펙(`references/jlj-thumbnails.md`), 1:1 행사 포스터·2:1 신청서 배너 레시피(`references/recipes.md`), JLJM 브랜드 팔레트·하이브리드 Pillow 한글 텍스트 오버레이(`references/brand-system.md`)를 포함합니다 |

#### [`ministries-comms`](./plugins/ministries-comms) — 대량·타겟 문자(SMS/LMS/MMS) 캠페인 운영

JLJM admin MCP와 Aligo SMS를 활용한 주간·행사 문자 발송의 표준 플레이북입니다.

| 스킬 | 설명 |
| :--- | :--- |
| [`sms-broadcast-ops`](./plugins/ministries-comms/skills/sms-broadcast-ops) | `t.jljm.org` 단축 URL 재사용·생성, 수신자 없는 `preview-sms-send` 90B EUC-KR 사전 검증 및 기호 치환표(`references/euc-kr-rules.md`), `"전체문자"`(`allContactBooks: true` vs 특정 주소록) 구분, KST 예약(`rdate`/`rtime`)·잔액 확인, 발송 후 `get-sms-campaign-results`("전송중" 대기 구분) 및 `manage-blocked-numbers` 수신거부 정리를 안내합니다 |

#### [`ministries-ops`](./plugins/ministries-ops) — 행사 인쇄·해외선교·성전 좌석·줌 출석·입금 대조

반복되는 사역 행정·현장 운영 업무를 검증된 파이썬 스크립트와 SOP로 자동화합니다.

| 스킬 | 설명 |
| :--- | :--- |
| [`print-forms-and-nametags`](./plugins/ministries-ops/skills/print-forms-and-nametags) | 한컴(한글) 페이지 넘침과 `1층` 줄바꿈 깨짐을 방지하는 A4 `.docx` + `.pdf` 인쇄물 생성기(8분할 명찰·2분할 절취선 QR 신청서·4분할 조별 팻말·1페이지 명단·숙소 체크인표). 고정 행 높이·ZWJ·단일 페이지 오버플로우 검증 스크립트(`scripts/build_print_layout.py`) 및 한컴 규칙(`references/hancom-print-rules.md`) 포함 |
| [`overseas-mission-ops`](./plugins/ministries-ops/skills/overseas-mission-ops) | 해외 단기선교 7단계 재사용 SOP(`references/mission-sop.md`), 시니어 친화형 단톡방 공지·투표 10종 템플릿(`references/kakaotalk-templates.md`), `create-form(cloneFromForm)` 이중언어 신청서 복제, 주간 준비 Zoom 개설, 여권 사진 일괄 EXIF 회전·크롭·`1600×1126` 리사이즈 및 매니페스트 생성 스크립트(`scripts/process_passports.py`) 포함 |
| [`osanri-conference-seating`](./plugins/ministries-ops/skills/osanri-conference-seating) | 오산리·대성전 집회용 결정적 좌석 배정기 및 무중복 검증기(`scripts/allocate_and_verify.py`). 교회·가족·연령·배려석 우선순위로 `좌석표`·`배정명단`·`라벨출력_프린텍(A-1-1)` 3시트 엑셀과 선택적 `manage-summit-attendee(bulk_assign_seats)` DB 동기화 페이로드를 생성하고, 1:1 무결성 드리프트 검증 실패 시 즉시 중단합니다 |
| [`zoom-prayer-attendance`](./plugins/ministries-ops/skills/zoom-prayer-attendance) | 정기 Zoom 기도회 KST 출석 매트릭스 및 연속 결석자 관리. `zoom-meeting-participants(batch-attendance)` 단일 호출 집계, 유령 접속 필터링, 닉네임 정규화 규칙(`references/nickname-normalization.md`), `search-contacts(queries)` 일괄 연락처 조회를 지원합니다 |
| [`form-deposit-and-roster-reconcile`](./plugins/ministries-ops/skills/form-deposit-and-roster-reconcile) | 비서밋 유료 클래스·선교 회비 입금 대조(`match-form-deposits` 우선) 및 손글씨 방문자 명단 OCR → 미납 노랑 강조·신청서 없는 입금자·동명이인 플래그·연락처 보완 엑셀 작성 및 `manage-sms-contacts(sync_from_form)` / `import-sms-contacts` 주소록 동기화를 안내합니다 |

#### [`ministries-media`](./plugins/ministries-media) — 찬양 가사 PPTX·다국어 설교·줌스쿨 강의 정리

주간 예배, 글로벌 유튜브 채널, 줌스쿨 교육 콘텐츠 제작을 표준화합니다.

| 스킬 | 설명 |
| :--- | :--- |
| [`worship-lyrics-pptx`](./plugins/ministries-media/skills/worship-lyrics-pptx) | 악보 사진·찬양 콘티·성경 봉독을 16:9 블랙(프로젝터) 또는 화이트(TV) `.pptx`로 제작합니다. 모든 텍스트 런과 슬라이드 배경에 `<a:srgbClr>`를 명시 직렬화하여 OpenOffice 검은 화면 버그를 영구 방지하는 검증 스크립트(`scripts/build_worship_pptx.py`) 포함 |
| [`multilingual-sermon-media`](./plugins/ministries-media/skills/multilingual-sermon-media) | 고정 9개 언어(`EN, AR, ZH, JA, FR, PT, ES, RU, VI`) 원샷 설교 제목·캡션 번역표, 9개 언어 기독교 용어집(`references/ministry-glossary.md`), 타임코드 무손실 `.srt` 번역 검증(`scripts/validate_srt.py`), 한글 발음 더빙 가이드, 질문형 후킹 멘트 + 50/100자 스레드 홍보 문구를 작성합니다 |
| [`zoom-lecture-summary`](./plugins/ministries-media/skills/zoom-lecture-summary) | `zoom-recordings(transcript)` 또는 업로드 `.vtt`를 정제(`scripts/lecture_tools.py`)하여 `~이다/~했다` 평어체·`"강사"` 표기 금지·`로마서4장7절` 성경 구절 규격의 학습 요약 PDF/DOCX를 제작하고, 기존 `t.jljm.org` 단축 링크를 `manage-short-urls`로 재사용 업데이트합니다 |

claude.ai / ChatGPT에 개별 스킬로 업로드하려면 zip으로 묶으세요:

```shell
scripts/zip-skill.sh ministries-images image-prompting ~/Downloads
scripts/zip-skill.sh ministries-comms sms-broadcast-ops ~/Downloads
scripts/zip-skill.sh ministries-ops print-forms-and-nametags ~/Downloads
scripts/zip-skill.sh ministries-media worship-lyrics-pptx ~/Downloads
```

---

## 🚀 빠른 시작

### 1. 마켓플레이스 등록

Claude Code 안에서 다음 명령어를 실행하세요.

```shell
/plugin marketplace add justlikejesus/skills
```

### 2. 플러그인 설치

```shell
/plugin install school-seeders@jljm-skills
/plugin install school-evaluators@jljm-skills
/plugin install ministries-images@jljm-skills
/plugin install ministries-comms@jljm-skills
/plugin install ministries-ops@jljm-skills
/plugin install ministries-media@jljm-skills
```

### 3. 사용해 보기

```shell
/seed-bible-translation <bible-file-path> [--code KRV] [--lang ko]
/seed-course-from-srt <srt-path> [additional-srt-paths...]
/seed-quiz-from-srt <course-slug> <chapter-position-0indexed> <srt-path>
/course-content-lint <course-slug> [--rule <N>[,N,...]] [--locale ko|en] [--snapshot] [--severity error|warn|info]
/quiz-content-lint <course-slug> <chapter-position-0indexed> [--srt <path>] [--rule <ID>[,ID,...]] [--locale ko|en] [--snapshot] [--severity error|warn|info]
```

Ministries 스킬은 대화 문맥(예: `"이번 주 설교 유튜브 링크 전체문자 보내줘"`, `"오산리 좌석표 배정하고 검증해줘"`, `"필리핀 선교 여권 사진 일괄 정리해줘"`, `"찬양 악보 사진으로 블랙 PPT 만들어줘"`)에 따라 자동으로 활성화됩니다.

---

## 📂 디렉토리 구조

```
skills/
├── .claude-plugin/
│   └── marketplace.json                     # 마켓플레이스 카탈로그
├── scripts/
│   └── zip-skill.sh                         # claude.ai / ChatGPT 업로드용 스킬 zip 패키저
└── plugins/
    ├── school-seeders/                      # 🎓 School (쓰기)
    │   ├── .claude-plugin/plugin.json
    │   └── skills/
    │       ├── seed-bible-translation/SKILL.md
    │       ├── seed-course-from-srt/SKILL.md
    │       └── seed-quiz-from-srt/SKILL.md
    ├── school-evaluators/                   # 🎓 School (읽기)
    │   ├── .claude-plugin/plugin.json
    │   └── skills/
    │       ├── course-content-lint/SKILL.md
    │       └── quiz-content-lint/SKILL.md
    ├── ministries-images/                   # ⛪ Ministries (이미지·브랜드)
    │   ├── .claude-plugin/plugin.json
    │   └── skills/
    │       └── image-prompting/
    │           ├── SKILL.md
    │           ├── references/              # jlj-thumbnails.md, recipes.md, brand-system.md
    │           └── assets/                  # 로고·설교자 사진 원본
    ├── ministries-comms/                    # ⛪ Ministries (문자 캠페인)
    │   ├── .claude-plugin/plugin.json
    │   └── skills/
    │       └── sms-broadcast-ops/
    │           ├── SKILL.md
    │           └── references/euc-kr-rules.md
    ├── ministries-ops/                      # ⛪ Ministries (행사·선교·행정 운영)
    │   ├── .claude-plugin/plugin.json
    │   └── skills/
    │       ├── print-forms-and-nametags/
    │       │   ├── SKILL.md
    │       │   ├── references/hancom-print-rules.md
    │       │   └── scripts/build_print_layout.py
    │       ├── overseas-mission-ops/
    │       │   ├── SKILL.md
    │       │   ├── references/mission-sop.md
    │       │   ├── references/kakaotalk-templates.md
    │       │   └── scripts/process_passports.py
    │       ├── osanri-conference-seating/
    │       │   ├── SKILL.md
    │       │   ├── references/sanctuary-layout.md
    │       │   └── scripts/allocate_and_verify.py
    │       ├── zoom-prayer-attendance/
    │       │   ├── SKILL.md
    │       │   └── references/nickname-normalization.md
    │       └── form-deposit-and-roster-reconcile/
    │           ├── SKILL.md
    │           └── references/reconcile-rules.md
    └── ministries-media/                    # ⛪ Ministries (찬양·다국어·강의정리)
        ├── .claude-plugin/plugin.json
        └── skills/
            ├── worship-lyrics-pptx/
            │   ├── SKILL.md
            │   ├── references/formatting-rules.md
            │   └── scripts/build_worship_pptx.py
            ├── multilingual-sermon-media/
            │   ├── SKILL.md
            │   ├── references/ministry-glossary.md
            │   ├── references/formats.md
            │   └── scripts/validate_srt.py
            └── zoom-lecture-summary/
                ├── SKILL.md
                ├── references/style-and-templates.md
                └── scripts/lecture_tools.py
```

---

## 🛠️ 새 스킬 기여하기

1. 적절한 플러그인 디렉토리 (`plugins/<plugin-name>/skills/`)에 새 스킬 폴더를 만듭니다
2. `SKILL.md`에 frontmatter (`name`, `description`)와 간결한 본문을 작성하고, 상세 레퍼런스는 `references/`, 결정적 검증·생성 로직은 `scripts/`로 분리합니다
3. 새 플러그인을 만들 경우 `.claude-plugin/plugin.json`을 추가하고 루트의 `marketplace.json`에 항목을 등록합니다 (`category`는 `ministries` 또는 `school`)
4. 로컬에서 검증한 뒤 PR을 보내주세요

```shell
/plugin validate .
```

---

## 🙏 함께 만드는 분들

| 역할 | 이름 |
| :--- | :--- |
| Maintainer | **Jay Cho** ([@justlikejesus](https://github.com/justlikejesus)) |
| Organization | Just Like Jesus Ministries · Just Like Jesus School |

---

<div align="center">

**Soli Deo Gloria — 오직 하나님께 영광**

</div>
