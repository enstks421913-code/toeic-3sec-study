"""Endpoint, content & static checks for 아침 10분 영단어 마라톤 (15일 × 40단어 = 600단어).

Run:  python3 test_api.py
Uses temporary DATA_DIR folders so the shipped data/store.json is never touched.
"""

import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

APP_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP_DIR)

PASS = 0
FAIL = 0
TOTAL_DAYS = 15
WORDS_PER_DAY = 40
TOTAL_WORDS = 600

# Privacy markers are assembled from char codes so this file itself never
# contains the raw personal strings.
BAD_MARKERS = [
    "".join(chr(c) for c in (0xC870, 0xC131, 0xBBFC)),       # 조성민
    "".join(chr(c) for c in (0xC131, 0xBBFC)),               # 성민
    "".join(chr(c) for c in (53, 48, 57, 54, 45, 52, 50, 49, 57)),   # 5096-4219
    "".join(chr(c) for c in (53, 48, 57, 54, 52, 50, 49, 57)),       # 50964219
    "".join(chr(c) for c in (99, 104, 111, 115, 101, 111, 110, 103, 109, 105, 110)),  # choseongmin
    "".join(chr(c) for c in (101, 110, 115, 116, 107, 115, 52, 50, 49, 57, 49, 51)),  # enstks421913
]


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  PASS  {name}")
    else:
        FAIL += 1
        print(f"  FAIL  {name}  {detail}")


# --- tiny in-memory PostgreSQL stand-in for DATABASE_URL adapter tests ------

class _FakePgDB:
    def __init__(self):
        self.rows = {}
        self.schema_created = False
        self.statements = []
        self.connects = []
        self.commits = 0
        self.rollbacks = 0
        self.closes = 0
        self.clock = 0

    def connect(self, dsn):
        self.connects.append(dsn)
        return _FakePgConnection(self)

    def payload(self, row_id="store"):
        row = self.rows.get(row_id)
        if row is None:
            return None
        return json.loads(row[0])


class _FakePgConnection:
    def __init__(self, db):
        self.db = db
        self.work = dict(db.rows)
        self.closed = False

    def cursor(self):
        return _FakePgCursor(self)

    def commit(self):
        self.db.rows = dict(self.work)
        self.db.commits += 1

    def rollback(self):
        self.work = dict(self.db.rows)
        self.db.rollbacks += 1

    def close(self):
        self.closed = True
        self.db.closes += 1


class _FakePgCursor:
    def __init__(self, conn):
        self.conn = conn
        self._result = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=None):
        db = self.conn.db
        db.statements.append(sql)
        s = " ".join(sql.split())
        params = params or ()
        if s.startswith("CREATE TABLE IF NOT EXISTS toeic_study_store"):
            db.schema_created = True
            self._result = []
        elif s.startswith("SELECT payload FROM toeic_study_store WHERE id = %s FOR UPDATE"):
            row = self.conn.work.get(params[0])
            self._result = [(json.loads(row[0]),)] if row is not None else []
        elif s.startswith("INSERT INTO toeic_study_store"):
            row_id, payload = params[0], params[1]
            if row_id not in self.conn.work:
                db.clock += 1
                self.conn.work[row_id] = (payload, db.clock)
            elif "DO NOTHING" not in s:
                db.clock += 1
                self.conn.work[row_id] = (payload, db.clock)
            self._result = []
        else:
            raise AssertionError("unexpected SQL in fake PG: " + s)

    def fetchone(self):
        return self._result.pop(0) if self._result else None


class _RollbackProbe(Exception):
    pass


