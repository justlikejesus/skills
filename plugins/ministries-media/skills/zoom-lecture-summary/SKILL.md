---
name: zoom-lecture-summary
description: Turns Zoom School recordings and VTT transcripts into formal Korean study guides (.pdf/.docx) with standardized scripture formatting and reusable t.jljm.org sharing links. Use when summarizing Zoom class recordings or guest seminars (줌스쿨 강의 정리, 녹화 요약, 요한계시록 강의 정리, VTT 자막 정리), revising an existing lecture summary PDF and short link, or converting English or Korean seminar transcripts into student study notes.
---

# Zoom School Lecture Study Guide

Convert weekly Zoom School recordings or uploaded `.vtt` transcripts (e.g., Revelation Zoom School / guest speaker seminars) into formal Korean study guides (`.pdf`/`.docx`) hosted with a single reusable `t.jljm.org` link for enrolled students.

## 1. Workflow

```
- [ ] 1. Acquire transcript: MCP zoom-recordings(action="list" → action="transcript") first; fallback to uploaded .vtt/.txt
- [ ] 2. Clean long .vtt files with `python3 scripts/lecture_tools.py clean-vtt` to strip timestamps/noise while keeping speaker flow
- [ ] 3. Draft Korean study guide using the mandatory 5-part structure and formal written style (~이다/~했다, zero "강사", 로마서4장7절)
- [ ] 4. Lint draft with `python3 scripts/lecture_tools.py lint-summary draft.md` and fix every flagged violation
- [ ] 5. Export clean .pdf (and .docx if requested), inspect pages for Korean font rendering, upload via create-upload-url + curl
- [ ] 6. Reuse or create t.jljm.org link: list-short-urls first → manage-short-urls (revisions) or create-short-url (new)
```

## 2. Transcript Acquisition Order

1. **Primary (JLJM MCP)**:
   - Call `zoom-recordings({ action: "list", from, to })` using KST `YYYY-MM-DD` dates to locate the session and confirm `meetingId`, topic, and duration.
   - Call `zoom-recordings({ action: "transcript", meetingId })` (or pass `downloadUrl` from the list response) to fetch clean parsed transcript text directly server-side — zero manual `.vtt` download required.
2. **Fallback (Uploaded file)**:
   - If the session has no Zoom cloud audio transcript, ran on an external Zoom host, or the user already attached a `.vtt`/`.txt`/`.docx` file in `/mnt/user-data/uploads/`, read it locally and run:
     ```bash
     python3 scripts/lecture_tools.py clean-vtt /mnt/user-data/uploads/lecture.vtt -o /tmp/clean_transcript.txt
     ```

## 3. Non-Negotiable Korean Style Contract

Every study-guide draft must satisfy all four rules (see [references/style-and-templates.md](references/style-and-templates.md) for concrete before/after rewrites and the full 66-book Bible table):

1. **Formal written voice (`문어체` / `해라체`)**: End every body sentence in **`~이다`, `~했다`, `~한다`, `~해야 한다`, `~된다`**. Never mix polite conversational endings (`~습니다`, `~해요`, `~하셨습니다`) inside the study-guide body.
2. **Zero `"강사"` meta-label**: Never write `"강사는 ~라고 설명했다"`, `"강사가 강조한 바와 같이"`, `"화자는 ~"`, or `"설교자는 ~"`. State the biblical and theological content directly in clean declarative prose. Record the speaker's name once in the header metadata only (e.g., `강의: 찰리 샴프 (Charlie Shamp)`).
3. **Compact Korean Bible references (`로마서4장7절`)**: Format every scripture citation in **개역개정 Korean book name + chapter + verse with zero spaces inside the reference**:
   - Single verse: `로마서4장7절`, `이사야61장1절`
   - Range: `요한계시록6장1-8절`, `마태복음5장3-12절`
   - Whole chapter: `요한계시록6장`
   - Convert English transcript citations (`Rev 6:7`, `Rom 4:7`) via the 66-book table in [references/style-and-templates.md](references/style-and-templates.md). Flag ambiguous STT verse numbers as `[확인 필요]` rather than guessing.
