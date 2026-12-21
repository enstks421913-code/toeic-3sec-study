# 아침 10분 영단어 마라톤 · 1기

**하루 40개 × 15일 = 600단어** — 전날 토익 영단어 40개를 받고, 다음 날 아침 눈 뜨면 바로 40문항 3초컷 시험으로 확인하고, 출석 체크로 작심삼일을 끊는 토익 영단어 습관 마라톤 사이트입니다.

학생용 랜딩·자료실(`index.html`) + 3초컷 함정 모의고사(`quiz.html`, `/quiz`) + `@toeic.real.pick` 전자책 랜딩(`real.html`, `/real`) + `@toeic.grammar.pick` 전자책 랜딩(`grammar.html`, `/grammar`) + 운영 콘솔(`admin.html`, `/admin`) + Flask 백엔드(`app.py`) + 15일 단어 시드(`seed_days.py`)로 이루어져 있습니다.

## 구성 파일

| 파일 | 역할 |
|---|---|
| `index.html` | 학생용 랜딩(1기 선착순 모집 · 마감 임박 / 혼자 영단어, 맨날 작심삼일? / 아침 10분 영단어 마라톤 / 하루 40개 × 15일 = 600단어 로드맵 / 3단계 / 강력추천 / 15일 600단어 커리큘럼 / 신청 폼 / 1:1 문의) + 자료실(Day 1–15 선택, **전날 단어장 40개 보기**, **다음 날 아침 시험 40문항 3초컷 테스트**, **출석 도장 체크**, 단어장 `.md` 내려받기) + 계정별 색감 테마 전환 |
| `seed_days.py` | Day 1–15 시드 — 15일 × 40단어 = **600개 토익 빈출 영단어**(영단어·품사·뜻), 하루 40문항 객관식(영어→뜻 / 뜻→영어 번갈아 출제 + 3초컷 한 줄 + 해설), 오늘의 단어장 `.md`, 한 줄 과제 |
| `app.py` | Flask 백엔드 (API + 페이지 서빙, `/fonts/` 정적 글꼴 서빙, v1/v2→v3 마이그레이션, v3 자동 보완 머지 포함) |
| `admin.html` | 운영 콘솔 — Day 1–15 자료 업로드·공개/잠금 관리, 신청자 관리, 과제·출석 현황, 1:1 질문·건의함 |
| `quiz.html` | 3초컷 함정 모의고사 (`GET /quiz`, `GET /quiz.html`) — Part 5 함정 3문항 + 해설 + 결과 화면. `?source=pick` / `?source=moigosa` 계정별 색감 자동 전환. 결과 화면 CTA는 `/?source=…` 아침 10분 영단어 마라톤 신청으로 연결 |
| `real.html` | `@toeic.real.pick` 전용 랜딩 & 《토익 LC/RC 3초컷 실전 바이블》 판매 페이지 (`GET /real`) |
| `grammar.html` | `@toeic.grammar.pick` 전용 랜딩 & 《토익 파트 5 800·900 3초컷 문법 바이블》 판매 페이지 (`GET /grammar`, 111쪽 14-DAY · 공식 42 · 실전 112문항 · 빨간펜 해설 112 · 런칭 특가 17,900원 · 코발트 블루/네이비/크림/형광펜 노랑) |
| `grammar_assets/` | `/grammar` 샘플 미리보기 6장(`grammar_preview_01~06.jpg`, 909×1287) — `GET /grammar/preview/<filename>` |
| `fonts/pretendard/` | 자체 호스팅 Pretendard v1.3.9 가변 폰트(다이내믹 서브셋 woff2 92개 + `pretendardvariable-dynamic-subset.css`, OFL). 외부 CDN 요청 없이 `GET /fonts/pretendard/...`로 서빙 |
| `data/store.json` | v3 학습 자료·신청자·문의 데이터 (Day 1–15, 600단어, 600문항, **Day 1 무료 맛보기 공개 · Day 2~15는 `locked: true`**, 0명 신청·0건 문의로 출고) |
| `test_api.py` | 엔드포인트·콘텐츠·마이그레이션·DB 어댑터 자동 테스트 (임시 `DATA_DIR` 사용, 실제 데이터 미변경) |
| `verify_ui.py` | Playwright UI 검증 스크립트 (로컬 `--serve` 자체 서버 또는 `--mode live`로 라이브 검증) |
| `requirements.txt` | 프로덕션 배포 의존성 (`Flask>=3.0`, `gunicorn>=21.2`, `psycopg[binary]>=3.1`) |
| `Procfile` | Procfile 기반 호스팅용 시작 명령 (`web: gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 app:app`) |
| `render.yaml` | Render Blueprint (무료 웹 서비스, `plan: free`, `ADMIN_PIN`, `DATABASE_URL`(선택), 헬스체크 `/api/load`, 싱가포르 리전) |