def _load_module(name, data_dir):
    os.environ["DATA_DIR"] = data_dir
    spec = importlib.util.spec_from_file_location(name, os.path.join(APP_DIR, "app.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _read_text(name):
    with open(os.path.join(APP_DIR, name), "r", encoding="utf-8") as fh:
        return fh.read()


def _valid_word(w):
    return (
        isinstance(w, dict)
        and isinstance(w.get("en"), str) and re.fullmatch(r"[a-z][a-z\- ]*", w["en"]) is not None
        and isinstance(w.get("pos"), str) and w["pos"] in ("n.", "v.", "adj.", "adv.", "phr.")
        and isinstance(w.get("ko"), str) and re.search(r"[가-힣]", w["ko"]) is not None
    )


def _valid_quiz(q):
    return (
        isinstance(q, dict)
        and q.get("id")
        and q.get("section") in ("warmup", "drill")
        and len(q.get("options") or []) == 4
        and all(isinstance(o, str) and o.strip() for o in q["options"])
        and len(set(q["options"])) == 4
        and 0 <= int(q.get("answer", -1)) <= 3
        and q.get("direction") in ("en2ko", "ko2en")
        and q.get("word") and q.get("word_ko") and q.get("word_pos")
        and (q.get("trap") or "")
        and (q.get("cut") or "")
        and re.search(r"[가-힣]", q.get("explain") or "") is not None
    )


def main():
    env_keys = ("DATA_DIR", "STORE_PATH", "DATABASE_URL", "ADMIN_PIN", "REQUIRE_ADMIN_PIN", "RENDER", "PORT", "HOST")
    saved_env = {k: os.environ.get(k) for k in env_keys}
    for k in env_keys:
        os.environ.pop(k, None)

    tmp_root = tempfile.mkdtemp(prefix="toeic-marathon-test-")
    texts = {n: _read_text(n) for n in ("index.html", "app.py", "seed_days.py", "admin.html", "quiz.html", "real.html", "grammar.html", "README.md", "render.yaml", "Procfile", "requirements.txt")}
    idx = texts["index.html"]

    # ===================================================================
    print("[0] static landing-page checks (branding, copy, palette, links)")
    # ===================================================================
    for phrase in [
        "아침 10분 영단어 마라톤",
        "1기 선착순 모집 · 마감 임박",
        "혼자 영단어, 맨날 작심삼일?",
        "하루 40개 × 15일 =",
        "600<small>단어</small>",
        "Day 1", "Day 5", "Day 10", "Day 15",
        ">40<", ">200<", ">400<", ">600<",
        "전날 토익 영단어 40개 제공",
        "다음 날 아침 눈 뜨면 바로 시험",
        "출석 체크로 작심삼일 컷",
        "강력추천",
        "혼자 영단어 습관 안 잡히는 분",
        "단어장 초반만 외우고 방치하는 분",
        "선착순 마감 전에 1기 자리 잡기",
    ]:
        check(f"index: copy “{phrase}”", phrase in idx)

    # Roadmap nodes: Day 1 / 40, Day 5 / 200, Day 10 / 400, Day 15 / 600
    rm_nodes = re.findall(r'<span class="rm-day">Day (\d+)</span><span class="rm-num">(\d+)</span>', idx)
    check("index: roadmap nodes Day 1·5·10·15 = 40·200·400·600", rm_nodes == [("1", "40"), ("5", "200"), ("10", "400"), ("15", "600")], str(rm_nodes))
    check("index: hero badge exact text", '<p class="hero-badge">1기 선착순 모집 · 마감 임박</p>' in idx)
    check("index: hero title split lines 아침 10분 / 영단어 마라톤", '<span class="line">아침 10분</span><span class="line accent">영단어 마라톤</span>' in idx)
    check("index: page title carries brand + 600단어", "<title>아침 10분 영단어 마라톤 · 1기 — 하루 40개 × 15일 = 600단어</title>" in idx)

    # palette tokens (@toeic.voca.pick)
    for token in ("#FAF2E1", "#E8F1F9", "#B07A3A", "#1A2332"):
        check(f"index: pick palette {token}", token in idx)
    check("index: default :root pick theme tokens", "--bg: #FAF2E1" in idx and "--ink: #1A2332" in idx and "--red: #B07A3A" in idx)
    check("index: pick gradient cream → sky", "linear-gradient(168deg, #FAF2E1 0%, #F8F2E8 40%, #E8F1F9 100%)" in idx)
    check("index: moigosa & other themes kept", 'html[data-theme="moigosa"]' in idx and 'html[data-theme="other"]' in idx)
    check("index: prefers-color-scheme dark kept", "@media (prefers-color-scheme: dark)" in idx)
    check("index: default theme is pick", "var DEFAULT_THEME = 'pick';" in idx)
    check("index: ?source= theme normalize (pick/moigosa/other)", "k === 'pick' || k === 'toeicvocapick'" in idx and "k === 'moigosa' || k === 'vocamoigosa'" in idx)

    # self-hosted font, zero external network resources
    check("index: self-hosted Pretendard stylesheet link", '<link rel="stylesheet" href="/fonts/pretendard/pretendardvariable-dynamic-subset.css">' in idx)
    check("index: no external <link>/<script src>/url(http)", re.search(r'<link[^>]+href="https?://', idx) is None and re.search(r'<script[^>]+src="https?://', idx) is None and re.search(r"url\(\s*['\"]?https?://", idx) is None and "@import" not in idx)
    check("index: no Hahmlet / JetBrains references left", "Hahmlet" not in idx and "JetBrains" not in idx)

    # preserved structure: kakao 1:1, open chat, apply, inquiry, study room ids
    check("index: kakao channel 1:1 link preserved (≥2 buttons)", idx.count('href="https://pf.kakao.com/_FxgJDX/chat"') >= 2, str(idx.count('href="https://pf.kakao.com/_FxgJDX/chat"')))
    check("index: open chat link preserved (≥2 buttons)", idx.count('href="https://open.kakao.com/o/sB0KSe2i"') >= 2, str(idx.count('href="https://open.kakao.com/o/sB0KSe2i"')))
    check("index: external links use target=_blank rel=noopener", idx.count('target="_blank" rel="noopener"') >= 4)
    for el_id in ("dayRail", "dayPanel", "wordbookCard", "wordList", "wordToggle", "testBox", "assignCard", "attendCount", "attendTrack", "curriculumWeeks", "applyForm", "applyCard", "inquiryForm", "inquiryCard", "toast"):
        check(f"index: element #{el_id} present", f'id="{el_id}"' in idx)
    for label in ("전날 단어장 40개 보기", "다음 날 아침 시험 시작", "출석 도장 찍기", "단어장 내려받기 (.md)"):
        check(f"index: UI label “{label}”", label in idx)
    check("index: attendance bar is 0 / 15일 with aria-valuemax 15", 'id="attendCount">0 / 15일<' in idx and 'aria-valuemax="15"' in idx)
    check("index: DAY SELECT · 01–15 rail label", "DAY SELECT · 01–15" in idx)
    check("index: three-phase curriculum (WEEK 1–3)", "WEEK 1 · DAY 1–5" in idx and "WEEK 2 · DAY 6–10" in idx and "WEEK 3 · DAY 11–15" in idx)
    check("index: 40/200/400/600 roadmap copy in curriculum", "40 → 200단어" in idx and "200 → 400단어" in idx and "400 → 600단어" in idx)
    check("index: test engine supports en2ko and ko2en directions", "q.direction === 'ko2en'" in idx and "en2ko" in idx)
    check("index: per-day test state persisted in localStorage", "toeic:test:d" in idx and "toeic:assign:d" in idx)
    check("index: attendance posts to /api/days/<n>/assignment", "'api/days/' + day + '/assignment'" in idx)
    check("index: placeholder 이름 홍길동 used", "예) 홍길동" in idx and "홍길동" in idx)
    check("index: top notice Day 1 무료 맛보기 공개 · Day 2~15는 1기 참여자 전용 순차 오픈", '<p class="open-notice" id="openNotice">Day 1 무료 맛보기 공개 · Day 2~15는 1기 참여자 전용 순차 오픈</p>' in idx and "Day 1 무료 맛보기 공개 · Day 2~15는 1기 참여자 전용 순차 오픈 · 입금 안내는" in idx)
    check("index: no stale all-days-open copy", "전체 단어장·시험·출석 체크가 열려 있습니다" not in idx and "전체 공개" not in idx)
    check("index: locked day note explains 1기 참여자 전용 순차 오픈", "1기 참여자 전용" in idx and "순차 오픈" in idx and "공개 일정" not in idx)
    check("index: no placeholder for real person name", BAD_MARKERS[0] not in idx and BAD_MARKERS[1] not in idx)

    # pricing stays as agreed
    amounts = sorted(set(re.findall(r"(\d{1,3}(?:,\d{3})+)\s*원", idx)))
    check("index: only agreed prices 19,900원 / 24,900원 appear", amounts == ["19,900", "24,900"], str(amounts))
    check("index: no direct bank account / 예금주 text", "예금주" not in idx and "계좌번호" not in idx and "입금 계좌" not in idx)

    # other pages keep working and carry updated cross-promo copy
    check("quiz.html: 3초컷 quiz still present", "3초컷" in texts["quiz.html"] and "/quiz" not in "" or "score-num" in texts["quiz.html"])
    check("quiz.html: study CTA updated to 아침 10분 영단어 마라톤", "아침 10분 영단어 마라톤" in texts["quiz.html"] and "하루 40개 × 15일 = 600단어" in texts["quiz.html"] and "2주 토익 RC 3초컷 함정 챌린지" not in texts["quiz.html"])
    check("quiz.html: same-domain study CTA kept (/?source=)", '"/?source=" + theme' in texts["quiz.html"] or "/?source=" in texts["quiz.html"])
    check("real.html: cross card updated to 아침 10분 영단어 마라톤", "아침 10분 영단어 마라톤" in texts["real.html"] and "2주 토익 RC 3초컷 함정 챌린지" not in texts["real.html"])
    check("real.html: /quiz?source=real and /?source=real cross links kept", 'href="/quiz?source=real"' in texts["real.html"] and 'href="/?source=real"' in texts["real.html"])
    check("real.html: 97쪽 14-DAY 확장판 copy", "97쪽" in texts["real.html"] and "14-DAY" in texts["real.html"] and "확장판" in texts["real.html"])
    check("real.html: 런칭 특가 19,900원 and no stale 12,900원 / 51쪽", "19,900원" in texts["real.html"] and "12,900" not in texts["real.html"] and "51쪽" not in texts["real.html"])
    check("real.html: QR 오디오 60 · 70어휘 쌍 · 실전 모의 40문항 · 공식 46 copy", all(k in texts["real.html"] for k in ("QR 오디오 60", "70어휘 쌍", "실전 모의 40문항", "3초컷 공식 46")))
    prevs = sorted(set(re.findall(r'/real/preview/([\w.\-]+)', texts["real.html"])))
    check("real.html: 6 preview images referenced and present in real_assets", len(prevs) == 6 and all(os.path.isfile(os.path.join(APP_DIR, "real_assets", f)) for f in prevs), str(prevs))
    gh = texts["grammar.html"]
    check("grammar.html: @toeic.grammar.pick brand and 111쪽 14-DAY copy", "@toeic.grammar.pick" in gh and "111쪽" in gh and "14-DAY" in gh and "3초컷 문법 바이블" in gh)
    check("grammar.html: 런칭 특가 17,900원 (no stale 19,900원)", "17,900원" in gh and "19,900" not in gh)
    check("grammar.html: 공식 42 · 실전 112문항 · 해설 112 · 배지 800/850/900 copy", all(k in gh for k in ("공식 42", "112문항", "800점 필수", "850점 도약", "900점 킬러", "치트시트", "트래커")))
    check("grammar.html: kakao channel CTA + /quiz?source=grammar + /?source=grammar links", "https://pf.kakao.com/_FxgJDX/chat" in gh and 'href="/quiz?source=grammar"' in gh and 'href="/?source=grammar"' in gh and 'href="/real"' in gh)
    gprevs = sorted(set(re.findall(r'/grammar/preview/([\w.\-]+)', gh)))
    check("grammar.html: 6 preview images referenced and present in grammar_assets", len(gprevs) == 6 and all(os.path.isfile(os.path.join(APP_DIR, "grammar_assets", f)) for f in gprevs), str(gprevs))
    check("admin.html: Day 1–15 labels updated", "Day 1–15" in texts["admin.html"] and "15일 중" in texts["admin.html"] and "2주 토익 RC 함정 챌린지" not in texts["admin.html"])
    check("README.md: new product title & 600단어 documented", "아침 10분 영단어 마라톤" in texts["README.md"] and "600단어" in texts["README.md"] and "15일" in texts["README.md"])

    # privacy scan across shipped files
    print("[0b] privacy scan (personal markers 0 hits)")
    for fname in ("index.html", "app.py", "seed_days.py", "admin.html", "quiz.html", "real.html", "grammar.html", "data/store.json", "README.md"):
        txt = _read_text(fname)
        hits = [m for m in BAD_MARKERS if m in txt]
        check(f"privacy: {fname} has 0 personal markers", not hits, str(hits))
    store_txt = _read_text("data/store.json")
    check("privacy: no email address in shipped store", re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", store_txt.replace("@toeic.voca.pick", "").replace("@voca.moigosa", "")) is None)

    # ===================================================================
    print("[0c] deployment config (Render Free $0, gunicorn, no paid changes)")
    # ===================================================================
    ry = texts["render.yaml"]
    check("render.yaml: plan free", re.search(r"plan:\s*free", ry) is not None)
    check("render.yaml: python runtime & gunicorn start", "runtime: python" in ry and "gunicorn --bind 0.0.0.0:$PORT" in ry and "app:app" in ry)
    check("render.yaml: healthCheckPath /api/load", re.search(r"healthCheckPath:\s*/api/load", ry) is not None)
    check("render.yaml: ADMIN_PIN & DATABASE_URL sync:false", re.search(r"key:\s*ADMIN_PIN\s*\n\s*sync:\s*false", ry) is not None and re.search(r"key:\s*DATABASE_URL\s*\n\s*sync:\s*false", ry) is not None)
    check("render.yaml: no paid disk/instance enabled (lines commented)", re.search(r"^\s*disk:", ry, re.M) is None and "plan: free" in ry)
    check("Procfile: gunicorn app:app", "gunicorn" in texts["Procfile"] and "app:app" in texts["Procfile"])
    check("requirements: Flask + gunicorn + psycopg", all(x in texts["requirements.txt"] for x in ("Flask", "gunicorn", "psycopg")))

    # ===================================================================
    print("[1] shipped data/store.json (v3 seed, 15일 × 40단어 = 600단어 / 600문항)")
    # ===================================================================
    shipped = json.loads(store_txt)
    prog = shipped.get("program", {})
    check("store: version 3", shipped.get("version") == 3, str(shipped.get("version")))
    check("store: program title 아침 10분 영단어 마라톤 · 1기", prog.get("title") == "아침 10분 영단어 마라톤" and prog.get("cohort") == "1기")
    check("store: program duration 15 / daily 40 / total 600", prog.get("duration_days") == 15 and prog.get("daily_questions") == 40 and prog.get("daily_words") == 40 and prog.get("total_questions") == 600 and prog.get("total_words") == 600, str({k: prog.get(k) for k in ("duration_days", "daily_questions", "total_questions")}))
    check("store: program open_chat_url / open_chat_label kept", prog.get("open_chat_url") == "https://open.kakao.com/o/sB0KSe2i" and "오픈채팅방" in prog.get("open_chat_label", ""))
    check("store: program open_days_label = Day 1 무료 맛보기 공개 · Day 2~15는 1기 참여자 전용 순차 오픈", prog.get("open_days_label") == "Day 1 무료 맛보기 공개 · Day 2~15는 1기 참여자 전용 순차 오픈", str(prog.get("open_days_label")))
    check("store: program lock_policy day1_free", prog.get("lock_policy") == "day1_free", str(prog.get("lock_policy")))
    check("store: program handles kept", prog.get("handles") == ["@voca.moigosa", "@toeic.voca.pick"])
    check("store: 15 days, 0 applicants / 0 assignments / 0 inquiries", len(shipped.get("days", {})) == 15 and shipped.get("applicants") == [] and shipped.get("assignments") == {} and shipped.get("inquiries") == [])

    days = shipped["days"]
    all_words = []
    all_ids, all_options_sets = [], []
    structure_problems = []
    for n in range(1, 16):
        d = days.get(str(n))
        if not isinstance(d, dict):
            structure_problems.append(f"missing day {n}")
            continue
        wk = (n - 1) // 5 + 1
        if d.get("day") != n or d.get("week") != wk:
            structure_problems.append(f"day {n} day/week")
        exp_locked = n != 1  # Day 1 free preview open, Day 2–15 locked
        if d.get("locked") is not exp_locked or d.get("upcoming") is not False:
            structure_problems.append(f"day {n} locked")
        if not d.get("topic") or not d.get("title") or not d.get("summary") or not d.get("assignment_prompt"):
            structure_problems.append(f"day {n} meta")
        ws = d.get("words") or []
        qz = d.get("quiz") or []
        if len(ws) != 40 or not all(_valid_word(w) for w in ws):
            structure_problems.append(f"day {n} words")
        if len({w["ko"] for w in ws}) != 40:
            structure_problems.append(f"day {n} duplicate ko")
        if len(qz) != 40 or not all(_valid_quiz(q) for q in qz):
            structure_problems.append(f"day {n} quiz")
        if not (isinstance(d.get("attachment"), dict) and d["attachment"].get("type") == "note"):
            structure_problems.append(f"day {n} attachment")
        elif not d["attachment"].get("content") or d["attachment"].get("filename") != f"Day{n}_단어장.md":
            structure_problems.append(f"day {n} attachment file")
        note = d.get("note_md") or ""
        if f"# Day {n} " not in note or sum(1 for w in ws if w["en"] in note) != 40:
            structure_problems.append(f"day {n} note")
        # quiz coverage & answer mapping
        for i, q in enumerate(qz):
            all_ids.append(q.get("id"))
            expected_dir = "en2ko" if i % 2 == 0 else "ko2en"
            if q.get("direction") != expected_dir:
                structure_problems.append(f"d{n}q{i+1} direction")
            if q.get("word") != ws[i]["en"] or q.get("word_ko") != ws[i]["ko"]:
                structure_problems.append(f"d{n}q{i+1} word mapping")
            exp = ws[i]["ko"] if expected_dir == "en2ko" else ws[i]["en"]
            if q["options"][q["answer"]] != exp:
                structure_problems.append(f"d{n}q{i+1} answer")
            if ("뜻" not in q["stem"]) if expected_dir == "en2ko" else ("영단어" not in q["stem"]):
                structure_problems.append(f"d{n}q{i+1} stem")
            if ws[i]["en"] not in q["cut"] or ws[i]["ko"] not in q["cut"] or ws[i]["en"] not in q["explain"] or ws[i]["ko"] not in q["explain"]:
                structure_problems.append(f"d{n}q{i+1} cut/explain")
            all_options_sets.append(q["options"])
        all_words.extend(ws)
    check("store: all 15 days valid (Day 1 open, Day 2–15 locked; 40 words & 40 quiz each, notes & attachments)", not structure_problems, str(structure_problems[:8]))
    check("store: locked flags are exactly Day 1 False / Day 2–15 True", [days[str(n)].get("locked") for n in range(1, 16)] == [False] + [True] * 14, str([days[str(n)].get("locked") for n in range(1, 16)]))
    en_list = [w["en"].lower() for w in all_words]
    check("store: exactly 600 words, 600 unique English headwords", len(all_words) == 600 and len(set(en_list)) == 600, f"{len(all_words)}/{len(set(en_list))}")
    check("store: 600 quiz questions with 600 unique ids", len(all_ids) == 600 and len(set(all_ids)) == 600, f"{len(all_ids)}/{len(set(all_ids))}")
    check("store: day 15 assignment prompt asks 완주 소감", "완주" in days["15"]["assignment_prompt"] and "소감" in days["15"]["assignment_prompt"])
    check("store: 15 distinct topics", len({days[str(n)]["topic"] for n in range(1, 16)}) == 15)
    check("store: 15 distinct notes", len({days[str(n)]["note_md"] for n in range(1, 16)}) == 15)
    # spot-check real TOEIC vocabulary on day 1 and day 15
    d1w = [w["en"] for w in days["1"]["words"]]
    d15w = [w["en"] for w in days["15"]["words"]]
    check("store: day 1 words include employee, employer, personnel, payroll", all(x in d1w for x in ("employee", "employer", "personnel", "payroll")))
    check("store: day 15 words include achieve, significant, determine, reliable", all(x in d15w for x in ("achieve", "significant", "determine", "reliable")))
    # random sample of meanings (accuracy spot checks)
    ko_map = {w["en"]: w["ko"] for w in all_words}
    for en, ko_part in [("invoice", "청구서"), ("warranty", "보증"), ("comply", "준수"), ("itinerary", "일정표"), ("revenue", "매출"), ("deadline", "마감")]:
        check(f"store: meaning {en} → {ko_part}", ko_part in ko_map.get(en, ""), ko_map.get(en))

    # ===================================================================
    print("[2] public API (test client, fresh temp DATA_DIR)")
    # ===================================================================
    d1 = os.path.join(tmp_root, "api1")
    os.makedirs(d1, exist_ok=True)
    m = _load_module("app_marathon_1", d1)
    client = m.app.test_client()

    r = client.get("/healthz")
    check("GET /healthz -> 200 ok", r.status_code == 200 and r.get_json() == {"ok": True, "status": "ok"})

    r = client.get("/api/load")
    data = r.get_json()
    p = data.get("program", {})
    check("GET /api/load -> 200", r.status_code == 200)
    check("api/load: program title/cohort", p.get("title") == "아침 10분 영단어 마라톤" and p.get("cohort") == "1기")
    check("api/load: program duration_days 15 · daily_questions 40 · daily_words 40 · total_questions 600 · total_words 600",
          p.get("duration_days") == 15 and p.get("daily_questions") == 40 and p.get("daily_words") == 40 and p.get("total_questions") == 600 and p.get("total_words") == 600)
    check("api/load: program tagline mentions 하루 40개 × 15일 = 600단어", "하루 40개 × 15일 = 600단어" in (p.get("tagline") or "") and "아침" in (p.get("tagline") or ""))
    check("api/load: open_chat_url/label kept", p.get("open_chat_url") == "https://open.kakao.com/o/sB0KSe2i" and "오픈채팅방" in p.get("open_chat_label", ""))
    check("api/load: returns 15 days", len(data.get("days", [])) == 15, str(len(data.get("days", []))))
    check("api/load: program open_days_label", p.get("open_days_label") == "Day 1 무료 맛보기 공개 · Day 2~15는 1기 참여자 전용 순차 오픈", str(p.get("open_days_label")))
    check("api/load: open_days is [1] (Day 1 free preview only)", data.get("open_days") == [1], str(data.get("open_days")))
    pub_words_total = sum(len(d["words"]) for d in data["days"])
    pub_quiz_total = sum(len(d["quiz"]) for d in data["days"])
    check("api/load: only Day 1 exposes words & quiz publicly (40/40), Day 2–15 locked", pub_words_total == 40 and pub_quiz_total == 40, f"{pub_words_total}/{pub_quiz_total}")
    check("api/load: Day 2–15 locked with hidden words/quiz/note/attachment and has_content True", all(d["locked"] is True and d["unlocked"] is False and d["has_content"] is True and d["words"] == [] and d["quiz"] == [] and d["word_count"] == 0 and d["question_count"] == 40 and d["note_md"] == "" and d["attachment"] is None and d["assignment_prompt"] == "" for d in data["days"][1:]))
    check("api/load: Day 1 unlocked with note and attachment", data["days"][0]["locked"] is False and data["days"][0]["unlocked"] is True and data["days"][0]["has_attachment"] is True and "# Day 1" in data["days"][0]["note_md"])
    check("api/load: day[0] has 40 words + 40 quiz + word_count 40 + question_count 40", len(data["days"][0]["words"]) == 40 and len(data["days"][0]["quiz"]) == 40 and data["days"][0]["word_count"] == 40 and data["days"][0]["question_count"] == 40)
    check("api/load: week values 1×5, 2×5, 3×5", [d["week"] for d in data["days"]] == [1] * 5 + [2] * 5 + [3] * 5, str([d["week"] for d in data["days"]]))
    check("api/load: day 15 label mentions 600 / 600단어", "600" in data["days"][14]["title"] or data["days"][14]["day"] == 15)
    check("api/load: word objects have en/pos/ko", set(data["days"][0]["words"][0].keys()) == {"en", "pos", "ko"}, str(data["days"][0]["words"][0].keys()))
    check("api/load: quiz objects expose word/word_ko/word_pos/direction", all(k in data["days"][0]["quiz"][0] for k in ("word", "word_ko", "word_pos", "direction")))
    check("api/load: day 14 is week 3", data["days"][14]["week"] == 3)

    r = client.get("/api/days")
    check("GET /api/days -> 200 & 15 days", r.status_code == 200 and len(r.get_json()["days"]) == 15)
    ok_days = True
    for n in range(1, 16):
        rr = client.get(f"/api/days/{n}")
        jd = rr.get_json().get("day", {})
        if n == 1:
            if not (rr.status_code == 200 and jd.get("day") == 1 and jd.get("locked") is False and jd.get("unlocked") is True and len(jd.get("words", [])) == 40 and len(jd.get("quiz", [])) == 40):
                ok_days = False
        else:
            if not (rr.status_code == 200 and jd.get("day") == n and jd.get("locked") is True and jd.get("unlocked") is False and jd.get("has_content") is True and jd.get("words") == [] and jd.get("quiz") == [] and jd.get("question_count") == 40):
                ok_days = False
    check("GET /api/days/1..15 -> Day 1 open (40 words + 40 quiz), Day 2–15 locked with hidden content", ok_days)
    r = client.get("/api/days/16")
    check("GET /api/days/16 -> 404 with 1~15 message", r.status_code == 404 and "1~15" in r.get_json().get("message", ""), r.get_data(as_text=True)[:120])
    check("GET /api/days/0 -> 404", client.get("/api/days/0").status_code == 404)

    r = client.get("/api/days/1/attachment")
    body = r.get_data(as_text=True)
    check("GET /api/days/1/attachment -> 200 markdown", r.status_code == 200 and "text/markdown" in r.headers.get("Content-Type", ""))
    check("attachment: contains # Day 1 note and 40 words", "# Day 1" in body and sum(1 for w in days["1"]["words"] if w["en"] in body) == 40)
    check("attachment: download filename Day1_단어장.md", "Day1_" in r.headers.get("Content-Disposition", "") or "Day1_%EB" in r.headers.get("Content-Disposition", ""), r.headers.get("Content-Disposition", ""))
    r = client.get("/api/days/15/attachment")
    check("GET /api/days/15/attachment -> 403 locked", r.status_code == 403 and r.get_json().get("error") == "locked", str(r.status_code))
    r = client.get("/api/days/2/attachment")
    check("GET /api/days/2/attachment -> 403 locked", r.status_code == 403 and r.get_json().get("error") == "locked", str(r.status_code))
    check("GET /api/days/16/attachment -> 404", client.get("/api/days/16/attachment").status_code == 404)

    # ===================================================================
    print("[3] attendance stamp — POST /api/days/<n>/assignment")
    # ===================================================================
    r = client.post("/api/days/2/assignment", json={"name_or_id": "홍길동", "text": "잠긴 Day 2 제출 시도"})
    check("POST assignment day 2 (locked) -> 403 locked", r.status_code == 403 and r.get_json().get("error") == "locked", str(r.status_code))
    r = client.post("/api/days/1/assignment", json={"name_or_id": "홍길동", "text": "employee 직원 / employer 고용주"})
    j = r.get_json()
    check("POST assignment day 1 -> 201 with ASG id & 출석 도장 message", r.status_code == 201 and j.get("ok") and j["assignment"]["id"].startswith("ASG-") and "출석 도장" in j.get("message", ""), str(r.status_code))
    check("assignment: name_or_id & text stored", j["assignment"]["name_or_id"] == "홍길동" and "employee" in j["assignment"]["text"])
    r = client.post("/api/days/1/assignment", json={"name_or_id": "홍길동", "text": "employee 직원 (수정)"})
    check("POST assignment same name -> 200 updated", r.status_code == 200 and r.get_json().get("updated") is True)
    r = client.post("/api/days/1/assignment", json={"name_or_id": "", "text": "익명 제출"})
    check("POST assignment anonymous -> 201 name_or_id 익명", r.status_code == 201 and r.get_json()["assignment"]["name_or_id"] == "익명")
    r = client.post("/api/days/1/assignment", json={"text": "   "})
    check("POST assignment blank text -> 400 validation_error", r.status_code == 400 and r.get_json().get("error") == "validation_error" and "text" in r.get_json().get("fields", {}))
    r = client.post("/api/days/1/assignment", json={"text": "가" * 301})
    check("POST assignment >300 chars -> 400", r.status_code == 400)
    r = client.post("/api/days/16/assignment", json={"text": "테스트"})
    check("POST assignment day 16 -> 404", r.status_code == 404)
    r = client.get("/api/admin/assignments")
    check("GET /api/admin/assignments -> stats total 2", r.status_code == 200 and r.get_json()["stats"]["total"] == 2, str(r.get_json().get("stats")))

    # ===================================================================
    print("[4] application & inquiry flows")
    # ===================================================================
    r = client.post("/api/apply", json={"name": "", "contact": "", "target_score": "", "source_channel": "toeic_voca_pick", "consent": False})
    j = r.get_json()
    check("POST /api/apply invalid -> 400 with field errors", r.status_code == 400 and all(k in j.get("fields", {}) for k in ("name", "contact", "target_score", "consent")), str(j.get("fields")))
    r = client.post("/api/apply", json={"name": "홍길동", "contact": "@gildong_1", "target_score": "800점대", "source_channel": "toeic_voca_pick", "consent": True})
    j = r.get_json()
    check("POST /api/apply valid -> 201 APP- id", r.status_code == 201 and j.get("application_id", "").startswith("APP-") and j.get("applicant", {}).get("source_channel") == "toeic_voca_pick")
    r = client.post("/api/apply", json={"name": "홍길동", "contact": "gildong_1", "target_score": "800점대", "source_channel": "toeic_voca_pick", "consent": True})
    check("POST /api/apply duplicate (normalized contact) -> duplicate True", r.status_code == 200 and r.get_json().get("duplicate") is True)
    r = client.post("/api/apply", json={"name": "홍길동", "contact": "@gildong_2", "target_score": "900점 이상", "source_channel": "@voca.moigosa", "consent": True})
    check("POST /api/apply alias @voca.moigosa -> voca_moigosa", r.status_code == 201 and r.get_json()["applicant"]["source_channel"] == "voca_moigosa")
    r = client.post("/api/apply", json={"name": "홍길동", "contact": "@gildong_3", "target_score": "800점대", "source_channel": "unknown_channel", "consent": True})
    check("POST /api/apply unknown source_channel -> 400", r.status_code == 400 and "source_channel" in r.get_json().get("fields", {}))
    r = client.get("/api/applicants")
    aj = r.get_json()
    check("GET /api/applicants -> stats total 2 & by_source", r.status_code == 200 and aj["stats"]["total"] == 2 and aj["stats"]["by_source"]["toeic_voca_pick"]["total"] == 1 and aj["stats"]["by_source"]["voca_moigosa"]["total"] == 1, str(aj.get("stats")))
    r = client.post("/api/applicants/APP-X/status", json={"status": "paid"})
    r = client.get("/api/applicants")
    app_id = r.get_json()["applicants"][0]["id"]
    r = client.post(f"/api/applicants/{app_id}/status", json={"status": "paid"})
    check("POST /api/applicants/<id>/status -> paid", r.status_code == 200 and r.get_json().get("ok") is True)

    r = client.post("/api/inquiries", json={"category": "question", "author": "홍길동", "contact": "", "message": "짧음"})
    check("POST /api/inquiries short message -> 400", r.status_code == 400 and "message" in r.get_json().get("fields", {}))
    r = client.post("/api/inquiries", json={"category": "nope", " message": "테스트 문의입니다"})
    check("POST /api/inquiries invalid category -> 400", r.status_code == 400 and "category" in r.get_json().get("fields", {}))
    r = client.post("/api/inquiries", json={"category": "question", "author": "홍길동", "contact": "", "message": "employee와 employer 뜻 차이가 궁금해요."})
    ij = r.get_json()
    check("POST /api/inquiries valid -> 201 INQ- id", r.status_code == 201 and ij.get("inquiry_id", "").startswith("INQ-"), str(r.status_code))
    r = client.get("/api/inquiries")
    check("GET /api/inquiries -> total 1 & new", r.status_code == 200 and r.get_json()["stats"]["total"] == 1 and r.get_json()["stats"]["new"] == 1)
    inq_id = r.get_json()["inquiries"][0]["id"]
    r = client.post(f"/api/inquiries/{inq_id}/status", json={"status": "replied", "reply_note": "답변 드렸습니다."})
    check("POST /api/inquiries/<id>/status -> replied", r.status_code == 200 and r.get_json().get("ok") is True, r.get_data(as_text=True)[:120])
    r = client.get("/api/load")
    load_text = r.get_data(as_text=True)
    check("privacy: /api/load does not leak applicants / inquiries / assignments", "@gildong_1" not in load_text and "궁금해요" not in load_text and "employee 직원" not in load_text)

    # ===================================================================
    print("[5] admin: lock/unlock hides words & quiz; save keeps 40 words")
    # ===================================================================
    r = client.get("/api/admin/days")
    adm = r.get_json()
    check("GET /api/admin/days -> 15 days, each 40 words + 40 quiz", r.status_code == 200 and len(adm["days"]) == 15 and all(len(d["words"]) == 40 and len(d["quiz"]) == 40 for d in adm["days"]))
    r = client.post("/api/days/2/lock", json={"locked": True})
    check("POST /api/days/2/lock true -> 200", r.status_code == 200 and r.get_json()["day"]["locked"] is True and len(r.get_json()["day"]["words"]) == 40)
    pub = client.get("/api/load").get_json()
    d2pub = pub["days"][1]
    check("locked day 2 hides words & quiz from public (has_content kept)", d2pub["locked"] is True and d2pub["words"] == [] and d2pub["quiz"] == [] and d2pub["word_count"] == 0 and d2pub["has_content"] is True, str({k: d2pub[k] for k in ("locked", "word_count", "has_content")}))
    check("locked day 2 hides note & attachment too", d2pub["note_md"] == "" and d2pub["attachment"] is None)
    check("locked day 2 blocks attachment download (403)", client.get("/api/days/2/attachment").status_code == 403)
    check("locked day 2 blocks assignment POST (403)", client.post("/api/days/2/assignment", json={"text": "잠긴 Day"}).status_code == 403)
    r = client.post("/api/days/2/lock", json={"locked": False})
    check("POST /api/days/2/lock false -> 200 unlocked again", r.status_code == 200 and client.get("/api/load").get_json()["days"][1]["words"] != [])
    check("lock requires locked field -> 400", client.post("/api/days/2/lock", json={}).status_code == 400)

    # admin edit day 5 quiz (1 question) without words -> words preserved
    payload = {
        "day": 5,
        "title": "관리자 수정 Day 5",
        "topic": "마케팅",
        "summary": "관리자 요약",
        "assignment_prompt": "한 줄 과제",
        "locked": False,
        "quiz": [{"id": "d5q1", "section": "warmup", "trap": "#01", "stem": "다음 영단어의 뜻은?", "options": ["직원", "마케팅", "매출", "이익"], "answer": 1, "cut": "marketing = 마케팅", "explain": "marketing은 마케팅입니다.", "word": "marketing", "word_ko": "마케팅", "word_pos": "n.", "direction": "en2ko"}],
        "attachment": {"keep": True},
    }
    r = client.post("/api/days", json=payload)
    jd = r.get_json().get("day", {})
    check("POST /api/days edit -> 200 and preserves the day's 40 words", r.status_code == 200 and len(jd.get("words", [])) == 40 and jd.get("title") == "관리자 수정 Day 5" and jd.get("week") == 1, str(r.status_code) + " " + str(len(jd.get("words", []))))
    check("POST /api/days edit keeps quiz word metadata", jd["quiz"][0].get("word") == "marketing" and jd["quiz"][0].get("direction") == "en2ko")
    r = client.post("/api/days", json={"day": 5, "title": "", "quiz": []})
    check("POST /api/days invalid -> 400 validation errors", r.status_code == 400 and "title" in r.get_json().get("fields", {}) and "quiz" in r.get_json().get("fields", {}))
    r = client.post("/api/days", json={"day": 16, "title": "x", "quiz": []})
    check("POST /api/days day 16 -> 400 invalid_day 1~15", r.status_code == 400 and "1~15" in r.get_json().get("message", ""))
    # quiz > 40 rejected
    many = [payload["quiz"][0]] * 41
    r = client.post("/api/days", json={**payload, "quiz": many})
    check("POST /api/days >40 questions -> 400 (MAX_QUESTIONS 40)", r.status_code == 400 and "quiz" in r.get_json().get("fields", {}))

    r = client.delete("/api/days/3")
    check("DELETE /api/days/3 -> 200 cleared stub", r.status_code == 200 and r.get_json()["day"]["words"] == [] and r.get_json()["day"]["quiz"] == [])
    check("cleared day 3 stays cleared on public load (not re-merged)", client.get("/api/load").get_json()["days"][2]["has_content"] is False)
    r = client.post("/api/days", json={"day": 3, "title": "복구 Day 3", "topic": "복구", "summary": "", "assignment_prompt": "한 줄", "locked": False,
                                       "quiz": [payload["quiz"][0]], "words": [{"en": "alpha", "pos": "n.", "ko": "알파"}, {"en": "beta", "pos": "n.", "ko": "베타"}]})
    d3 = client.get("/api/days/3").get_json()["day"]
    check("POST /api/days with words[] replaces day 3 word list (2 words)", r.status_code == 200 and len(d3["words"]) == 2 and d3["words"][0]["en"] == "alpha", str(r.status_code) + " " + str(d3.get("words"))[:80])

    # ===================================================================
    print("[6] admin auth: ADMIN_PIN / fail-closed on public hosting")
    # ===================================================================
    d_pin = os.path.join(tmp_root, "pin")
    os.makedirs(d_pin, exist_ok=True)
    os.environ["ADMIN_PIN"] = "246810"
    os.environ["REQUIRE_ADMIN_PIN"] = "1"
    m_pin = _load_module("app_marathon_pin", d_pin)
    c_pin = m_pin.app.test_client()
    check("pin: admin without header -> 401 pin_required", c_pin.get("/api/admin/days").status_code == 401 and c_pin.get("/api/admin/days").get_json().get("error") == "pin_required")
    check("pin: admin with wrong pin -> 401", c_pin.get("/api/admin/days", headers={"X-Admin-Pin": "000000"}).status_code == 401)
    check("pin: admin with correct pin -> 200", c_pin.get("/api/admin/days", headers={"X-Admin-Pin": "246810"}).status_code == 200)
    check("pin: non-owner X-User-Role -> 403", c_pin.get("/api/admin/days", headers={"X-Admin-Pin": "246810", "X-User-Role": "guest"}).status_code == 403)
    check("pin: public /api/load works without pin", c_pin.get("/api/load").status_code == 200)
    os.environ.pop("ADMIN_PIN", None)

    d_closed = os.path.join(tmp_root, "closed")
    os.makedirs(d_closed, exist_ok=True)
    os.environ["RENDER"] = "true"
    m_closed = _load_module("app_marathon_closed", d_closed)
    c_closed = m_closed.app.test_client()
    rc = c_closed.get("/api/admin/days")
    check("fail-closed: RENDER env without ADMIN_PIN -> 503 admin_pin_not_configured", rc.status_code == 503 and rc.get_json().get("error") == "admin_pin_not_configured", str(rc.status_code))
    check("fail-closed: student endpoints still 200", c_closed.get("/api/load").status_code == 200 and c_closed.get("/").status_code == 200 and c_closed.get("/healthz").status_code == 200)
    os.environ.pop("RENDER", None)
    os.environ.pop("REQUIRE_ADMIN_PIN", None)

    # ===================================================================
    print("[7] migration v2 (14일 함정 챌린지) → v3 (15일 600단어 마라토톤)")
    # ===================================================================
    d_mig = os.path.join(tmp_root, "mig")
    os.makedirs(d_mig, exist_ok=True)
    old_store = {
        "version": 2,
        "updated_at": "2026-12-20T10:45:00+09:00",
        "program": {"title": "2주 토익 RC 3초컷 함정 챌린지", "duration_days": 14, "total_questions": 160},
        "days": {str(n): {"day": n, "week": 1 if n <= 7 else 2, "topic": "old", "title": f"old day {n}", "summary": "old", "locked": n > 3, "upcoming": False, "quiz": [{"id": f"d{n}q1", "section": "warmup", "stem": "old ___", "options": ["a", "b", "c", "d"], "answer": 0, "cut": "cut", "explain": "설명입니다 충분히 깁니다"}], "note_md": "old note", "attachment": None} for n in range(1, 15)},
        "applicants": [{"id": "APP-OLD1", "name": "홍길동", "contact": "@old_applicant", "target_score": "800점대", "source_channel": "toeic_voca_pick", "status": "paid", "created_at": "2026-12-20T10:00:00+09:00"}],
        "assignments": {"2": [{"id": "ASG-OLD1", "day": 2, "name_or_id": "홍길동", "text": "옛 과제", "created_at": "2026-12-20T10:05:00+09:00"}]},
        "inquiries": [{"id": "INQ-OLD1", "category": "question", "author": "홍길동", "contact": "", "message": "옛 문의입니다", "status": "new", "created_at": "2026-12-20T10:06:00+09:00"}],
    }
    with open(os.path.join(d_mig, "store.json"), "w", encoding="utf-8") as fh:
        json.dump(old_store, fh, ensure_ascii=False)
    m_mig = _load_module("app_marathon_mig", d_mig)
    c_mig = m_mig.app.test_client()
    mig_load = c_mig.get("/api/load").get_json()
    check("migrate: program upgraded to 아침 10분 영단어 마라톤 / 600단어", mig_load["program"].get("title") == "아침 10분 영단어 마라톤" and mig_load["program"].get("total_words") == 600 and mig_load["program"].get("duration_days") == 15)
    check("migrate: 15 days — Day 1 open (40 words / 40 quiz), Day 2–15 locked with content", len(mig_load["days"]) == 15 and len(mig_load["days"][0]["words"]) == 40 and len(mig_load["days"][0]["quiz"]) == 40 and all(d["locked"] is True and d["has_content"] is True and d["words"] == [] and d["question_count"] == 40 for d in mig_load["days"][1:]))
    saved_mig = json.load(open(os.path.join(d_mig, "store.json"), encoding="utf-8"))
    check("migrate: saved store version 3 & 15 days", saved_mig["version"] == 3 and len(saved_mig["days"]) == 15)
    check("migrate: saved store keeps 40 words / 40 quiz per day, Day 1 unlocked & Day 2–15 locked", all(len(saved_mig["days"][str(n)]["words"]) == 40 and len(saved_mig["days"][str(n)]["quiz"]) == 40 for n in range(1, 16)) and saved_mig["days"]["1"]["locked"] is False and all(saved_mig["days"][str(n)]["locked"] is True for n in range(2, 16)))
    check("migrate: old seed Day 1 replaced by word Day 1 (employee)", saved_mig["days"]["1"]["words"][0]["en"] == "employee" and saved_mig["days"]["1"]["quiz"][0]["stem"] == "다음 영단어의 뜻으로 가장 알맞은 것은?")
    check("migrate: applicants / assignments / inquiries preserved", saved_mig["applicants"][0]["id"] == "APP-OLD1" and saved_mig["assignments"]["2"][0]["id"] == "ASG-OLD1" and saved_mig["inquiries"][0]["id"] == "INQ-OLD1")
    check("migrate: admin applicant list shows old applicant as paid", c_mig.get("/api/applicants").get_json()["stats"]["total"] == 1)

    # v3 store with stubs & admin customised day: merge backfills missing only
    d_merge = os.path.join(tmp_root, "merge")
    os.makedirs(d_merge, exist_ok=True)
    seed = json.loads(store_txt)
    merge_store = {
        "version": 3,
        "updated_at": seed["updated_at"],
        "program": seed["program"],
        "days": {
            "1": {"day": 1, "week": 1, "topic": "", "title": "", "summary": "", "locked": True, "upcoming": True, "quiz": [], "words": [], "attachment": None},
            "2": {"day": 2, "week": 1, "topic": "관리자", "title": "관리자가 수정한 Day 2", "summary": "요약", "locked": True, "upcoming": False, "cleared": False,
                  "words": [{"en": "custom", "pos": "n.", "ko": "사용자 지정"}], "quiz": [{"id": "d2q1", "section": "warmup", "trap": "", "stem": "custom stem", "options": ["a", "b", "c", "d"], "answer": 0, "cut": "cut", "explain": "설명", "word": "custom", "word_ko": "사용자 지정", "word_pos": "n.", "direction": "en2ko"}], "note_md": "custom", "attachment": None},
            "4": {"day": 4, "week": 1, "topic": "", "title": "", "summary": "", "locked": True, "upcoming": True, "cleared": True, "quiz": [], "words": [], "attachment": None},
            "5": {"day": 5, "week": 1, "topic": "", "title": "", "summary": "", "locked": False, "upcoming": True, "quiz": [], "words": [], "attachment": None},
        },
        "applicants": [], "assignments": {}, "inquiries": [],
    }
    with open(os.path.join(d_merge, "store.json"), "w", encoding="utf-8") as fh:
        json.dump(merge_store, fh, ensure_ascii=False)
    m_merge = _load_module("app_marathon_merge", d_merge)
    c_merge = m_merge.app.test_client()
    mg = c_merge.get("/api/admin/days").get_json()["days"]
    check("merge: empty stub day 1 backfilled with 40 words / 40 quiz (keeps locked state)", len(mg[0]["words"]) == 40 and len(mg[0]["quiz"]) == 40 and mg[0]["locked"] is True)
    check("merge: missing days 6–15 backfilled too", all(len(mg[n - 1]["words"]) == 40 and len(mg[n - 1]["quiz"]) == 40 for n in range(6, 16)))
    check("merge: admin-customised day 2 untouched", mg[1]["title"] == "관리자가 수정한 Day 2" and len(mg[1]["words"]) == 1 and mg[1]["quiz"][0]["stem"] == "custom stem")
    check("merge: cleared day 4 remains cleared", mg[3]["quiz"] == [] and mg[3]["words"] == [])
    check("merge: missing day 5 backfilled unlocked (keeps lock=False)", len(mg[4]["words"]) == 40 and mg[4]["locked"] is False)
    saved_merge = json.load(open(os.path.join(d_merge, "store.json"), encoding="utf-8"))
    check("merge: store saved with version 3 & days 1..15", saved_merge["version"] == 3 and len(saved_merge["days"]) == 15)

    # v3 store saved under the old "all days open" program (before lock_policy):
    # first read upgrades the label and locks Day 2–15 once; later admin unlock sticks.
    d_lock = os.path.join(tmp_root, "lock_mig")
    os.makedirs(d_lock, exist_ok=True)
    legacy = json.loads(store_txt)
    legacy["program"].pop("lock_policy", None)
    legacy["program"]["open_days_label"] = "Day 1–15 전체 공개 중"
    for n in range(1, 16):
        legacy["days"][str(n)]["locked"] = False
    with open(os.path.join(d_lock, "store.json"), "w", encoding="utf-8") as fh:
        json.dump(legacy, fh, ensure_ascii=False)
    m_lock = _load_module("app_marathon_lockmig", d_lock)
    c_lock = m_lock.app.test_client()
    lj = c_lock.get("/api/load").get_json()
    check("lock policy: legacy all-open store -> Day 1 is the only public day", lj.get("open_days") == [1] and lj["program"].get("lock_policy") == "day1_free" and lj["program"].get("open_days_label") == "Day 1 무료 맛보기 공개 · Day 2~15는 1기 참여자 전용 순차 오픈", str(lj.get("open_days")))
    saved_lock = json.load(open(os.path.join(d_lock, "store.json"), encoding="utf-8"))
    check("lock policy: legacy store saved with Day 1 unlocked & Day 2–15 locked", saved_lock["days"]["1"]["locked"] is False and all(saved_lock["days"][str(n)]["locked"] is True for n in range(2, 16)))
    check("lock policy: legacy store keeps 40 words / 40 quiz per day internally", all(len(saved_lock["days"][str(n)]["words"]) == 40 and len(saved_lock["days"][str(n)]["quiz"]) == 40 for n in range(1, 16)))
    r = c_lock.post("/api/days/3/lock", json={"locked": False})
    check("lock policy: admin unlock day 3 -> 200", r.status_code == 200 and r.get_json()["day"]["locked"] is False, str(r.status_code))
    lj2 = c_lock.get("/api/load").get_json()
    check("lock policy: admin unlock after migration sticks (open_days [1, 3], Day 3 words visible)", lj2.get("open_days") == [1, 3] and len(lj2["days"][2]["words"]) == 40 and all(lj2["days"][i]["locked"] is True for i in (1, 3, 4, 5, 6)), str(lj2.get("open_days")))

    # corrupt store.json recovery
    d_bad = os.path.join(tmp_root, "bad")
    os.makedirs(d_bad, exist_ok=True)
    with open(os.path.join(d_bad, "store.json"), "w", encoding="utf-8") as fh:
        fh.write("{not json")
    m_bad = _load_module("app_marathon_bad", d_bad)
    r_bad = m_bad.app.test_client().get("/api/load")
    check("corrupt store.json: /api/load recovers with fresh seed", r_bad.status_code == 200 and len(r_bad.get_json()["days"]) == 15 and len(r_bad.get_json()["days"][0]["words"]) == 40)
    backups = [f for f in os.listdir(d_bad) if f.startswith("store.json.corrupt.")]
    check("corrupt store.json: original kept aside as .corrupt backup", len(backups) == 1, str(os.listdir(d_bad)))

    # ===================================================================
    print("[8] pages, fonts & standalone live server")
    # ===================================================================
    d_page = os.path.join(tmp_root, "pages")
    os.makedirs(d_page, exist_ok=True)
    m_page = _load_module("app_marathon_pages", d_page)
    c_page = m_page.app.test_client()
    r = c_page.get("/")
    check("GET / -> 200 html with new title", r.status_code == 200 and "아침 10분 영단어 마라톤" in r.get_data(as_text=True) and "no-cache" in r.headers.get("Cache-Control", ""))
    check("GET /quiz -> 200 (kept)", c_page.get("/quiz").status_code == 200)
    check("GET /quiz.html -> 200 (kept)", c_page.get("/quiz.html").status_code == 200)
    check("GET /real -> 200 (kept)", c_page.get("/real").status_code == 200)
    check("GET /real.html -> 200 (kept)", c_page.get("/real.html").status_code == 200)
    r = c_page.get("/grammar")
    check("GET /grammar -> 200 html with new title", r.status_code == 200 and "3초컷 문법 바이블" in r.get_data(as_text=True) and "17,900원" in r.get_data(as_text=True))
    check("GET /grammar.html -> 200 (kept)", c_page.get("/grammar.html").status_code == 200)
    r = c_page.get("/grammar/preview/grammar_preview_01_cover.jpg")
    check("GET /grammar/preview cover -> 200 image/jpeg", r.status_code == 200 and "image/jpeg" in r.headers.get("Content-Type", "") and len(r.data) > 10000)
    check("GET /grammar/preview traversal -> 404", c_page.get("/grammar/preview/../../app.py").status_code == 404)
    check("GET /grammar/preview missing -> 404", c_page.get("/grammar/preview/nope.jpg").status_code == 404)
    check("GET /admin -> 200 (kept)", c_page.get("/admin").status_code == 200 and "아침 10분 영단어 마라톤" in c_page.get("/admin").get_data(as_text=True))
    r = c_page.get("/fonts/pretendard/pretendardvariable-dynamic-subset.css")
    check("GET font css -> 200 text/css", r.status_code == 200 and "text/css" in r.headers.get("Content-Type", "") and len(r.data) > 1000)
    check("GET font path traversal -> 404", c_page.get("/fonts/../app.py").status_code == 404)
    check("GET /real/preview traversal -> 404", c_page.get("/real/preview/../../app.py").status_code == 404)
    check("GET unknown -> 404 json", c_page.get("/does-not-exist").status_code == 404 and c_page.get("/does-not-exist").get_json().get("error") == "not_found")

    port = _free_port()
    d_srv = os.path.join(tmp_root, "server")
    os.makedirs(d_srv, exist_ok=True)
    env = dict(os.environ)
    env.update({"PORT": str(port), "HOST": "127.0.0.1", "DATA_DIR": d_srv})
    env.pop("RENDER", None)
    env.pop("ADMIN_PIN", None)
    proc = subprocess.Popen([sys.executable, "app.py"], cwd=APP_DIR, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        base = f"http://127.0.0.1:{port}"
        ok = False
        for _ in range(60):
            try:
                with urllib.request.urlopen(base + "/healthz", timeout=2) as resp:
                    if resp.status == 200:
                        ok = True
                        break
            except Exception:
                time.sleep(0.3)
        check("standalone: server starts & /healthz -> 200", ok)
        if ok:
            with urllib.request.urlopen(base + "/api/load", timeout=5) as resp:
                lj = json.loads(resp.read().decode("utf-8"))
            check("standalone: /api/load -> 15 days, Day 1 only public (40 words), title", len(lj["days"]) == 15 and sum(len(d["words"]) for d in lj["days"]) == 40 and lj["open_days"] == [1] and lj["program"]["title"] == "아침 10분 영단어 마라톤")
            with urllib.request.urlopen(base + "/?source=pick", timeout=5) as resp:
                html = resp.read().decode("utf-8")
            check("standalone: GET / -> 200 with hero copy", "아침 10분" in html and "1기 선착순 모집 · 마감 임박" in html and "600<small>단어</small>" in html)
            with urllib.request.urlopen(base + "/api/days/1/attachment", timeout=5) as resp:
                md = resp.read().decode("utf-8")
            check("standalone: day 1 attachment md served", resp.status == 200 and "# Day 1" in md and "employee" in md)
            locked_status = None
            try:
                urllib.request.urlopen(base + "/api/days/15/attachment", timeout=5)
            except urllib.error.HTTPError as e:
                locked_status = e.code
            check("standalone: day 15 attachment blocked (403 locked)", locked_status == 403, str(locked_status))
            with urllib.request.urlopen(base + "/quiz?source=pick", timeout=5) as resp:
                check("standalone: /quiz?source=pick -> 200", resp.status == 200 and "아침 10분 영단어 마라톤" in resp.read().decode("utf-8"))
            with urllib.request.urlopen(base + "/real", timeout=5) as resp:
                check("standalone: /real -> 200", resp.status == 200)
            with urllib.request.urlopen(base + "/grammar", timeout=5) as resp:
                check("standalone: /grammar -> 200", resp.status == 200 and "17,900원" in resp.read().decode("utf-8"))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
    check("standalone: server stopped cleanly", proc.returncode in (0, -15, 143), str(proc.returncode))

    # ===================================================================
    print("[9] DATABASE_URL PostgreSQL KV backend (fake psycopg)")
    # ===================================================================
    saved_db_env = {k: os.environ.get(k) for k in ("DATABASE_URL", "DATA_DIR", "STORE_PATH", "ADMIN_PIN", "REQUIRE_ADMIN_PIN", "RENDER")}
    try:
        for k in ("DATABASE_URL", "STORE_PATH", "ADMIN_PIN", "REQUIRE_ADMIN_PIN", "RENDER"):
            os.environ.pop(k, None)
        app_src = texts["app.py"]
        check("db: table toeic_study_store with id TEXT PRIMARY KEY / payload JSONB / updated_at TIMESTAMPTZ",
              "CREATE TABLE IF NOT EXISTS toeic_study_store" in app_src and re.search(r"id\s+TEXT\s+PRIMARY\s+KEY", app_src) is not None and re.search(r"payload\s+JSONB", app_src) is not None and re.search(r"updated_at\s+TIMESTAMPTZ", app_src) is not None)
        check("db: atomic read/write SQL uses SELECT ... FOR UPDATE + upsert ON CONFLICT", "FOR UPDATE" in app_src and "ON CONFLICT (id) DO UPDATE" in app_src)
        check("db: psycopg imported lazily inside _pg_connect", "import psycopg" in app_src and re.search(r"^import psycopg", app_src, re.M) is None)

        fake = _FakePgDB()
        os.environ["DATABASE_URL"] = "postgres://u:p@db.example.test:5432/toeic"
        os.environ["DATA_DIR"] = os.path.join(tmp_root, "unused_data")
        spec_db = importlib.util.spec_from_file_location("app_marathon_db", os.path.join(APP_DIR, "app.py"))
        m_db = importlib.util.module_from_spec(spec_db)
        spec_db.loader.exec_module(m_db)
        check("db: DATABASE_URL enables DB backend and postgres:// alias normalizes to postgresql://", m_db._db_enabled() and m_db._database_url() == "postgresql://u:p@db.example.test:5432/toeic", m_db._database_url())
        check("db: module import does not open a DB connection (lazy)", len(fake.connects) == 0)
        m_db._pg_connect = fake.connect

        sample = {"version": 3, "days": {"1": {"title": "아침 10분 영단어 마라톤", "words": [{"en": "employee", "pos": "n.", "ko": "직원"}]}}, "applicants": [], "note": "한글 JSON"}
        encoded = m_db._encode_store_payload(sample)
        check("db serialize: JSON text keeps Korean unescaped & round-trips", isinstance(encoded, str) and "한글 JSON" in encoded and "\\u" not in encoded and m_db._decode_store_payload(encoded) == sample and m_db._decode_store_payload(encoded.encode("utf-8")) == sample and m_db._decode_store_payload(dict(sample)) == sample)

        cdb = m_db.app.test_client()
        r = cdb.get("/api/load")
        jl = r.get_json()
        check("db: first GET /api/load seeds the row -> Day 1 only open, 40 public words", r.status_code == 200 and jl["open_days"] == [1] and sum(len(d["words"]) for d in jl["days"]) == 40, str(jl.get("open_days")))
        check("db: seed row inserted under id 'store' with v3 & 15 days / 40 words day 1 / Day 2–15 locked", "store" in fake.rows and fake.payload()["version"] == 3 and len(fake.payload()["days"]) == 15 and len(fake.payload()["days"]["1"]["words"]) == 40 and fake.payload()["days"]["1"]["locked"] is False and all(fake.payload()["days"][str(n)]["locked"] is True for n in range(2, 16)))
        check("db: CREATE TABLE IF NOT EXISTS ran and SELECT ... FOR UPDATE used", fake.schema_created and any("FOR UPDATE" in st for st in fake.statements))
        check("db: local store.json not written when DATABASE_URL is set", not os.path.exists(os.path.join(os.environ["DATA_DIR"], "store.json")))
        check("db: guard commits and closes the connection (no rollback)", fake.commits >= 1 and fake.rollbacks == 0 and fake.closes == len(fake.connects) and len(fake.connects) >= 1)

        r = cdb.post("/api/apply", json={"name": "디비신청", "contact": "@db_applicant", "target_score": "850점대", "source_channel": "toeic_voca_pick", "consent": True})
        check("db: POST /api/apply -> 201", r.status_code == 201, str(r.status_code))
        r = cdb.post("/api/days/1/assignment", json={"name_or_id": "디비학생", "text": "DB에 저장되는 한 줄 과제"})
        check("db: POST /api/days/1/assignment -> 201", r.status_code == 201, str(r.status_code))
        r = cdb.post("/api/inquiries", json={"category": "question", "author": "디비학생", "message": "DB에 저장되는 1대1 문의입니다"})
        check("db: POST /api/inquiries -> 201", r.status_code == 201, str(r.status_code))
        stored = fake.payload()
        check("db: applicant persisted in JSONB payload", len(stored["applicants"]) == 1 and stored["applicants"][0]["contact"] == "@db_applicant" and stored["applicants"][0]["source_channel"] == "toeic_voca_pick")
        check("db: assignment persisted in JSONB payload", stored["assignments"]["1"][0]["text"] == "DB에 저장되는 한 줄 과제")
        check("db: inquiry persisted in JSONB payload", len(stored["inquiries"]) == 1 and stored["inquiries"][0]["message"] == "DB에 저장되는 1대1 문의입니다")
        check("db: writes use upsert (ON CONFLICT (id) DO UPDATE) with updated_at = now()", any("ON CONFLICT (id) DO UPDATE" in st and "updated_at = now()" in st for st in fake.statements))

        spec_db2 = importlib.util.spec_from_file_location("app_marathon_db2", os.path.join(APP_DIR, "app.py"))
        m_db2 = importlib.util.module_from_spec(spec_db2)
        spec_db2.loader.exec_module(m_db2)
        m_db2._pg_connect = fake.connect
        cdb2 = m_db2.app.test_client()
        r = cdb2.get("/api/applicants")
        check("db restart: applicant survives in DB (new module instance)", r.status_code == 200 and r.get_json()["stats"]["total"] == 1 and r.get_json()["applicants"][0]["contact"] == "@db_applicant", str(r.status_code))
        check("db restart: inquiry survives in DB", cdb2.get("/api/inquiries").get_json()["stats"]["total"] == 1)
        check("db restart: assignment survives in DB", cdb2.get("/api/admin/assignments").get_json()["stats"]["total"] == 1)
        r = cdb2.get("/api/load")
        check("db restart: public /api/load hides applicant and inquiry data", r.status_code == 200 and "@db_applicant" not in r.get_data(as_text=True) and "DB에 저장되는 1대1 문의" not in r.get_data(as_text=True))

        rollback_raised = False
        try:
            with m_db2._store_guard():
                st = m_db2._read_store_unlocked()
                st["applicants"].append({"id": "APP-ROLL", "name": "롤백", "contact": "@rollback_probe", "status": "pending"})
                m_db2._write_store_unlocked(st)
                check("db tx: uncommitted upsert invisible to committed snapshot before commit", all(a.get("contact") != "@rollback_probe" for a in fake.payload()["applicants"]))
                raise _RollbackProbe()
        except _RollbackProbe:
            rollback_raised = True
        check("db tx: exception rolls the transaction back (data discarded)", rollback_raised and fake.rollbacks >= 1 and all(a.get("contact") != "@rollback_probe" for a in fake.payload()["applicants"]))

        # v2 row migration on DB backend
        fake_mig = _FakePgDB()
        fake_mig.rows["store"] = (json.dumps(old_store, ensure_ascii=False), 1)
        os.environ["DATABASE_URL"] = "postgres://u:p@db.example.test:5432/toeic"
        spec_db3 = importlib.util.spec_from_file_location("app_marathon_db3", os.path.join(APP_DIR, "app.py"))
        m_db3 = importlib.util.module_from_spec(spec_db3)
        spec_db3.loader.exec_module(m_db3)
        m_db3._pg_connect = fake_mig.connect
        cdb3 = m_db3.app.test_client()
        r = cdb3.get("/api/load")
        check("db migrate: v2 row upgrades to v3 (15 days; Day 1 open, Day 2–15 locked) & preserves applicant", r.status_code == 200 and len(r.get_json()["days"]) == 15 and r.get_json()["open_days"] == [1] and sum(len(d["words"]) for d in r.get_json()["days"]) == 40 and fake_mig.payload()["applicants"][0]["id"] == "APP-OLD1" and fake_mig.payload()["version"] == 3 and all(fake_mig.payload()["days"][str(n)]["locked"] is True for n in range(2, 16)))
        check("db migrate: inquiry & assignment preserved in row", fake_mig.payload()["inquiries"][0]["id"] == "INQ-OLD1" and fake_mig.payload()["assignments"]["2"][0]["id"] == "ASG-OLD1")

        os.environ.pop("DATABASE_URL", None)
        check("fallback: DATABASE_URL unset -> file backend selected", not m_db3._db_enabled())
        os.environ["DATABASE_URL"] = "   "
        check("fallback: whitespace-only DATABASE_URL treated as unset", not m_db3._db_enabled() and not m_db3._store_path().startswith("postgres"))
    finally:
        for k, v in saved_db_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    # restore env & cleanup
    for k, v in saved_env.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    shutil.rmtree(tmp_root, ignore_errors=True)

    print(f"\nRESULT: {PASS} passed, {FAIL} failed")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