4. **Faithful full-session coverage**: Synthesize the entire lecture (including later sections and Q&A) without inventing external theology not taught in the session.

## 4. Required 5-Part Study-Guide Structure

Use this exact top-level structure for every lecture guide:

```markdown
# [과정명] [회차/본문] 강의 정리

- **일시:** YYYY년 M월 D일 (요일)
- **강의:** [강사명]
- **핵심 본문:** [예: 요한계시록6장1-17절, 요한계시록7장1-17절]

## 1. 핵심 요약
- [핵심 통찰 1 — ~이다/~한다 종결]
- [핵심 통찰 2]
- [핵심 통찰 3]

## 2. 본문 및 주제별 상세 정리
### 2-1. [주제/소단원 제목] ([관련 성경구절 예: 요한계시록6장1-8절])
[명확하고 밀도 있는 문어체 정리. "강사" 메타 표현 금지.]

## 3. 인용 성경 구절 모음
- **로마서4장7절** — [강의 내 인용 맥락 요약]
- **요한계시록6장2절** — [강의 내 인용 맥락 요약]

## 4. 묵상 및 적용 포인트
1. [수강생 적용 및 기도 포인트 — ~해야 한다/~이다 종결]
```

Run the bundled linter on the Markdown draft before building the PDF/DOCX:

```bash
python3 scripts/lecture_tools.py lint-summary /tmp/summary.md
```

Fix every flagged polite ending, `"강사"` meta-label, or spaced scripture citation until the linter exits `0`.

## 5. PDF/DOCX Export & Reusable `t.jljm.org` Link

1. **Generate downloadable file(s)**:
   - Export a clean A4 **`.pdf`** (and **`.docx`** if the user requests an editable copy for Google Docs or Hancom Docs) using `Noto Sans KR` / `Malgun Gothic`, `#1A1510` body ink, `#B8985A` subtle section rules, comfortable margins, and page numbers.
   - Use an ASCII filename when uploading (e.g., `revelation-ch6-7-summary.pdf`).
   - Verify the rendered PDF has zero missing Hangul boxes (`□□□`) and clean page breaks.
2. **Host & shorten without link sprawl**:
   - Upload the `.pdf` via `create-upload-url({ mimeType: "application/pdf", filename })` + silent `curl` (fallback: `upload-image({ allowPdf: true })`, or use the user's Google Drive link if they host on Drive).
   - **Always check for an existing link first**: call `list-short-urls({ mode: "all", search: "<과정명 또는 회차 키워드>" })`.
     - **Revision of an existing summary**: call `manage-short-urls({ shortenedUrlId, destinationUrl: newPdfUrl })` so students keep using the **exact same `t.jljm.org/<code>` URL** (never mint throwaway duplicate links).
     - **New lecture summary**: call `create-short-url({ url: pdfUrl, medium: "kakaotalk", note: "<과정명 회차 강의정리>" })` (use `medium: "sms"` if the user specifies SMS distribution).
3. **Distribution scope**: Include a one-line reminder that Zoom School study guides are shared **only with enrolled students** (class KakaoTalk room / enrolled SMS book).

## 6. Pre-Delivery Verification Checklist

1. `python3 scripts/lecture_tools.py lint-summary` exited `0` (zero `~습니다`/`~해요`, zero `"강사"` meta-labels, all Bible citations formatted `로마서4장7절`).
2. Full lecture covered accurately; uncertain STT verse numbers or names flagged transparently.
3. `.pdf` (and optional `.docx`) renders Korean text cleanly with readable mobile/print typography.
4. `t.jljm.org` short URL updated in place via `manage-short-urls` (for revisions) or created once via `create-short-url` (for new lectures).

## 7. Reference (One Level Deep)

- **Style rewrites, 66-book Korean Bible table & PDF/DOCX layout specs**: Read [references/style-and-templates.md](references/style-and-templates.md) before translating English scripture names, rewriting spoken transcripts into `~이다` prose, or styling the exported document.