## 브랜딩 & 카피 (스토리 이미지와 1:1)

- 배지: `1기 선착순 모집 · 마감 임박`
- 후크: `혼자 영단어, 맨날 작심삼일?`
- 타이틀: `아침 10분 영단어 마라톤`
- 숫자: `하루 40개 × 15일 = 600단어` — 로드맵 `Day 1: 40 → Day 5: 200 → Day 10: 400 → Day 15: 600`
- 3단계: ① 전날 토익 영단어 40개 제공 ② 다음 날 아침 눈 뜨면 바로 시험 ③ 출석 체크로 작심삼일 컷
- 강력추천: `혼자 영단어 습관 안 잡히는 분` / `단어장 초반만 외우고 방치하는 분`
- CTA: `선착순 마감 전에 1기 자리 잡기 ↓`
- 팔레트(`@toeic.voca.pick`): 크림 아이보리 `#FAF2E1` → 스카이 블루 `#E8F1F9`, 웜 골드 `#B07A3A`, 딥 네이비 `#1A2332` (계정별 `pick` / `moigosa` / `other` 테마 + 다크 모드 유지)
- 예시 이름은 `홍길동`, 개인정보 0건.

## 커리큘럼 (15일 × 40단어 = 600단어 / 600문항)

- **공개 정책 — Day 1 무료 맛보기 공개 · Day 2~15는 1기 참여자 전용 순차 오픈**: 시드 기본값은 Day 1만 `locked: false`, Day 2~15는 `locked: true`입니다. 잠긴 Day는 내용(40단어·40문항·단어장)을 서버에 보관하되 공개 API에서 단어·시험·단어장을 숨기고(`has_content: true`, `locked: true`, `unlocked: false`), 첨부 다운로드·한 줄 과제 제출은 403 `locked`로 막습니다. 학생 화면에는 Day 칩·커리큘럼에 `잠금` 표시가 뜹니다. 운영 콘솔의 공개/잠금 전환(`POST /api/days/<n>/lock`)으로 언제든 열 수 있습니다.
- **Day 1–15 콘텐츠**: 하루 40개 토익 빈출 영단어 (`words[{en, pos, ko}]`).
- **주제 15일**: 회사·조직·인사 / 일정·회의·업무 / 사무·시설·환경 / 재무·회계·예산 / 마케팅·광고·판매 / 고객 서비스·클레임 / 무역·물류·배송 / 제조·생산·품질 / 계약·법률·규정 / 구매·주문·결제 / 출장·여행·호텔·교통 / 부동산·건설·설비 / 기술·IT·연구개발 / 건강·안전·교육 / 실전 빈출 종합.
- **3단계 학습 흐름 (각 Day 화면)**:
  1. **[전날 단어장 40개 보기]** — 40개 단어 카드(영단어·품사·뜻) 펼치기 + 오늘의 단어장 `.md` 내려받기 (`GET /api/days/<n>/attachment`).
  2. **[다음 날 아침 시험]** — 3초컷 객관식 40문항. 짝수 문항은 영어→뜻, 홀수 문항은 뜻→영어. 보기를 누르면 바로 채점되고 3초컷 한 줄 + 해설이 열리며, 마지막에 `X / 40` 결과와 틀린 단어 목록을 보여줍니다. 진행 상태는 `localStorage`(`toeic:test:d{n}`)에 저장됩니다.
  3. **[출석 도장 체크]** — 한 줄 과제 제출 → `localStorage`(`toeic:assign:d{n}`) 즉시 출석 도장 + `POST /api/days/<n>/assignment` 서버 동기화. 15일 출석 현황(`X / 15일`)이 쌓입니다.
