# 2주 토익 RC 3초컷 함정 챌린지 · 1기

학생용 랜딩·자료실(`index.html`) + 3초컷 함정 모의고사(`quiz.html`, `/quiz`) + 운영 콘솔(`admin.html`) + Flask 백엔드(`app.py`)로 이루어진 2주 토익 RC 함정 스터디 플랫폼입니다.

## 구성 파일

| 파일 | 역할 |
|---|---|
| `index.html` | 학생용 랜딩(모집·160문항 커리큘럼·신청 폼) + 자료실(Day 1–14 인터랙티브 퀴즈, 오전 8시 워밍업 3 + 실전 드릴 7, 빨간펜 해설, 오늘의 짝꿍 노트 `.md` 다운로드, 데일리 한 줄 과제 & 출석 도장) + 1:1 질문 · 개선점 보내기(질문/개선 건의/자료 요청 접수 폼) + 계정별 색감 테마 전환 |
| `admin.html` | 운영 콘솔 — 탭 1 자료 업로드 & 관리(문항 추가/삭제, 워밍업/드릴 구분, 데일리 과제 질문), 탭 2 신청자 & 수강생 관리, 탭 3 과제 · 출석 현황, 탭 4 1:1 질문 · 건의함(미답변 배지·구분/상태 필터·답변 메모) |
| `quiz.html` | 3초컷 함정 모의고사 (`GET /quiz`, `GET /quiz.html`) — Part 5 함정 3문항 + 빨간펜 해설 + 결과 화면. `?source=pick` / `?source=moigosa` 로 계정별 색감 자동 전환(`localStorage` `toeic:theme:source` 공유). 결과 화면의 스터디 신청 CTA는 같은 도메인 `/?source=pick`·`/?source=moigosa` 로 연결(기존 `@toeic.voca.pick` 얼리버드 전자책 링크는 보조 버튼으로 유지) |
| `app.py` | Flask 백엔드 (API + 페이지 서빙, `/fonts/` 정적 글꼴 서빙, v1→v2 시드 마이그레이션, 기존 v2 store의 Day 4–14 자동 보완 머지 포함) |
| `fonts/pretendard/` | 자체 호스팅 Pretendard v1.3.9 가변 폰트(다이내믹 서브셋 woff2 92개 + `pretendardvariable-dynamic-subset.css`, OFL 라이선스 포함). 외부 CDN 요청 없이 `GET /fonts/pretendard/...`로 서빙 |
| `seed_days.py` | Day 4–14 시드 콘텐츠 (평일 9일 각 10문항 + 주말 모의고사 2일 각 20문항, 짝꿍 노트 5쌍, 과제 질문) |
| `data/store.json` | v2 학습 자료·신청자·문의 데이터 (Day 1–14 전 차수 160문항: 평일 12일 각 10문항 = 워밍업 3 + 드릴 7, Day 7·14 누적 모의고사 20문항, 14일 모두 짝꿍 노트·과제 질문 / Day 4–14는 잠금 상태 미리보기 / `inquiries` 빈 배열) |
| `test_api.py` | 엔드포인트·정적 자동 테스트 (임시 `DATA_DIR` 사용, 실제 데이터 미변경) |
| `requirements.txt` | 프로덕션 배포 의존성 (`Flask>=3.0`, `gunicorn>=21.2`, `psycopg[binary]>=3.1`) |
| `Procfile` | Railway·Heroku 등 Procfile 기반 호스팅용 시작 명령 (`web: gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 app:app`) |
| `render.yaml` | Render Blueprint (무료 웹 서비스 `toeic-rc-study`, 저장소 루트가 곧 이 폴더, `ADMIN_PIN`, `DATABASE_URL`(선택), 헬스체크 `/api/load`, 싱가포르 리전) |

## 커리큘럼 (총 160문항)

- **평일 12일(Day 1–6, 8–13) × 10문항** — 오전 8시 3초컷 워밍업 3문항(`section: "warmup"`) + 실전 드릴 7문항(`section: "drill"`), 전 문항 빨간펜 해설
- **오늘의 짝꿍 노트** — 하루 3–5쌍의 헷갈리는 어휘·문법 정리, `.md`로 내려받기 (14일 모두 5쌍)
- **데일리 한 줄 과제 & 출석 도장** — Day별 교사 질문(`assignment_prompt`)에 한 줄 제출 → `localStorage`(`toeic:assign:d{n}`) 즉시 출석 도장 + `POST /api/days/<n>/assignment`로 서버 동기화(오프라인 시 로컬 유지)
- **주간 누적 모의고사** — Day 7 `1주차 누적 모의고사 (20문항)`, Day 14 `파이널 누적 모의고사 (20문항)` — 각 20문항 + 총복습 노트 + 과제 (2일 × 20문항 = 40문항)
- **합계** — 12일 × 10문항(120문항) + 모의고사 2일 × 20문항(40문항) = **160문항**. Day 1–3은 무료 맛보기로 공개, Day 4–14는 전 차수 콘텐츠가 미리 채워진 잠금 상태(운영 콘솔에서 순차 공개)
- **1기 얼리버드 모집 중** — 스터디 단독 **19,900원** / 69쪽 함정 노트(PDF) 포함 패키지 **24,900원**
- **입금 안내** — 계좌번호를 페이지에 노출하지 않고, 카카오톡 채널 1:1 채팅(`https://pf.kakao.com/_FxgJDX/chat`)으로만 안내합니다. 신청 완료 화면과 신청 섹션에 카톡 채널 1:1 버튼이 있습니다.
- **1기 오픈채팅방 (출석 인증 · 분위기방)** — 카카오톡 오픈채팅방 [`https://open.kakao.com/o/sB0KSe2i`](https://open.kakao.com/o/sB0KSe2i)을 자료실 출석 현황 바, 신청 섹션, 신청 완료 화면, 운영 콘솔 사이드바의 **`💬 1기 오픈채팅방 (출석 인증 · 분위기방)`** 버튼(새 창 + `noopener`)으로 연결합니다. 한 줄 과제 제출 후 오픈채팅방에 `Day N 완료!` 한 줄을 남기면 출석 인증이 됩니다. `app.py`의 `OPEN_CHAT_URL`/`OPEN_CHAT_LABEL`이 `SEED["program"]`의 `open_chat_url`·`open_chat_label`로 들어가고(`data/store.json`·`GET /api/load`에도 노출), 기존 v2 store는 첫 읽기 때 `program` 자동 갱신으로 함께 채워집니다. 입금 안내는 기존처럼 카톡 채널 1:1에서만 받습니다.

## 실행 (standalone)

```bash
cd projects/toeic-study
python3 app.py            # http://127.0.0.1:5000  /  모의고사: http://127.0.0.1:5000/quiz  /  운영 콘솔: http://127.0.0.1:5000/admin
# 포트 변경: PORT=8080 python3 app.py
# 호스트 공개: HOST=0.0.0.0 PORT=8080 python3 app.py
```

### `/quiz` 페이지 (3초컷 함정 모의고사)

- `GET /quiz` (별칭 `/quiz.html`)가 `quiz.html`을 그대로 서빙합니다. 서버 렌더링 없이 클라이언트에서 동작합니다.
- `?source=pick` / `?source=toeic_voca_pick` / `?source=@toeic.voca.pick` → 크림·골드 `pick` 테마, `?source=moigosa` / `?source=voca_moigosa` / `?source=@voca.moigosa` → 시험지 미색 `moigosa` 테마. `?source=`가 없으면 `localStorage`의 `toeic:theme:source`를 따르고, 둘 다 없으면 `pick`이 기본입니다. 테마 칩으로 바꾸면 `toeic:theme:source`에 저장되어 `/quiz`와 `/`(학생 페이지)가 같은 색감을 유지합니다.
- 결과 화면의 **스터디 신청 CTA**는 현재 테마에 맞춰 `/?source=pick` 또는 `/?source=moigosa`로 이동해 학생 페이지의 신청 폼·유입 계정 칩까지 그대로 이어집니다.

### 환경 변수

| 변수 | 설명 |
|---|---|
| `DATA_DIR` | `store.json`을 둘 데이터 폴더. 미설정 시 `app.py` 옆 `data/`. (Pickle 미니앱 호스팅은 이 값을 자동으로 넘겨줍니다.) |
| `STORE_PATH` | 외부 클라우드/영구 디스크용 저장 위치. `DATA_DIR`보다 우선합니다. `.../store.json`처럼 `.json` 파일 경로를 주면 그 파일에, 디렉터리 경로(예: Render 디스크 마운트 `/var/data`)를 주면 그 안의 `store.json`에 저장합니다. 잠금·임시 파일도 같은 폴더에 만듭니다. |
| `DATABASE_URL` | (선택) PostgreSQL 연결 문자열. 설정하면 로컬 `store.json` 대신 **PostgreSQL 단일 KV 테이블** `toeic_study_store`(`id TEXT PRIMARY KEY, payload JSONB, updated_at TIMESTAMPTZ`, 행 id `store`)에 전체 store JSON을 저장합니다. 읽기는 `SELECT ... FOR UPDATE` 잠금 안에서, 쓰기는 `INSERT ... ON CONFLICT (id) DO UPDATE` upsert로 한 트랜잭션에서 처리해 원자적입니다. 테이블은 첫 요청 때 자동 생성되며(`CREATE TABLE IF NOT EXISTS`), v1→v2 마이그레이션과 Day 4–14 자동 보완 머지도 DB 저장소에서 동일하게 동작합니다. **미설정 시 기존 `STORE_PATH`/`DATA_DIR`/`./data` 파일 저장 방식이 100% 그대로 유지**됩니다(Pickle 미니앱·로컬 실행 호환). |
| `ADMIN_PIN` | 관리자 PIN. 설정하면 모든 관리자 API에 `X-Admin-Pin: <PIN>` 헤더가 필요합니다(상수 시간 비교, 앞뒤 공백 무시). 공개 배포 시 **반드시** 설정하세요. 4자리 숫자보다 길고 추측하기 어려운 값(6자리 이상 또는 영문·숫자 조합)을 권장합니다. |
| `REQUIRE_ADMIN_PIN` | 선택. `1`이면 `ADMIN_PIN` 미설정 시 관리자 API를 503(`admin_pin_not_configured`)으로 차단(fail-closed)합니다. `0`이면 차단 해제(로컬 개발용). 미설정 시 gunicorn(Procfile) 또는 Render·Railway·Heroku·Fly·Cloud Run 환경변수가 감지되면 자동으로 fail-closed, Pickle 미니앱 호스팅·로컬 `python3 app.py`는 기존처럼 PIN 없이 엽니다. |
| `PORT` / `HOST` | standalone 서버 바인딩 (기본 `127.0.0.1:5000`). Render·Railway 등 클라우드는 `PORT`를 자동 주입하며, Procfile/Render는 `gunicorn --bind 0.0.0.0:$PORT ... app:app`으로 실행합니다. |

### 헬스체크

- `GET /healthz` → `200 OK` `{"ok": true, "status": "ok"}` (인증 불필요, store를 읽지 않아 가볍습니다).
- 기존 `GET /api/load`도 항상 200을 반환하므로 Render Blueprint의 `healthCheckPath`는 `/api/load`로 두었습니다. Railway 등 다른 호스팅에서는 `/healthz`를 사용해도 됩니다.

### 관리자 보안 (공개 인터넷 배포 시)

- `ADMIN_PIN`이 설정되어 있으면 `/api/admin/*`, `POST /api/days`, `POST /api/days/<n>/lock`, `DELETE /api/days/<n>`, `GET /api/applicants`, `POST /api/applicants/<id>/status`, `GET/POST /api/inquiries*`, `GET /api/admin/assignments` 모두 `X-Admin-Pin` 헤더가 없거나 틀리면 `401 pin_required`를 반환합니다. `X-User-Role: owner` 헤더만으로는 우회할 수 없고, `owner`가 아닌 `X-User-Role`은 403입니다.
- 공개 호스팅(gunicorn·Render·Railway·Heroku·Fly·Cloud Run)에서 `ADMIN_PIN`을 빠뜨리면 관리자 API는 데이터를 내주지 않고 `503 admin_pin_not_configured`로 잠깁니다. 이때도 학생용 공개 기능(`/`, `/admin` 페이지 셸, `/api/load`, `/api/days`, 과제 제출, 신청, 문의 접수, `/healthz`)은 정상 동작합니다.
- `admin.html`은 데이터가 없는 정적 셸이며, 모든 데이터는 위 관리자 API로만 받습니다. PIN이 틀리면 콘솔은 PIN 입력 게이트를 띄우고 데이터를 표시하지 않습니다. PIN은 탭을 닫으면 지워지는 `sessionStorage`에만 보관합니다.
- PIN은 평문 HTTP로 보내지 마세요. Render·Railway가 기본 제공하는 HTTPS 주소를 사용하세요.

## 배포 (Render / Railway)

`projects/toeic-study/` 폴더가 그대로 배포 단위이자 GitHub 저장소 루트입니다. `requirements.txt`, `Procfile`, `render.yaml`이 폴더 최상위에 있습니다.

### Render (Blueprint, 무료 티어)

1. 이 프로젝트를 GitHub 등 Git 저장소에 올립니다(저장소 루트 = 이 폴더).
2. Render 대시보드 → **New → Blueprint** → 저장소 선택 → Blueprint 파일 경로는 저장소 루트의 `render.yaml`을 그대로 씁니다.
3. 승인 화면에서 `ADMIN_PIN` 값을 입력합니다(`sync: false`라서 파일에는 저장되지 않음). `DATABASE_URL`도 `sync: false` 항목으로 준비되어 있으니 무료 DB를 쓸 때 연결 문자열을 입력합니다(나중에 대시보드에서도 추가 가능). `render.yaml`의 `buildCommand: pip install -r requirements.txt`, `startCommand: gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 app:app`, `healthCheckPath: /api/load`로 서비스 `toeic-rc-study`가 생성됩니다.
4. 배포 후 `https://<서비스>.onrender.com/` (학생용), `/quiz?source=pick`, `/quiz?source=moigosa`, `/admin` (운영 콘솔, `ADMIN_PIN` 입력), `/healthz` (헬스체크)를 확인합니다.

> ⚠️ **Render 무료(Free) 티어는 파일 시스템이 임시(ephemeral)입니다.** 15분 유휴 시 스핀다운되고, 재배포·재시작·스핀다운 때마다 `store.json` 변경분(신청자·문의·과제 제출)이 저장소 원본 상태로 되돌아갑니다. **서버비 0원으로 데이터를 영구 보존하려면 아래 「Supabase / Neon 무료 DB 연결 (3단계)」대로 `DATABASE_URL`을 입력하세요.** 외부 DB 없이 파일로 보존하려면 유료 인스턴스로 올린 뒤 **Persistent Disk**를 붙이고 환경변수 `STORE_PATH=/var/data`(마운트 경로)를 지정하세요. `render.yaml`의 주석 처리된 `STORE_PATH` 항목과 `disk` 블록을 그대로 사용할 수 있습니다. (유료 플랜에서도 데이터 영구 보존이 필요 없으면 `STORE_PATH` 없이 그대로 동작합니다.)

### Supabase / Neon 무료 DB 연결 (3단계)

Render Free·Railway 등 파일 시스템이 임시인 무료 호스팅에서도 신청자·과제·1:1 문의를 영구 보존하려면 무료 PostgreSQL(Supabase 또는 Neon)을 연결합니다. `DATABASE_URL`만 설정하면 되고, 테이블(`toeic_study_store`)은 첫 요청 때 자동 생성됩니다.

1. **무료 PostgreSQL 프로젝트 만들기** — [Supabase](https://supabase.com)(New project → 무료 플랜) 또는 [Neon](https://neon.tech)(New project → 무료 플랜)에 로그인해 프로젝트를 하나 만듭니다. 리전은 Render 서비스와 가까운 Singapore를 권장합니다.
2. **연결 문자열 복사하기** — Supabase는 프로젝트의 **Connect**(또는 Settings → Database → Connection string → URI), Neon은 대시보드의 **Connect** 버튼에서 PostgreSQL 연결 문자열(`postgresql://...` 또는 Supabase Connection pooling `...pooler.supabase.com:6543...`)을 복사합니다. 비밀번호가 포함된 값이므로 저장소·채팅에 붙여넣지 마세요.
3. **호스팅 환경변수 `DATABASE_URL`에 입력하기** — Render는 서비스 → **Environment → Add Environment Variable**에서 key `DATABASE_URL`, value에 복사한 연결 문자열을 넣습니다(Blueprint로 새로 만들 때는 `render.yaml`의 `DATABASE_URL` 항목이 `sync: false`라서 승인 화면에서 입력). Railway는 **Variables**에서 추가합니다. 저장 후 재배포하면 첫 요청부터 `toeic_study_store` 테이블이 생성되고 모든 변경분이 DB에 저장됩니다.

- 확인: 배포 후 신청/문의를 하나 접수하고 서비스를 재시작하거나 잠시 뒤 다시 접속해도 데이터가 남아 있으면 연결된 것입니다. `/healthz`는 DB를 읽지 않고 200을 반환합니다.
- `DATABASE_URL`을 지우면 기존 `store.json`(`STORE_PATH`/`DATA_DIR`) 방식으로 즉시 돌아갑니다.
- 연결 문자열에는 DB 비밀번호가 들어 있으므로 로그에 출력하지 않으며, 앱은 `DATABASE_URL` 설정 여부만으로 저장소를 고릅니다.

### Railway (Procfile)

1. Railway에서 **New Project → Deploy from GitHub repo**로 저장소를 연결하고, 서비스 설정의 **Root Directory**는 비워 두면 저장소 루트(= 이 폴더)에서 바로 빌드됩니다.
2. Build Command는 `pip install -r requirements.txt`, Start Command는 `Procfile`의 `web: gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 app:app`을 그대로 씁니다(Procfile이 있으면 자동 인식).
3. **Variables**에 `ADMIN_PIN`(필수)을 추가합니다. `PORT`는 Railway가 자동 주입합니다.
4. 데이터를 영구 보존하려면 서비스에 **Volume**을 붙여 마운트 경로(예: `/var/data`)를 만들고 `STORE_PATH=/var/data`를 추가합니다. 볼륨이 없으면 재배포 시 `store.json` 변경분이 사라집니다.
5. Settings → **Networking → Generate Domain**으로 공개 HTTPS 주소를 만든 뒤 `/`, `/admin`, `/healthz`를 확인합니다.

로컬에서 프로덕션과 같은 방식으로 띄워 보려면:

```bash
cd projects/toeic-study
pip install -r requirements.txt
PORT=8000 ADMIN_PIN=246810 STORE_PATH=./data sh -c 'gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 app:app'
```

### v1 → v2 자동 마이그레이션 & Day 4–14 자동 보완 머지

`store.json`의 `version`이 2보다 작으면 첫 읽기 때 시드를 업그레이드합니다. 손대지 않은 v1 시드 Day 1–3은 10문항으로 교체되고, 운영자가 편집한 Day는 그대로 유지되며, 잠긴 Day 4–14는 새 시드의 잠금 상태 콘텐츠로 채워집니다. 신청자(`applicants`)와 과제 제출(`assignments`)은 보존됩니다.

v2 store 중 Day 4–14가 빈 예고 스텁(문항 0개)인 기존 데이터(예: 이전 버전으로 초기화된 미니앱 `store.json`)는 첫 읽기 때 `_merge_seed_content_unlocked`가 누락된 Day를 시드 콘텐츠로 자동 보완합니다. 이때 운영자가 문항을 이미 넣은 Day는 건드리지 않고, `DELETE /api/days/<n>`로 비운 Day(`cleared: true`)는 다시 채우지 않으며, 기존 잠금 상태(`locked`)는 그대로 유지합니다. `program` 문구(총 160문항)도 함께 갱신되고 store `version`은 2를 유지합니다.

## API 요약

| 메서드 · 경로 | 설명 |
|---|---|
| `GET /quiz`, `GET /quiz.html` | 3초컷 함정 모의고사 페이지 (`quiz.html`). `?source=pick`·`?source=moigosa` 테마 전환은 클라이언트 JS에서 처리 |
| `GET /healthz` | 헬스체크. 인증 없이 `200 OK` `{"ok": true, "status": "ok"}` (store를 읽지 않음) |
| `GET /api/load` | 학생 페이지 초기 데이터 (공개 Day 1–14 자료만, 신청자·과제 제출 제외). `program`에 `open_chat_url`(`https://open.kakao.com/o/sB0KSe2i`)·`open_chat_label`(`1기 오픈채팅방 (출석 인증 · 분위기방)`) 포함. 미니앱 호스팅의 `window.initialData`와 호환 |
| `GET /api/days`, `GET /api/days/<n>` | Day 1–14 자료 목록/단건 (잠긴 Day는 문항·짝꿍 노트·과제 질문 숨김) |
| `GET /api/days/<n>/attachment` | 해당 Day 짝꿍 노트(.md) 또는 첨부 파일 다운로드 (잠긴 Day는 403) |
| `POST /api/days/<n>/assignment` | 데일리 한 줄 과제 제출 `{name_or_id?, text}` · 공개 Day만 가능(잠긴 Day 403) · 같은 이름/ID 재제출은 수정(200), 신규는 201 |
| `POST /api/apply` | 신청 저장 `{name, contact, target_score, source_channel?, consent}` · `source_channel`은 `toeic_voca_pick`(@toeic.voca.pick) / `voca_moigosa`(@voca.moigosa) / `other`(기타·지인 추천) · 누락 시 `other`, 그 외 값은 400 · 같은 연락처는 중복 접수 안내 |
| `GET /api/admin/days` | 관리자용 14일 전체 현황 (잠긴 Day 문항 포함) |
| `POST /api/days` | Day 자료 생성/수정 `{day, title, topic, summary, assignment_prompt, locked, quiz[1..30], attachment}` · 각 문항 `{id, section: "warmup"|"drill", trap, stem, options[4], answer, cut, explain}` |
| `POST /api/days/<n>/lock` | 잠금/공개 전환 `{locked: true|false}` |
| `DELETE /api/days/<n>` | 해당 Day 자료 삭제 (미작성 상태로 초기화) |
| `GET /api/applicants` | 신청자 목록(각 행에 `source_channel`·`source_label`) + 통계(총원·접수·입금 확인·승인 완료·전환율 + `by_source` 유입 계정별 신청·결제 확정·전환율) |
| `POST /api/applicants/<id>/status` | 상태 변경 `{status: "pending"|"paid"|"approved"}` (응답 `stats.by_source` 포함) |
| `GET /api/admin/assignments` | 데일리 과제 제출 목록 + 통계(총 제출·오늘 제출·제출 Day 수·Day별 건수) |
| `POST /api/inquiries` | 1:1 문의 접수 `{category: "question"|"feedback"|"request", author?, contact?, message}` · `author` 비우면 `익명`, `message` 5~500자 · `status: "new"`와 `INQ-XXXX` 접수 번호 반환(201) |
| `GET /api/inquiries` | 운영자용 문의 목록(최신순) + 통계(`total`·`new` 미답변·`replied`·`today`·`by_category`) · `?category=`, `?status=` 필터 지원 |
| `POST /api/inquiries/<id>/status` | 문의 상태(`new` ↔ `replied`)와 운영자 답변 메모(`reply_note`, 1000자 이하) 저장 · 응답에 갱신된 통계 포함 |

관리자 라우트(`/api/admin/*`, `POST /api/days`, lock, delete, applicants, `GET /api/inquiries`, `POST /api/inquiries/<id>/status`)는 `X-User-Role` 헤더가 `owner`가 아니면(공유 미니앱의 member 등) 403을 반환하고, `ADMIN_PIN`이 설정되어 있으면 PIN 헤더를 요구합니다. 공개 호스팅(gunicorn/PaaS)에서 `ADMIN_PIN` 없이 뜨면 관리자 라우트는 503 `admin_pin_not_configured`로 차단됩니다(자세한 내용은 위 “관리자 보안” 참고). `POST /api/days/<n>/assignment`와 `POST /api/inquiries`는 학생 제출용 공개 라우트입니다.

### 1:1 질문 · 개선점 접수함 (`inquiries`)

- 학생 페이지 하단 「1:1 질문 · 개선점 보내기」 카드에서 `질문` / `개선 건의` / `자료 요청` 구분과 닉네임(선택, 비우면 익명), 답변 받을 이메일 또는 인스타 아이디(선택), 내용(5~500자)을 보냅니다. 제출 즉시 `INQ-XXXX` 접수 번호와 확인 배지가 카드 안에 표시됩니다.
- 제출 버튼 바로 아래에 기존 카카오톡 채널 1:1 채팅 링크 버튼(`💬 카톡 채널로 1:1 문의`, `https://pf.kakao.com/_FxgJDX/chat`, 새 창 열기)을 함께 두어 웹 질문함과 카톡 채널 둘 다로 문의할 수 있습니다.
- 저장 위치는 `store.json`의 `inquiries` 배열이며, 기존 v2 데이터(신청자·과제·학습 자료)와 그대로 호환됩니다(`inquiries` 키가 없는 기존 store는 읽을 때 빈 배열로 자동 보완).
- **비공개**: 개인 문의이므로 공개 `GET /api/load`(및 `/api/days*`)에는 목록·내용·연락처·접수 번호가 절대 포함되지 않습니다. 운영자 콘솔 탭 4(미답변 건수 배지)와 관리자 API로만 확인합니다.
- 운영자 콘솔 탭 4 「1:1 질문 · 건의함」: 구분 필터(`전체`/`질문`/`개선 건의`/`자료 요청`), 상태 필터(`전체`/`미답변`/`답변 완료`), 문의별 상태 전환 버튼(`미답변` ↔ `답변 완료`)과 답변 메모 입력·저장을 제공합니다.

## 유입 계정 추적 (`source_channel`)

- 신청 폼의 "어느 계정 보고 오셨나요?" 선택(라디오 칩) → `@toeic.voca.pick` / `@voca.moigosa` / `기타 / 지인 추천`
- 저장 값: `toeic_voca_pick`, `voca_moigosa`, `other` (핸들 문자열 `@toeic.voca.pick` 등도 같은 키로 정규화, 알 수 없는 값은 400)
- 관리자 API `stats.by_source` — 채널별 `total`(신청) · `confirmed`(입금 확인+승인 완료 = 결제 확정) · `confirm_rate` · `share`
- 운영 콘솔 탭 2 상단 「유입 계정별 현황」 카드와 신청자 행 배지, CSV의 `유입계정` 열에 표시
- 기존 데이터 중 `source_channel`이 없는 신청자는 `other`(기타)로 집계

## 계정별 색감 테마 (자동 적용 + 수동 전환)

`index.html`은 `html[data-theme]`의 CSS 변수 오버라이드로 계정별 톤을 전환합니다.

| 계정 (`source_channel`) | `data-theme` | 색감 |
|---|---|---|
| `@voca.moigosa` (`voca_moigosa`) | `moigosa` | 수능·모의고사 시험지 미색지 `#F4EFE0` · 미색/아이보리 박스 `#FAF6EB`/`#FFFFFF` · 먹색 `#1F1E1C` 1.5px 시험지 박스 테두리 · 빨간펜 채점 레드 `#B91C1C` |
| `@toeic.voca.pick` (`toeic_voca_pick`) | `pick` (기본) | 크림 아이보리 `#FAF2E1` → 스카이 블루 `#E8F1F9` 파스텔 그라디언트 배경 · 화이트 소프트 카드 · 웜 골드/브론즈 `#B07A3A` 포인트 · 딥 네이비 `#1A2332` 잉크 · 골드 아웃라인 배지/태그 필 · 원형 번호(`1`–`4`) 보기 키 |
| `기타 / 지인 추천` (`other`) | `other` | 깔끔한 뉴트럴(차콜·크림 + 슬레이트 포인트 `#2F3A47`) |

- **URL 쿼리 자동 적용**: `?source=toeic_voca_pick` / `?source=pick`, `?source=voca_moigosa` / `?source=moigosa`, `?source=other`, 핸들 형식(`?source=@toeic.voca.pick`) 허용. 쿼리·저장값이 없을 때는 `pick`이 기본이며, `<head>`의 부트스트랩 스크립트가 첫 페인트 전에 `data-theme`을 적용하고 로드 직후 해당 계정 칩을 자동 선택합니다.
- **수동 전환**: 신청 폼의 계정 칩을 바꾸면 `html.theme-switching` 클래스로 0.38초 색상 크로스페이드 후 전체 톤이 바뀝니다(모션 최소화 설정 시 즉시 전환).
- **기억하기**: 마지막 선택은 `localStorage`의 `toeic:theme:source`에 저장되어 새로고침 후에도 유지됩니다. URL 쿼리가 있으면 URL이 우선합니다.
- 다크 모드(`prefers-color-scheme: dark`)용 3개 테마 변형과 모바일 상태바용 `meta[name="theme-color"]` 동기화가 포함됩니다.
- 계정 톤과 무관하게 유지되는 신호: 초록(`--green`)은 정답, 파랑 계열은 사용하지 않고 각 테마의 포인트 색이 오답·강조를 맡습니다.

## 타이포그래피 (Pretendard 자체 호스팅)

- `index.html` · `quiz.html` · `admin.html` 모두 `<link rel="stylesheet" href="/fonts/pretendard/pretendardvariable-dynamic-subset.css">`로 **Pretendard Variable**(v1.3.9, 45~920 가중치, 다이내믹 서브셋)을 불러옵니다. 외부 CDN·네트워크 요청 0건 원칙 유지.
- 폰트 스택: `'Pretendard Variable', Pretendard, 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif` (기존 Hahmlet 세리프·JetBrains Mono 참조 제거).
- 위계: 히어로·커버·가격 숫자·퀴즈 타이틀·점수 **800~900**(-0.03em 트래킹), 섹션·카드 제목 **800**, 본문 500, 라벨·버튼 600~700. 숫자에는 `font-variant-numeric: tabular-nums` 적용.
- 계정별 색감(`pick` / `moigosa` / `other`)·다크 모드·레이아웃·기능은 그대로 유지되며, 글꼴만 교체해 모바일/PC 모두 선명하게 읽히도록 다듬었습니다.

## 첨부 제한

- 짝꿍 노트(정리 노트): 텍스트 20,000자 이하 → 학생은 `.md` 파일로 내려받음
- 파일 첨부: PDF · TXT · MD · PNG · JPG, 110KB 이하 (Pickle 미니앱 요청 본문 192KB 제한을 고려한 값)
- 한 줄 과제: 300자 이하 / 이름·닉네임: 40자 이하 / 문항: 최대 30개

## 테스트

```bash
cd projects/toeic-study
python3 test_api.py
```

정적 검사(개인정보 마커 0건, 외부 네트워크 호출 0건, `alert/confirm/prompt` 미사용, `홍길동` 플레이스홀더, 계정별 테마 토큰·전환·기본 `pick`·골드 배지/원형 번호 정적 검사, 1:1 문의 폼/콘솔 정적 검사), `/quiz`(3초컷 함정 모의고사) 정적·quickjs 동작 검사(`?source=pick`/`moigosa` 테마 전환·CTA `/?source=...`), API 동작, v1→v2 마이그레이션, 기존 v2 store의 Day 4–14 자동 보완 머지(관리자 편집·삭제 Day 보존 포함), Day 1–14 전 차수 완결성 검사(160문항 = 평일 12일×10 + 모의고사 2일×20, 문항별 해설·정답 알파벳 일치, 14개 짝꿍 노트 5쌍·중복 없음, 플레이스홀더 0건), 1:1 문의 API·권한·비공개 검사, 인라인 JS 테마·문의 폼 동작 검사(quickjs로 URL 쿼리·칩 전환·localStorage·새로고침 복원·문의 제출 시나리오 실행), 실제 서버 기동 스모크 테스트, 프로덕션 배포 패키지 검사(`requirements.txt`/`Procfile`/`render.yaml` 내용·YAML 파싱, `GET /healthz`, 모든 관리자 엔드포인트의 PIN 검증·역할 헤더 우회 불가, 공개 호스팅에서 `ADMIN_PIN` 미설정 시 503 fail-closed와 미니앱 기본 호환 유지, `STORE_PATH` 마운트 디렉터리·명시적 `.json` 파일 경로, `ADMIN_PIN`+`STORE_PATH` 라이브 서버 스모크), `DATABASE_URL` PostgreSQL KV 백엔드 검사(인메모리 가짜 커넥션으로 어댑터 SQL·직렬화 왕복·첫 시드 적재·신청/과제/문의 영속·재시작 복원·트랜잭션 롤백·DB 저장소 v1→v2 마이그레이션 및 Day 4–14 자동 머지·손상 루트 복구·`DATABASE_URL` 미설정 시 `store.json` 폴백까지 검증)까지 포함합니다(총 541개 체크). 타이포그래피 검사(자체 호스팅 Pretendard 링크·폰트 스택, 세리프/모노 참조 제거, 제목 800~900/-0.03em, `GET /fonts/...` 200·경로 이탈 차단), 카카오톡 오픈채팅방 링크 검사(자료실 출석 바·신청 섹션·신청 완료 화면·운영 콘솔 사이드바 버튼, `SEED`/`data/store.json`/`/api/load`의 `open_chat_url`·`open_chat_label`, 기존 v2 store의 `program` 자동 갱신, 카톡 채널 1:1 입금 안내 유지)도 포함됩니다.