- **주차(구간)**: Day 1–5 = WEEK 1 (40 → 200단어), Day 6–10 = WEEK 2 (200 → 400단어), Day 11–15 = WEEK 3 (400 → 600단어).
- **1기 모집**: 스터디 단독 **19,900원** / 69쪽 함정 노트(PDF) 포함 패키지 **24,900원**.
- **입금 안내**: 계좌번호를 페이지에 노출하지 않고 카카오톡 채널 1:1 채팅(`https://pf.kakao.com/_FxgJDX/chat`)으로만 안내합니다.
- **1기 오픈채팅방 (출석 인증 · 분위기방)**: [`https://open.kakao.com/o/sB0KSe2i`](https://open.kakao.com/o/sB0KSe2i) — `Day N 완료!` 한 줄로 출석 인증. `app.py`의 `OPEN_CHAT_URL`/`OPEN_CHAT_LABEL`이 `SEED["program"]`의 `open_chat_url`·`open_chat_label`로 들어갑니다.

## 실행 (standalone)

```bash
cd projects/toeic-study
python3 app.py            # http://127.0.0.1:5000  /  모의고사: /quiz  /  전자책: /real · /grammar  /  운영 콘솔: /admin
# 포트 변경: PORT=8080 python3 app.py
# 호스트 공개: HOST=0.0.0.0 PORT=8080 python3 app.py
```

### 검증

```bash
cd projects/toeic-study
python3 test_api.py       # API·콘텐츠·마이그레이션·DB 어댑터 자동 테스트
# Playwright UI (로컬 자체 서버):
LD_LIBRARY_PATH=/workspace/.local/chromelibs/usr/lib/x86_64-linux-gnu \
  python3 verify_ui.py --serve --base-url http://127.0.0.1:5055 --shots-dir ../../downloads/toeic-study-marathon-2026-12-21 --mode local
# 라이브 확인:
LD_LIBRARY_PATH=/workspace/.local/chromelibs/usr/lib/x86_64-linux-gnu \
  python3 verify_ui.py --base-url https://toeic-3sec-study.onrender.com --shots-dir ../../downloads/toeic-study-marathon-live-2026-12-21 --mode live
# /real 판매 페이지(97쪽 14-DAY 확장판 · 런칭 특가 19,900원) 전용 확인:
LD_LIBRARY_PATH=/workspace/.local/chromelibs/usr/lib/x86_64-linux-gnu \
  python3 verify_real_page.py --base-url https://toeic-3sec-study.onrender.com --shots-dir ../../downloads/toeic-real-19900-live --mode live
# /grammar 판매 페이지(111쪽 14-DAY · 런칭 특가 17,900원) 전용 확인 (로컬 자체 서버):
LD_LIBRARY_PATH=/workspace/.local/chromelibs/usr/lib/x86_64-linux-gnu \
  python3 verify_grammar_page.py --base-url http://127.0.0.1:5088 --shots-dir ../../downloads/toeic-grammar-17900-local --serve
# /grammar 라이브 확인:
LD_LIBRARY_PATH=/workspace/.local/chromelibs/usr/lib/x86_64-linux-gnu \
  python3 verify_grammar_page.py --base-url https://toeic-3sec-study.onrender.com --shots-dir ../../downloads/toeic-grammar-17900-live --mode live
```

### 환경 변수

| 변수 | 설명 |
|---|---|
| `DATA_DIR` | `store.json`을 둘 데이터 폴더. 미설정 시 `app.py` 옆 `data/`. |
| `STORE_PATH` | 외부 클라우드/영구 디스크용 저장 위치. `DATA_DIR`보다 우선합니다. |
| `DATABASE_URL` | (선택) PostgreSQL 연결 문자열. 설정하면 로컬 `store.json` 대신 단일 KV 테이블 `toeic_study_store`(`id TEXT PRIMARY KEY, payload JSONB, updated_at TIMESTAMPTZ`)에 전체 store JSON을 저장합니다. `SELECT ... FOR UPDATE` + upsert로 원자적이며 테이블은 첫 요청 때 자동 생성됩니다. |
| `ADMIN_PIN` | 관리자 PIN. 설정하면 모든 관리자 API에 `X-Admin-Pin: <PIN>` 헤더가 필요합니다. |
| `REQUIRE_ADMIN_PIN` | `1`이면 `ADMIN_PIN` 미설정 시 관리자 API를 503(`admin_pin_not_configured`)으로 차단(fail-closed). 미설정 시 gunicorn·Render 등 공개 호스팅에서 자동 fail-closed. |
| `PORT` / `HOST` | standalone 서버 바인딩 (기본 `127.0.0.1:5000`). |

### 헬스체크 & 관리자 보안

- `GET /healthz` → `200 OK` `{"ok": true, "status": "ok"}` (인증 불필요, store를 읽지 않음). Render `healthCheckPath`는 `/api/load`.
- 공개 호스팅에서 `ADMIN_PIN`이 없으면 `/api/admin/*`, `POST /api/days`, `POST /api/days/<n>/lock`, `DELETE /api/days/<n>`, `/api/applicants*`, `/api/inquiries*`는 `503 admin_pin_not_configured`로 잠깁니다. 학생용 페이지·`/api/load`·과제 제출·신청·문의 접수는 정상 동작합니다.

## 배포 (Render / Railway)

`projects/toeic-study/` 폴더가 그대로 배포 단위이자 GitHub 저장소 `toeic-3sec-study`의 `main` 브랜치입니다. 라이브: `https://toeic-3sec-study.onrender.com/` (Render Free, $0).

- Render 서비스는 Public Git Repository로 연결되어 있어 **git push 후 Render 대시보드에서 Manual Deploy → Deploy latest commit**으로 무료 재배포합니다(요금제·카드 변경 없음).
- 무료 플랜은 파일 시스템이 임시(ephemeral)이므로 변경분 보존이 필요하면 `DATABASE_URL`에 무료 Supabase/Neon PostgreSQL 연결 문자열을 넣습니다.

## 마이그레이션 (v2 → v3)

이전 「2주 토익 RC 3초컷 함정 챌린지」(v1/v2, 14일 × 10문항) store가 첫 읽기 때 발견되면 새 「아침 10분 영단어 마라톤」(v3)으로 자동 업그레이드됩니다. `days` 전체가 Day 1–15 단어 시드로 교체되고 `program` 문구·`version`이 3으로 갱신되며, 신청자(`applicants`)·과제 제출(`assignments`)·1:1 문의(`inquiries`)는 보존됩니다.

v3 store에서 Day가 비어 있으면(문항·단어 없음) `_merge_seed_content_unlocked`가 시드로 보완합니다. 운영자가 수정한 Day(`quiz`와 `words` 존재)는 유지하고, `DELETE /api/days/<n>`로 비운 Day(`cleared: true`)는 다시 채우지 않으며, 기존 잠금 상태(`locked`)는 보존합니다.

**잠금 정책 일회성 업그레이드 (`lock_policy: "day1_free"`)**: 새 `SEED`에는 `program.open_days_label = "Day 1 무료 맛보기 공개 · Day 2~15는 1기 참여자 전용 순차 오픈"`과 `program.lock_policy = "day1_free"`가 들어 있습니다. 이전 v3 store(전 Day 공개, `lock_policy` 없음)를 처음 읽을 때 `program`을 교체하면서 Day 2~15를 한 번만 `locked: true`로 잠급니다. 이후 운영자가 연 Day는 `program.lock_policy`가 이미 저장되어 있어 다시 잠기지 않습니다.

## API 요약

| 메서드 · 경로 | 설명 |
|---|---|
| `GET /` `/quiz` `/real` `/grammar` `/admin` | 학생 페이지 / 3초컷 모의고사 / @toeic.real.pick 전자책 랜딩 / @toeic.grammar.pick 전자책 랜딩 / 운영 콘솔 |
| `GET /healthz` | 헬스체크 |
| `GET /api/load` | 공개 데이터 (program + Day 1–15 words·quiz·note·attachment 메타, 신청자·문의·과제 비노출) |
| `GET /api/days` · `GET /api/days/<1..15>` | Day 목록 / 단일 Day |
| `GET /api/days/<n>/attachment` | 오늘의 단어장 `.md` 다운로드 |
| `POST /api/days/<n>/assignment` | 한 줄 과제 제출 → 출석 도장 |
| `POST /api/apply` | 1기 신청 접수 (`name`, `contact`, `target_score`, `source_channel`, `consent`) |
| `POST /api/inquiries` | 1:1 질문·개선 건의·자료 요청 접수 |
| `GET /api/admin/days` · `POST /api/days` · `POST /api/days/<n>/lock` · `DELETE /api/days/<n>` | (관리자) Day 관리 — `POST /api/days`는 `words`를 보내지 않으면 기존 40단어를 보존 |
| `GET /api/applicants` · `POST /api/applicants/<id>/status` | (관리자) 신청자 관리 |
| `GET /api/admin/assignments` | (관리자) 과제·출석 현황 |
| `GET /api/inquiries` · `POST /api/inquiries/<id>/status` | (관리자) 1:1 문의 관리 |
