"""아침 10분 영단어 마라톤 · 1기 — Flask backend

Standalone:
    python3 app.py
    -> http://127.0.0.1:5000/        (학생용 랜딩 + 자료실)
    -> http://127.0.0.1:5000/quiz    (3초컷 함정 모의고사 · ?source=pick|moigosa)
    -> http://127.0.0.1:5000/admin   (운영 콘솔)

Pickle mini-app hosting:
    imported as `app` (Flask). The page calls `fetch("api/...")` with relative paths.
    `GET /api/load` returns only public material (never applicants' personal data).

Data:
    DATABASE_URL env var (PostgreSQL — Supabase / Neon free tier) — when set, the
    whole store JSON is kept in the single KV table `toeic_study_store`
    (`id TEXT PRIMARY KEY, payload JSONB, updated_at TIMESTAMPTZ`, row id
    `store`). Reads use `SELECT ... FOR UPDATE` and writes use an upsert inside
    one transaction, so the read-modify-write cycle is atomic. The table is
    created on first use. psycopg is imported lazily only in this mode.
    Otherwise (DATABASE_URL unset) the local store.json is used exactly as before:
    STORE_PATH env var (public cloud / external disk) — either the store.json file
    path (".../store.json") or a mount directory (".../store.json" is appended).
    Otherwise DATA_DIR env var (Pickle mini-app hosting) -> <DATA_DIR>/store.json,
    otherwise ./data/store.json next to this file.
    Local writes are atomic (temp file + os.replace) and guarded by a lock.
    Migration (v1 -> v2) and the Day 4–14 seed merge run identically for both
    backends because they operate on the decoded store dict.

Admin protection:
    ADMIN_PIN env var -> admin routes require header `X-Admin-Pin: <pin>`
    (constant-time comparison). In a shared mini-app the runtime adds
    `X-User-Role`; non-owner roles are refused.
    Public cloud safety: when the app is served by gunicorn (Procfile/Render/
    Railway/...) or a PaaS env var is present, admin routes FAIL CLOSED with
    503 `admin_pin_not_configured` unless ADMIN_PIN is set. An explicit
    `REQUIRE_ADMIN_PIN=1|0` env var overrides that detection. Local standalone
    runs and Pickle mini-app hosting keep the old open-without-PIN behaviour.

Health check:
    GET /healthz -> 200 {"ok": true, "status": "ok"} (no auth, no store read).
"""

from __future__ import annotations

import base64
import binascii
import copy
import hmac
import io
import json
import os
import re
import secrets
import sys
import tempfile
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from flask import Flask, jsonify, request, send_file

APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)
from seed_days import build_seed_days as _build_seed_days  # noqa: E402

KST = timezone(timedelta(hours=9))
TOTAL_DAYS = 15
WORDS_PER_DAY = 40
TOTAL_WORDS = TOTAL_DAYS * WORDS_PER_DAY  # 600
ALLOWED_STATUSES = ("pending", "paid", "approved")
STATUS_LABELS = {"pending": "접수", "paid": "입금 확인", "approved": "승인 완료"}
# Inflow channel: which Instagram account brought the applicant in.
ALLOWED_SOURCES = ("toeic_voca_pick", "voca_moigosa", "other")
SOURCE_LABELS = {
    "toeic_voca_pick": "@toeic.voca.pick",
    "voca_moigosa": "@voca.moigosa",
    "other": "기타 / 지인 추천",
}
SOURCE_ALIASES = {
    "toeic_voca_pick": "toeic_voca_pick",
    "@toeic.voca.pick": "toeic_voca_pick",
    "toeic.voca.pick": "toeic_voca_pick",
    "voca_moigosa": "voca_moigosa",
    "@voca.moigosa": "voca_moigosa",
    "voca.moigosa": "voca_moigosa",
    "other": "other",
    "기타": "other",
    "기타 / 지인 추천": "other",
    "기타/지인 추천": "other",
}
DEFAULT_SOURCE = "other"
MAX_ATTACHMENT_BYTES = 110_000
MAX_NOTE_CHARS = 20_000
MAX_QUESTIONS = 40
MAX_ASSIGN_CHARS = 300
MAX_NAME_CHARS = 40
ALLOWED_SECTIONS = ("warmup", "drill")
# Private 1:1 inquiries (question / improvement feedback / material request).
ALLOWED_INQUIRY_CATEGORIES = ("question", "feedback", "request")
INQUIRY_CATEGORY_LABELS = {
    "question": "질문",
    "feedback": "개선 건의",
    "request": "자료 요청",
}
INQUIRY_CATEGORY_ALIASES = {
    "question": "question",
    "질문": "question",
    "feedback": "feedback",
    "개선 건의": "feedback",
    "개선건의": "feedback",
    "건의": "feedback",
    "request": "request",
    "자료 요청": "request",
    "자료요청": "request",
}
ALLOWED_INQUIRY_STATUSES = ("new", "replied")
INQUIRY_STATUS_LABELS = {"new": "미답변", "replied": "답변 완료"}
MIN_INQUIRY_MESSAGE_CHARS = 5
MAX_INQUIRY_MESSAGE_CHARS = 500
MAX_INQUIRY_AUTHOR_CHARS = 40
MAX_INQUIRY_CONTACT_CHARS = 80
MAX_INQUIRY_REPLY_NOTE_CHARS = 1000
MAX_REQUEST_BYTES = 180 * 1024  # mini-app hosting caps request bodies at 192 KB
ALLOWED_MIME = {
    "application/pdf": ".pdf",
    "text/plain": ".txt",
    "text/markdown": ".md",
    "image/png": ".png",
    "image/jpeg": ".jpg",
}

# ---------------------------------------------------------------------------
# Seed content (also written to data/store.json so it ships pre-populated)
# ---------------------------------------------------------------------------

# 1기 카카오톡 오픈채팅방 (출석 인증 · 분위기방). 입금 안내는 별도로
# 카카오톡 채널 1:1 채팅(https://pf.kakao.com/_FxgJDX/chat)에서만 진행합니다.
OPEN_CHAT_URL = "https://open.kakao.com/o/sB0KSe2i"
OPEN_CHAT_LABEL = "1기 오픈채팅방 (출석 인증 · 분위기방)"

SEED_UPDATED_AT = "2026-12-21T22:25:00+09:00"
# Lock policy for the seed: Day 1 free preview, Day 2–15 locked for 1기 participants.
LOCK_POLICY = "day1_free"
OPEN_DAYS_LABEL = "Day 1 무료 맛보기 공개 · Day 2~15는 1기 참여자 전용 순차 오픈"


SEED = {
    "version": 3,
    "updated_at": SEED_UPDATED_AT,
    "program": {
        "title": "아침 10분 영단어 마라톤",
        "cohort": "1기",
        "tagline": "하루 40개 × 15일 = 600단어 — 전날 단어 40개를 받고, 다음 날 아침 눈 뜨면 바로 시험, 출석 체크로 작심삼일 컷",
        "duration_days": TOTAL_DAYS,
        "daily_questions": WORDS_PER_DAY,
        "daily_words": WORDS_PER_DAY,
        "total_questions": TOTAL_WORDS,
        "total_words": TOTAL_WORDS,
        "open_days_label": OPEN_DAYS_LABEL,
        "lock_policy": LOCK_POLICY,
        "enrollment_label": "1기 선착순 모집 · 마감 임박 · 스터디 단독 19,900원 / 69쪽 함정 노트 포함 24,900원 · 입금 안내는 카카오톡 채널 1:1 채팅으로",
        "open_chat_url": OPEN_CHAT_URL,
        "open_chat_label": OPEN_CHAT_LABEL,
        "handles": ["@voca.moigosa", "@toeic.voca.pick"],
    },
    # Day 1–15: 15일 × 40단어 = 600단어 (seed_days.py)
    "days": _build_seed_days(SEED_UPDATED_AT),
    "applicants": [],
    "assignments": {},
    "inquiries": [],
}


# ---------------------------------------------------------------------------
# Storage helpers
# ---------------------------------------------------------------------------

try:  # POSIX file lock; falls back to an in-process lock elsewhere
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None

_thread_lock = threading.Lock()


def _store_path() -> str:
    """Absolute path of store.json.

    Priority: STORE_PATH (file path ending in .json, or a mount directory) >
    DATA_DIR (Pickle mini-app hosting) > ./data next to this file.
    """
    sp = (os.environ.get("STORE_PATH") or "").strip()
    if sp:
        sp = os.path.expanduser(sp)
        if sp.lower().endswith(".json") or os.path.isfile(sp):
            return os.path.abspath(sp)
        return os.path.join(os.path.abspath(sp), "store.json")
    d = (os.environ.get("DATA_DIR") or "").strip()
    if d:
        return os.path.join(d, "store.json")
    return os.path.join(APP_DIR, "data", "store.json")


def _data_dir() -> str:
    """Directory holding store.json (and its lock/temp files)."""
    return os.path.dirname(_store_path()) or "."


def _now_iso() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")


# --- storage backend selection ---------------------------------------------
#
# DATABASE_URL set   -> PostgreSQL single KV table (free Supabase / Neon tier)
# DATABASE_URL unset -> local store.json via STORE_PATH / DATA_DIR / ./data

DB_TABLE = "toeic_study_store"
DB_ROW_ID = "store"
_DB_CREATE_SQL = (
    "CREATE TABLE IF NOT EXISTS toeic_study_store "
    "(id TEXT PRIMARY KEY, payload JSONB, updated_at TIMESTAMPTZ)"
)
_DB_SELECT_FOR_UPDATE_SQL = f"SELECT payload FROM {DB_TABLE} WHERE id = %s FOR UPDATE"
_DB_INSERT_SQL = (
    f"INSERT INTO {DB_TABLE} (id, payload, updated_at) VALUES (%s, %s::jsonb, now()) "
    "ON CONFLICT (id) DO NOTHING"
)
_DB_UPSERT_SQL = (
    f"INSERT INTO {DB_TABLE} (id, payload, updated_at) VALUES (%s, %s::jsonb, now()) "
    "ON CONFLICT (id) DO UPDATE SET payload = EXCLUDED.payload, updated_at = now()"
)

_db_local = threading.local()
_db_schema_lock = threading.Lock()
_db_schema_ready = False


def _database_url() -> str:
    """PostgreSQL connection string from DATABASE_URL, or "" when unset."""
    url = (os.environ.get("DATABASE_URL") or "").strip()
    if url.startswith("postgres://"):  # Heroku/Render-style alias accepted by libpq
        url = "postgresql://" + url[len("postgres://"):]
    return url


def _db_enabled() -> bool:
    """True when the PostgreSQL backend should be used instead of store.json."""
    return bool(_database_url())


def _pg_connect(dsn: str):
    """Open a PostgreSQL connection with psycopg 3 (lazy import).

    psycopg is imported only when DATABASE_URL is actually used, so the local
    store.json mode and Pickle mini-app hosting never need it installed.
    """
    try:
        import psycopg  # type: ignore
    except ImportError as exc:  # pragma: no cover - requirements.txt ships it
        raise RuntimeError(
            "DATABASE_URL이 설정되었지만 psycopg가 설치되어 있지 않습니다. "
            "pip install -r requirements.txt 를 실행하세요."
        ) from exc
    return psycopg.connect(dsn)


def _db_ensure_schema(conn) -> None:
    """Create the single KV table once per process (idempotent DDL)."""
    global _db_schema_ready
    if _db_schema_ready:
        return
    with _db_schema_lock:
        if _db_schema_ready:
            return
        with conn.cursor() as cur:
            cur.execute(_DB_CREATE_SQL)
        conn.commit()
        _db_schema_ready = True


def _db_conn():
    """Connection bound to the current thread inside _store_guard()."""
    conn = getattr(_db_local, "conn", None)
    if conn is None:
        raise RuntimeError("DATABASE_URL 저장소는 _store_guard() 안에서만 사용할 수 있습니다.")
    return conn


def _encode_store_payload(store: dict) -> str:
    """Serialize the store dict to JSON text for the JSONB column."""
    return json.dumps(store, ensure_ascii=False)


def _decode_store_payload(payload):
    """Decode a JSONB payload from psycopg (already a dict) or raw JSON text."""
    if isinstance(payload, (bytes, bytearray)):
        payload = payload.decode("utf-8")
    if isinstance(payload, str):
        return json.loads(payload)
    return payload


@contextmanager
def _store_guard():
    if _db_enabled():
        conn = _pg_connect(_database_url())
        prev = getattr(_db_local, "conn", None)
        _db_local.conn = conn
        try:
            _db_ensure_schema(conn)
            yield
            conn.commit()
        except BaseException:
            try:
                conn.rollback()
            except Exception:
                pass
            raise
        finally:
            _db_local.conn = prev
            try:
                conn.close()
            except Exception:
                pass
        return
    d = _data_dir()
    os.makedirs(d, exist_ok=True)
    if fcntl is not None:
        lock_path = os.path.join(d, "store.lock")
        fh = open(lock_path, "a+")
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            yield
        finally:
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            finally:
                fh.close()
    else:  # pragma: no cover
        with _thread_lock:
            yield


def _seed_store() -> dict:
    store = copy.deepcopy(SEED)
    store["updated_at"] = SEED_UPDATED_AT
    return store


def _write_store_unlocked(store: dict, touch: bool = True) -> None:
    if touch:
        store["updated_at"] = _now_iso()
    if _db_enabled():
        conn = _db_conn()
        with conn.cursor() as cur:
            cur.execute(_DB_UPSERT_SQL, (DB_ROW_ID, _encode_store_payload(store)))
        return
    d = _data_dir()
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="store.", suffix=".tmp", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(store, fh, ensure_ascii=False, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, _store_path())
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def _apply_store_defaults(store: dict) -> None:
    """Fill in keys older stores may lack (both file and DB backends)."""
    store.setdefault("days", {})
    store.setdefault("applicants", [])
    store.setdefault("assignments", {})
    if not isinstance(store.get("inquiries"), list):
        store["inquiries"] = []
    store.setdefault("program", copy.deepcopy(SEED["program"]))


def _read_db_store_unlocked() -> dict:
    """Read the store row from PostgreSQL inside _store_guard().

    The row is locked with SELECT ... FOR UPDATE so concurrent workers (or
    instances) serialize their read-modify-write cycles until commit.
    """
    conn = _db_conn()
    with conn.cursor() as cur:
        cur.execute(_DB_SELECT_FOR_UPDATE_SQL, (DB_ROW_ID,))
        row = cur.fetchone()
    if row is None:
        seed = _seed_store()
        with conn.cursor() as cur:
            # First run: insert the seed row. ON CONFLICT DO NOTHING makes two
            # concurrent first requests converge on a single row.
            cur.execute(_DB_INSERT_SQL, (DB_ROW_ID, _encode_store_payload(seed)))
            cur.execute(_DB_SELECT_FOR_UPDATE_SQL, (DB_ROW_ID,))
            row = cur.fetchone()
        if row is None:  # pragma: no cover - defensive
            return seed
    try:
        store = _decode_store_payload(row[0])
        if not isinstance(store, dict):
            raise ValueError("store root is not an object")
    except (TypeError, ValueError):
        # Unreadable payload: start again from the seed and overwrite the row.
        store = _seed_store()
        _write_store_unlocked(store, touch=False)
        return store
    _apply_store_defaults(store)
    migrated = _migrate_store_unlocked(store)
    merged = _merge_seed_content_unlocked(store)
    if migrated or merged:
        _write_store_unlocked(store, touch=False)
    return store


def _read_store_unlocked() -> dict:
    if _db_enabled():
        return _read_db_store_unlocked()
    path = _store_path()
    if not os.path.exists(path):
        store = _seed_store()
        _write_store_unlocked(store, touch=False)
        return store
    try:
        with open(path, "r", encoding="utf-8") as fh:
            store = json.load(fh)
        if not isinstance(store, dict):
            raise ValueError("store root is not an object")
    except (OSError, ValueError):
        # Keep the unreadable file aside and start again from the seed.
        try:
            os.replace(path, f"{path}.corrupt.{int(datetime.now(KST).timestamp())}")
        except OSError:
            pass
        store = _seed_store()
        _write_store_unlocked(store, touch=False)
        return store
    _apply_store_defaults(store)
    migrated = _migrate_store_unlocked(store)
    merged = _merge_seed_content_unlocked(store)
    if migrated or merged:
        _write_store_unlocked(store, touch=False)
    return store


def _week_of(day: int) -> int:
    """Day 1–5 → week 1, Day 6–10 → week 2, Day 11–15 → week 3 (40 → 200 → 400 → 600)."""
    return (day - 1) // 5 + 1


def _merge_seed_content_unlocked(store: dict) -> bool:
    """Backfill the Day 1–15 word-marathon curriculum into an existing v3 store.

    On first read each missing or empty day (no quiz / no words) is topped up
    from SEED while:
      - days the admin already gave content (``quiz`` and ``words`` non-empty) are kept;
      - a day cleared with DELETE /api/days/<n> (``cleared: True``) stays empty;
      - an existing day's lock state is preserved.
    Applicants, assignments and inquiries are never touched.
    """
    days_raw = store.get("days")
    if not isinstance(days_raw, dict):
        days_raw = {}
        store["days"] = days_raw
    changed = False
    for n in range(1, TOTAL_DAYS + 1):
        seed_day = SEED["days"].get(str(n))
        if not seed_day or not seed_day.get("quiz"):
            continue
        cur = days_raw.get(str(n))
        if isinstance(cur, dict) and cur.get("quiz") and cur.get("words"):
            continue  # admin-customised or already filled: keep as is
        if isinstance(cur, dict) and cur.get("cleared"):
            continue  # intentionally emptied via DELETE: leave empty
        merged_day = copy.deepcopy(seed_day)
        if isinstance(cur, dict):
            merged_day["locked"] = bool(cur.get("locked", seed_day.get("locked", False)))
        merged_day["day"] = n
        merged_day["week"] = _week_of(n)
        merged_day["upcoming"] = False
        days_raw[str(n)] = merged_day
        changed = True
    old_program = store.get("program") if isinstance(store.get("program"), dict) else {}
    if store.get("program") != SEED["program"]:
        store["program"] = copy.deepcopy(SEED["program"])
        changed = True
        # One-time lock policy upgrade: stores saved before the Day 1 free-preview
        # policy had every day unlocked. Lock Day 2–15 once; later admin unlocks
        # are kept because the stored program then carries lock_policy == LOCK_POLICY.
        if old_program.get("lock_policy") != LOCK_POLICY:
            for n in range(2, TOTAL_DAYS + 1):
                raw = days_raw.get(str(n))
                if isinstance(raw, dict) and raw.get("quiz") and not raw.get("cleared") and raw.get("locked") is not True:
                    raw["locked"] = True
                    changed = True
    if store.get("version") != SEED["version"]:
        store["version"] = SEED["version"]
        changed = True
    return changed


def _migrate_store_unlocked(store: dict) -> bool:
    """Upgrade an older store (v1/v2 grammar-trap study) to v3 — 아침 10분 영단어 마라톤.

    The product changed completely (14일 함정 챌린지 → 15일 600단어 마라톤), so the
    old Day content is replaced with the new Day 1–15 word seed. Applicants,
    assignments and inquiries are never touched.
    """
    try:
        ver = int(store.get("version") or 1)
    except (TypeError, ValueError):
        ver = 1
    if ver >= int(SEED.get("version") or 3):
        return False
    store["program"] = copy.deepcopy(SEED["program"])
    store["days"] = copy.deepcopy(SEED["days"])
    store["version"] = int(SEED.get("version") or 3)
    store["updated_at"] = SEED_UPDATED_AT
    return True


def _read_store() -> dict:
    with _store_guard():
        return _read_store_unlocked()


# ---------------------------------------------------------------------------
# Serialization helpers
# ---------------------------------------------------------------------------


def _public_attachment(att):
    if not isinstance(att, dict):
        return None
    if att.get("type") == "note":
        content = att.get("content") or ""
        return {
            "type": "note",
            "title": att.get("title") or "학습 노트",
            "filename": att.get("filename") or "study_note.md",
            "mime": "text/markdown",
            "size": att.get("size") or len(content.encode("utf-8")),
        }
    return {
        "type": "file",
        "title": att.get("title") or att.get("filename") or "첨부파일",
        "filename": att.get("filename") or "attachment",
        "mime": att.get("mime") or "application/octet-stream",
        "size": int(att.get("size") or 0),
    }


def _day_view(n: int, raw, admin: bool = False) -> dict:
    """One day's public (or admin) view. Locked days hide words, quiz and attachment."""
    raw = raw or {}
    quiz = []
    for i, q in enumerate(raw.get("quiz") or []):
        if not isinstance(q, dict):
            continue
        section = q.get("section") if q.get("section") in ALLOWED_SECTIONS else ("warmup" if i < 10 else "drill")
        direction = q.get("direction") if q.get("direction") in ("en2ko", "ko2en") else ""
        quiz.append(
            {
                "id": q.get("id") or f"d{n}q{i + 1}",
                "section": section,
                "trap": q.get("trap") or "",
                "stem": q.get("stem") or "",
                "options": list(q.get("options") or [])[:4],
                "answer": int(q.get("answer") or 0),
                "cut": q.get("cut") or "",
                "explain": q.get("explain") or "",
                "word": q.get("word") or "",
                "word_ko": q.get("word_ko") or "",
                "word_pos": q.get("word_pos") or "",
                "direction": direction,
            }
        )
    words = []
    for w in raw.get("words") or []:
        if not isinstance(w, dict):
            continue
        en = _text(w.get("en"))
        ko = _text(w.get("ko"))
        if not en and not ko:
            continue
        words.append({"en": en, "pos": _limit(w.get("pos"), 12), "ko": ko})
    has_content = len(quiz) > 0
    locked = bool(raw.get("locked", not has_content))
    show = admin or (not locked)
    visible_words = words if show else []
    note_md = ""
    att = raw.get("attachment")
    if isinstance(att, dict) and att.get("type") == "note":
        note_md = att.get("content") or ""
    if not note_md:
        note_md = raw.get("note_md") or ""
    return {
        "day": n,
        "week": _week_of(n),
        "topic": raw.get("topic") or "",
        "title": raw.get("title") or "",
        "summary": raw.get("summary") or "",
        "locked": locked,
        "unlocked": (not locked) and has_content,
        "upcoming": bool(raw.get("upcoming", not has_content)),
        "has_content": has_content,
        "assignment_prompt": (raw.get("assignment_prompt") or "") if show else "",
        "note_md": note_md if show else "",
        "has_attachment": bool(raw.get("attachment")) if show else False,
        "attachment": _public_attachment(raw.get("attachment")) if show else None,
        "words": visible_words,
        "word_count": len(visible_words),
        "quiz": quiz if show else [],
        "question_count": len(quiz),
        "warmup_count": sum(1 for q in quiz if q["section"] == "warmup"),
        "drill_count": sum(1 for q in quiz if q["section"] == "drill"),
        "updated_at": raw.get("updated_at") or "",
    }


def _public_days(store: dict) -> list:
    days_raw = store.get("days") or {}
    return [_day_view(n, days_raw.get(str(n)), admin=False) for n in range(1, TOTAL_DAYS + 1)]


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


def _text(v) -> str:
    if v is None:
        return ""
    return str(v).strip()


def _limit(v, max_len: int) -> str:
    return _text(v)[:max_len]


def _safe_filename(name) -> str:
    name = _text(name).replace("\\", "/").split("/")[-1]
    name = re.sub(r'[\x00-\x1f\x7f"<>:|?*]', "", name).strip(". ")
    return name[:100]


def _safe_qid(v, fallback: str) -> str:
    qid = _text(v)
    if re.fullmatch(r"[A-Za-z0-9_-]{1,24}", qid):
        return qid
    return fallback


def _err(code: int, error: str, message: str, fields=None):
    body = {"ok": False, "error": error, "message": message}
    if fields:
        body["fields"] = fields
    return jsonify(body), code


_PAAS_ENV_KEYS = ("RENDER", "RENDER_SERVICE_ID", "RAILWAY_ENVIRONMENT", "DYNO", "FLY_APP_NAME", "K_SERVICE")


def _admin_pin() -> str:
    """Configured ADMIN_PIN (whitespace/newline from dashboards trimmed), or ""."""
    return (os.environ.get("ADMIN_PIN") or "").strip()


def _require_admin_pin() -> bool:
    """True when admin access must be refused unless ADMIN_PIN is configured.

    Explicit REQUIRE_ADMIN_PIN=1/0 wins. Otherwise fail closed on public
    hosting (gunicorn from the Procfile, Render, Railway, Heroku, Fly, Cloud
    Run). Pickle mini-app hosting and local `python3 app.py` are not detected
    as public hosting, so the existing open-without-PIN behaviour is kept.
    """
    flag = (os.environ.get("REQUIRE_ADMIN_PIN") or "").strip().lower()
    if flag in ("1", "true", "yes", "on"):
        return True
    if flag in ("0", "false", "no", "off"):
        return False
    sw = str(request.environ.get("SERVER_SOFTWARE") or "").strip().lower()
    if sw.startswith("gunicorn"):
        return True
    return any(os.environ.get(k) for k in _PAAS_ENV_KEYS)


def _admin_guard():
    """None when allowed; otherwise an error response tuple."""
    role = request.headers.get("X-User-Role")
    if role and role != "owner":
        return _err(403, "forbidden", "관리자만 사용할 수 있는 기능입니다.")
    pin = _admin_pin()
    if pin:
        given = (request.headers.get("X-Admin-Pin") or "").strip()
        # Compare UTF-8 bytes: hmac.compare_digest raises TypeError on non-ASCII str.
        if not given or not hmac.compare_digest(given.encode("utf-8"), pin.encode("utf-8")):
            return _err(401, "pin_required", "관리자 PIN이 필요합니다.")
        return None
    if _require_admin_pin():
        return _err(
            503,
            "admin_pin_not_configured",
            "서버에 ADMIN_PIN 환경변수가 설정되지 않아 관리자 기능이 잠겨 있습니다.",
        )
    return None


def _warn_missing_admin_pin() -> None:
    """Log once at import when a public server would start with admin locked."""
    if _admin_pin():
        return
    flag = (os.environ.get("REQUIRE_ADMIN_PIN") or "").strip().lower()
    if flag in ("0", "false", "no", "off"):
        return
    if flag in ("1", "true", "yes", "on") or any(os.environ.get(k) for k in _PAAS_ENV_KEYS):
        print(
            "[toeic-study] WARNING: ADMIN_PIN is not set - admin routes are locked (fail closed). "
            "Set ADMIN_PIN in the hosting environment.",
            file=sys.stderr,
        )


_warn_missing_admin_pin()


def _source_key(value) -> str:
    """Canonical source_channel key for a submitted value, or "" when unknown."""
    raw = re.sub(r"\s+", " ", _text(value)).lower()
    if not raw:
        return ""
    return SOURCE_ALIASES.get(raw, raw if raw in ALLOWED_SOURCES else "")


def _applicant_source(a: dict) -> str:
    """Channel bucket of a stored applicant; legacy records without one count as 기타."""
    key = _source_key(a.get("source_channel"))
    return key or DEFAULT_SOURCE


def _source_stats(apps: list) -> dict:
    """Per-inflow-channel totals: applicants, confirmed (paid/approved), conversion."""
    out = {}
    total_all = len(apps)
    for key in ALLOWED_SOURCES:
        rows = [a for a in apps if _applicant_source(a) == key]
        total = len(rows)
        counts = {"pending": 0, "paid": 0, "approved": 0}
        for a in rows:
            st = a.get("status") if a.get("status") in counts else "pending"
            counts[st] += 1
        confirmed = counts["paid"] + counts["approved"]
        out[key] = {
            "key": key,
            "label": SOURCE_LABELS[key],
            "total": total,
            "pending": counts["pending"],
            "paid": counts["paid"],
            "approved": counts["approved"],
            "confirmed": confirmed,
            "confirm_rate": round(confirmed * 100 / total, 1) if total else 0.0,
            "share": round(total * 100 / total_all, 1) if total_all else 0.0,
        }
    return out


def _applicant_view(a: dict) -> dict:
    """Admin-facing applicant row with a canonical source_channel and its label."""
    row = dict(a)
    key = _applicant_source(a)
    row["source_channel"] = key
    row["source_label"] = SOURCE_LABELS[key]
    return row


def _applicant_stats(apps: list) -> dict:
    total = len(apps)
    counts = {"pending": 0, "paid": 0, "approved": 0}
    for a in apps:
        st = a.get("status") if a.get("status") in counts else "pending"
        counts[st] += 1
    confirmed = counts["paid"] + counts["approved"]
    today = _now_iso()[:10]
    return {
        "total": total,
        "pending": counts["pending"],
        "paid": counts["paid"],
        "approved": counts["approved"],
        "confirmed": confirmed,
        "confirm_rate": round(confirmed * 100 / total, 1) if total else 0.0,
        "approve_rate": round(counts["approved"] * 100 / total, 1) if total else 0.0,
        "today": sum(1 for a in apps if str(a.get("created_at") or "").startswith(today)),
        "by_source": _source_stats(apps),
    }


def _new_applicant_id(apps: list) -> str:
    used = {a.get("id") for a in apps}
    while True:
        cid = "APP-" + secrets.token_hex(2).upper()
        if cid not in used:
            return cid


def _inquiry_category_key(value) -> str:
    """Canonical inquiry category key, or "" when unknown."""
    raw = re.sub(r"\s+", " ", _text(value)).lower()
    if not raw:
        return ""
    if raw in INQUIRY_CATEGORY_ALIASES:
        return INQUIRY_CATEGORY_ALIASES[raw]
    return raw if raw in ALLOWED_INQUIRY_CATEGORIES else ""


def _inquiry_category(inq: dict) -> str:
    return _inquiry_category_key(inq.get("category")) or "question"


def _inquiry_view(inq: dict) -> dict:
    """Admin-facing inquiry row with canonical category and status labels."""
    cat = _inquiry_category(inq)
    st = inq.get("status") if inq.get("status") in ALLOWED_INQUIRY_STATUSES else "new"
    return {
        "id": inq.get("id") or "",
        "category": cat,
        "category_label": INQUIRY_CATEGORY_LABELS[cat],
        "author": inq.get("author") or "익명",
        "contact": inq.get("contact") or "",
        "message": inq.get("message") or "",
        "status": st,
        "status_label": INQUIRY_STATUS_LABELS[st],
        "reply_note": inq.get("reply_note") or "",
        "created_at": inq.get("created_at") or "",
        "updated_at": inq.get("updated_at") or "",
        "replied_at": inq.get("replied_at") or "",
    }


def _inquiry_stats(inqs: list) -> dict:
    total = 0
    counts = {"new": 0, "replied": 0}
    by_category = {
        key: {"label": INQUIRY_CATEGORY_LABELS[key], "total": 0, "new": 0, "replied": 0}
        for key in ALLOWED_INQUIRY_CATEGORIES
    }
    today = _now_iso()[:10]
    today_count = 0
    for q in inqs or []:
        if not isinstance(q, dict):
            continue
        st = q.get("status") if q.get("status") in counts else "new"
        cat = _inquiry_category(q)
        total += 1
        counts[st] += 1
        by_category[cat]["total"] += 1
        by_category[cat][st] += 1
        if str(q.get("created_at") or "").startswith(today):
            today_count += 1
    return {
        "total": total,
        "new": counts["new"],
        "replied": counts["replied"],
        "today": today_count,
        "by_category": by_category,
    }


def _new_inquiry_id(inqs: list) -> str:
    used = {q.get("id") for q in inqs if isinstance(q, dict)}
    while True:
        iid = "INQ-" + secrets.token_hex(2).upper()
        if iid not in used:
            return iid


# ---------------------------------------------------------------------------
# Flask app
# ---------------------------------------------------------------------------

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
try:  # Flask >= 2.2
    app.json.ensure_ascii = False
except Exception:  # pragma: no cover
    app.config["JSON_AS_ASCII"] = False


@app.after_request
def _response_headers(resp):
    if request.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    return resp


@app.errorhandler(404)
def _handle_404(_e):
    return _err(404, "not_found", "요청한 리소스를 찾을 수 없습니다.")


@app.errorhandler(405)
def _handle_405(_e):
    return _err(405, "method_not_allowed", "허용되지 않은 요청 방식입니다.")


@app.errorhandler(413)
def _handle_413(_e):
    return _err(413, "payload_too_large", "요청 용량이 너무 큽니다. 첨부파일은 110KB 이하로 올려주세요.")


# --- health check ----------------------------------------------------------


@app.get("/healthz")
def healthz():
    """Lightweight liveness probe for Render/Railway/load balancers (no auth, no store read)."""
    return jsonify(ok=True, status="ok"), 200


# --- pages -----------------------------------------------------------------


def _serve_html(name: str):
    path = os.path.join(APP_DIR, name)
    if not os.path.exists(path):
        return _err(404, "not_found", "페이지를 찾을 수 없습니다.")
    resp = send_file(path, mimetype="text/html; charset=utf-8", max_age=0)
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.get("/")
def page_index():
    return _serve_html("index.html")


@app.get("/admin")
@app.get("/admin.html")
def page_admin():
    return _serve_html("admin.html")


@app.get("/quiz")
@app.get("/quiz.html")
def page_quiz():
    """3초컷 함정 모의고사 (same-domain page; ?source=pick|moigosa theme switch runs client-side)."""
    return _serve_html("quiz.html")


@app.get("/real")
@app.get("/real.html")
def page_real():
    """@toeic.real.pick 전용 랜딩 & 《토익 LC/RC 3초컷 실전 바이블》 전자책 판매 페이지."""
    return _serve_html("real.html")


@app.get("/grammar")
@app.get("/grammar.html")
def page_grammar():
    """@toeic.grammar.pick 전용 랜딩 & 《토익 파트 5 800·900 3초컷 문법 바이블》 전자책 판매 페이지."""
    return _serve_html("grammar.html")


REAL_PREVIEW_MIMETYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


@app.get("/real/preview/<path:filename>")
def page_real_preview(filename: str):
    """Book sample page images for /real (same-domain, no external requests)."""
    base = os.path.realpath(os.path.join(APP_DIR, "real_assets"))
    path = os.path.realpath(os.path.join(base, filename))
    if not path.startswith(base + os.sep) or not os.path.isfile(path):
        return _err(404, "not_found", "미리보기 이미지를 찾을 수 없습니다.")
    ext = os.path.splitext(path)[1].lower()
    if ext not in REAL_PREVIEW_MIMETYPES:
        return _err(404, "not_found", "미리보기 이미지를 찾을 수 없습니다.")
    resp = send_file(path, mimetype=REAL_PREVIEW_MIMETYPES[ext], max_age=60 * 60 * 24 * 7)
    resp.headers["Cache-Control"] = "public, max-age=604800"
    return resp


@app.get("/grammar/preview/<path:filename>")
def page_grammar_preview(filename: str):
    """Book sample page images for /grammar (same-domain, no external requests)."""
    base = os.path.realpath(os.path.join(APP_DIR, "grammar_assets"))
    path = os.path.realpath(os.path.join(base, filename))
    if not path.startswith(base + os.sep) or not os.path.isfile(path):
        return _err(404, "not_found", "미리보기 이미지를 찾을 수 없습니다.")
    ext = os.path.splitext(path)[1].lower()
    if ext not in REAL_PREVIEW_MIMETYPES:
        return _err(404, "not_found", "미리보기 이미지를 찾을 수 없습니다.")
    resp = send_file(path, mimetype=REAL_PREVIEW_MIMETYPES[ext], max_age=60 * 60 * 24 * 7)
    resp.headers["Cache-Control"] = "public, max-age=604800"
    return resp


FONT_MIMETYPES = {
    ".css": "text/css",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
}


@app.get("/fonts/<path:filename>")
def page_font(filename: str):
    """Self-hosted Pretendard webfont files (pages make zero external network requests)."""
    fonts_dir = os.path.realpath(os.path.join(APP_DIR, "fonts"))
    path = os.path.realpath(os.path.join(fonts_dir, filename))
    if not path.startswith(fonts_dir + os.sep) or not os.path.isfile(path):
        return _err(404, "not_found", "글꼴 파일을 찾을 수 없습니다.")
    mimetype = FONT_MIMETYPES.get(os.path.splitext(path)[1].lower(), "application/octet-stream")
    resp = send_file(path, mimetype=mimetype, max_age=60 * 60 * 24 * 30)
    resp.headers["Cache-Control"] = "public, max-age=2592000"
    return resp


# --- public read API -------------------------------------------------------


@app.get("/api/load")
def api_load():
    store = _read_store()
    days = _public_days(store)
    program = store.get("program") or SEED["program"]
    return jsonify(program=program, days=days, open_days=[d["day"] for d in days if d["unlocked"]])


@app.get("/api/days")
def api_days():
    store = _read_store()
    return jsonify(days=_public_days(store))


@app.get("/api/days/<int:day>")
def api_day_get(day: int):
    if not (1 <= day <= TOTAL_DAYS):
        return _err(404, "not_found", "Day 번호는 1~15 사이입니다.")
    store = _read_store()
    raw = (store.get("days") or {}).get(str(day))
    return jsonify(day=_day_view(day, raw, admin=False))


@app.get("/api/days/<int:day>/attachment")
def api_day_attachment(day: int):
    if not (1 <= day <= TOTAL_DAYS):
        return _err(404, "not_found", "Day 번호는 1~15 사이입니다.")
    store = _read_store()
    raw = (store.get("days") or {}).get(str(day))
    if not raw or not raw.get("attachment"):
        return _err(404, "not_found", "이 Day에는 내려받을 자료가 없습니다.")
    if raw.get("locked"):
        return _err(403, "locked", "아직 공개되지 않은 Day의 자료입니다.")
    att = raw["attachment"]
    if att.get("type") == "note":
        content = att.get("content") or ""
        buf = io.BytesIO(content.encode("utf-8"))
        filename = _safe_filename(att.get("filename")) or f"Day{day}_study_note.md"
        return send_file(
            buf,
            mimetype="text/markdown; charset=utf-8",
            as_attachment=True,
            download_name=filename,
            max_age=0,
        )
    try:
        blob = base64.b64decode(att.get("data") or "")
    except (binascii.Error, ValueError):
        return _err(500, "corrupt_attachment", "첨부파일을 읽을 수 없습니다.")
    filename = _safe_filename(att.get("filename")) or f"Day{day}_attachment"
    return send_file(
        io.BytesIO(blob),
        mimetype=att.get("mime") or "application/octet-stream",
        as_attachment=True,
        download_name=filename,
        max_age=0,
    )


# --- public write: daily assignment (attendance stamp) ---------------------


def _new_assignment_id(store_assign: dict) -> str:
    used = set()
    for recs in (store_assign or {}).values():
        if isinstance(recs, list):
            for r in recs:
                if isinstance(r, dict) and r.get("id"):
                    used.add(r.get("id"))
    while True:
        aid = "ASG-" + secrets.token_hex(2).upper()
        if aid not in used:
            return aid


@app.post("/api/days/<int:day>/assignment")
def api_day_assignment(day: int):
    """Student's 1-line daily assignment. Submitting it earns the day's attendance stamp."""
    if not (1 <= day <= TOTAL_DAYS):
        return _err(404, "not_found", "Day 번호는 1~15 사이입니다.")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _err(400, "invalid_json", "요청 형식이 올바르지 않습니다.")
    errors = {}
    text = re.sub(r"\s+", " ", _text(payload.get("text")))
    if not text:
        errors["text"] = "한 줄 과제를 입력해 주세요."
    elif len(text) > MAX_ASSIGN_CHARS:
        errors["text"] = f"한 줄 과제는 {MAX_ASSIGN_CHARS}자 이하로 입력해 주세요."
    name_or_id = _limit(payload.get("name_or_id"), MAX_NAME_CHARS)
    if errors:
        return _err(400, "validation_error", "입력 내용을 확인해 주세요.", errors)

    with _store_guard():
        store = _read_store_unlocked()
        days = store.get("days") or {}
        raw = days.get(str(day)) or {}
        has_content = bool(raw.get("quiz"))
        locked = bool(raw.get("locked", not has_content))
        if not has_content or locked:
            return _err(403, "locked", "아직 공개되지 않은 Day에는 과제를 제출할 수 없습니다.")
        asg_all = store.setdefault("assignments", {})
        recs = asg_all.setdefault(str(day), [])
        if not isinstance(recs, list):
            recs = []
            asg_all[str(day)] = recs
        now = _now_iso()
        rec = None
        updated = False
        if name_or_id and name_or_id != "익명":
            key = re.sub(r"[\s@]+", "", name_or_id).lower()
            for r in recs:
                if isinstance(r, dict) and re.sub(r"[\s@]+", "", str(r.get("name_or_id") or "")).lower() == key:
                    rec = r
                    break
        if rec is not None:
            rec["text"] = text
            rec["updated_at"] = now
            updated = True
        else:
            rec = {
                "id": _new_assignment_id(asg_all),
                "day": day,
                "name_or_id": name_or_id or "익명",
                "text": text,
                "created_at": now,
                "updated_at": now,
            }
            recs.append(rec)
        _write_store_unlocked(store)
        view = dict(rec)
    return (
        jsonify(
            ok=True,
            updated=updated,
            assignment=view,
            message=f"Day {day} 과제가 제출되어 출석 도장이 완료되었습니다.",
        ),
        200 if updated else 201,
    )


# --- admin: content --------------------------------------------------------


@app.get("/api/admin/days")
def api_admin_days():
    guard = _admin_guard()
    if guard is not None:
        return guard
    store = _read_store()
    days_raw = store.get("days") or {}
    return jsonify(
        ok=True,
        days=[_day_view(n, days_raw.get(str(n)), admin=True) for n in range(1, TOTAL_DAYS + 1)],
    )


@app.post("/api/days")
def api_day_save():
    guard = _admin_guard()
    if guard is not None:
        return guard
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _err(400, "invalid_json", "요청 본문이 올바른 JSON이 아닙니다.")
    try:
        n = int(payload.get("day"))
    except (TypeError, ValueError):
        n = 0
    if not (1 <= n <= TOTAL_DAYS):
        return _err(400, "invalid_day", "Day 번호는 1~15 사이여야 합니다.", {"day": "1~15 사이의 Day를 선택하세요."})

    errors = {}
    title = _text(payload.get("title"))
    if not title:
        errors["title"] = "주제 제목을 입력하세요."
    elif len(title) > 120:
        errors["title"] = "제목은 120자 이하로 입력하세요."
    topic = _limit(payload.get("topic"), 80)
    summary = _limit(payload.get("summary"), 400)
    assignment_prompt = _limit(payload.get("assignment_prompt"), MAX_ASSIGN_CHARS)

    quiz_in = payload.get("quiz")
    if not isinstance(quiz_in, list):
        quiz_in = []
        errors.setdefault("quiz", "문항 데이터가 필요합니다.")
    if not quiz_in:
        errors.setdefault("quiz", "문항을 최소 1개 입력하세요.")
    if len(quiz_in) > MAX_QUESTIONS:
        errors["quiz"] = f"문항은 최대 {MAX_QUESTIONS}개까지 저장할 수 있습니다."

    quiz_out = []
    for i, q in enumerate(quiz_in[:MAX_QUESTIONS]):
        if not isinstance(q, dict):
            errors[f"q{i}.stem"] = f"문항 {i + 1}의 형식이 올바르지 않습니다."
            continue
        stem = _text(q.get("stem"))
        if not stem:
            errors[f"q{i}.stem"] = f"문항 {i + 1}의 지문을 입력하세요."
        elif len(stem) > 500:
            errors[f"q{i}.stem"] = f"문항 {i + 1}의 지문은 500자 이하로 입력하세요."
        options_in = q.get("options") if isinstance(q.get("options"), list) else []
        options = []
        for k in range(4):
            opt = _text(options_in[k]) if k < len(options_in) else ""
            options.append(opt[:120])
        if any(not o for o in options):
            errors[f"q{i}.options"] = f"문항 {i + 1}의 보기 A–D를 모두 입력하세요."
        try:
            answer = int(q.get("answer"))
        except (TypeError, ValueError):
            answer = -1
        if not (0 <= answer <= 3):
            errors[f"q{i}.answer"] = f"문항 {i + 1}의 정답을 선택하세요."
        explain = _text(q.get("explain"))
        if not explain:
            errors[f"q{i}.explain"] = f"문항 {i + 1}의 빨간펜 해설을 입력하세요."
        elif len(explain) > 1200:
            errors[f"q{i}.explain"] = f"문항 {i + 1}의 해설은 1200자 이하로 입력하세요."
        section = _text(q.get("section")).lower()
        if section not in ALLOWED_SECTIONS:
            section = "warmup" if i < 10 else "drill"
        direction = _text(q.get("direction")).lower()
        if direction not in ("en2ko", "ko2en"):
            direction = ""
        quiz_out.append(
            {
                "id": _safe_qid(q.get("id"), f"d{n}q{i + 1}"),
                "section": section,
                "trap": _limit(q.get("trap"), 60),
                "stem": stem[:500],
                "options": options,
                "answer": answer if 0 <= answer <= 3 else 0,
                "cut": _limit(q.get("cut"), 160),
                "explain": explain[:1200],
                "word": _limit(q.get("word"), 60),
                "word_ko": _limit(q.get("word_ko"), 80),
                "word_pos": _limit(q.get("word_pos"), 12),
                "direction": direction,
            }
        )
    seen_ids = set()
    for i, q in enumerate(quiz_out):
        if q["id"] in seen_ids:
            q["id"] = f"d{n}q{i + 1}"
        seen_ids.add(q["id"])

    with _store_guard():
        store = _read_store_unlocked()
        days = store.setdefault("days", {})
        existing = days.get(str(n)) or {}
        new_att = existing.get("attachment")
        att_in = payload.get("attachment", {"keep": True})
        if att_in is None:
            new_att = None
        elif isinstance(att_in, dict):
            mode = att_in.get("type")
            if att_in.get("keep") is True or mode in (None, "keep"):
                pass  # keep existing attachment
            elif mode == "none":
                new_att = None
            elif mode == "note":
                content = str(att_in.get("content") or "").strip()
                att_title = _limit(att_in.get("title"), 80) or f"Day {n} 단어장"
                if not content:
                    errors["attachment"] = "정리 노트 내용을 입력하세요."
                elif len(content) > MAX_NOTE_CHARS:
                    errors["attachment"] = f"정리 노트는 {MAX_NOTE_CHARS:,}자 이하로 입력하세요."
                else:
                    new_att = {
                        "type": "note",
                        "title": att_title,
                        "filename": f"Day{n}_study_note.md",
                        "content": content,
                        "size": len(content.encode("utf-8")),
                    }
            elif mode == "file":
                filename = _safe_filename(att_in.get("filename"))
                mime = _text(att_in.get("mime")).lower().split(";")[0].strip()
                raw_b64 = _text(att_in.get("data"))
                if raw_b64.startswith("data:") and "," in raw_b64:
                    raw_b64 = raw_b64.split(",", 1)[1]
                raw_b64 = "".join(raw_b64.split())
                if not filename:
                    errors["attachment"] = "첨부할 파일 이름이 올바르지 않습니다."
                elif mime not in ALLOWED_MIME:
                    errors["attachment"] = "PDF, TXT, MD, PNG, JPG 파일만 첨부할 수 있습니다."
                elif not raw_b64:
                    errors["attachment"] = "첨부할 파일을 다시 선택해 주세요."
                else:
                    try:
                        blob = base64.b64decode(raw_b64, validate=True)
                    except (binascii.Error, ValueError):
                        blob = None
                        errors["attachment"] = "파일 데이터를 읽지 못했습니다. 다시 선택해 주세요."
                    if blob is not None:
                        if len(blob) == 0:
                            errors["attachment"] = "빈 파일은 첨부할 수 없습니다."
                        elif len(blob) > MAX_ATTACHMENT_BYTES:
                            errors["attachment"] = f"첨부파일은 {MAX_ATTACHMENT_BYTES // 1000}KB 이하만 올릴 수 있습니다."
                        else:
                            if not os.path.splitext(filename)[1]:
                                filename += ALLOWED_MIME[mime]
                            new_att = {
                                "type": "file",
                                "title": _limit(att_in.get("title"), 80) or filename,
                                "filename": filename,
                                "mime": mime,
                                "size": len(blob),
                                "data": base64.b64encode(blob).decode("ascii"),
                            }
            else:
                errors["attachment"] = "첨부 형식이 올바르지 않습니다."
        else:
            errors["attachment"] = "첨부 형식이 올바르지 않습니다."

        if errors:
            return _err(400, "validation_error", "입력 내용을 확인해 주세요.", errors)

        locked = bool(payload.get("locked", False))
        if not quiz_out:
            locked = True
        note_md = ""
        if isinstance(new_att, dict) and new_att.get("type") == "note":
            note_md = new_att.get("content") or ""
        # Keep the day's 40 words unless the payload explicitly supplies a new list.
        words_existing = copy.deepcopy(existing.get("words") or [])
        words_in = payload.get("words")
        if isinstance(words_in, list) and words_in:
            parsed_words = []
            for w in words_in[:WORDS_PER_DAY]:
                if not isinstance(w, dict):
                    continue
                w_en = _limit(w.get("en"), 60)
                w_ko = _limit(w.get("ko"), 80)
                if w_en and w_ko:
                    parsed_words.append({"en": w_en, "pos": _limit(w.get("pos"), 12), "ko": w_ko})
            if parsed_words:
                words_existing = parsed_words
        raw = {
            "day": n,
            "week": _week_of(n),
            "topic": topic,
            "title": title,
            "summary": summary,
            "locked": locked,
            "upcoming": len(quiz_out) == 0,
            "assignment_prompt": assignment_prompt,
            "note_md": note_md,
            "words": words_existing,
            "quiz": quiz_out,
            "attachment": new_att,
            "updated_at": _now_iso(),
        }
        days[str(n)] = raw
        _write_store_unlocked(store)
        view = _day_view(n, raw, admin=True)
    return jsonify(
        ok=True,
        message=f"Day {n} 자료가 {'공개' if view['unlocked'] else '저장(잠금)'}되었습니다.",
        day=view,
    )


@app.post("/api/days/<int:day>/lock")
def api_day_lock(day: int):
    guard = _admin_guard()
    if guard is not None:
        return guard
    if not (1 <= day <= TOTAL_DAYS):
        return _err(404, "not_found", "Day 번호는 1~15 사이입니다.")
    payload = request.get_json(silent=True) or {}
    if "locked" not in payload:
        return _err(400, "validation_error", "locked 값이 필요합니다.", {"locked": "true 또는 false"})
    locked = bool(payload.get("locked"))
    with _store_guard():
        store = _read_store_unlocked()
        days = store.setdefault("days", {})
        raw = days.get(str(day))
        if not raw or not (raw.get("quiz") or []):
            return _err(400, "no_content", f"Day {day}에 문항이 없어 공개 상태를 바꿀 수 없습니다. 먼저 자료를 업로드하세요.")
        raw["locked"] = locked
        raw["updated_at"] = _now_iso()
        days[str(day)] = raw
        _write_store_unlocked(store)
        view = _day_view(day, raw, admin=True)
    return jsonify(
        ok=True,
        message=f"Day {day}을 {'잠갔습니다' if locked else '공개했습니다'}.",
        day=view,
    )


@app.delete("/api/days/<int:day>")
def api_day_delete(day: int):
    guard = _admin_guard()
    if guard is not None:
        return guard
    if not (1 <= day <= TOTAL_DAYS):
        return _err(404, "not_found", "Day 번호는 1~15 사이입니다.")
    with _store_guard():
        store = _read_store_unlocked()
        days = store.setdefault("days", {})
        raw = days.get(str(day))
        if not raw or not (raw.get("quiz") or []):
            return _err(404, "not_found", f"Day {day}에 삭제할 자료가 없습니다.")
        stub = {
            "day": day,
            "week": _week_of(day),
            "topic": "",
            "title": "",
            "summary": "",
            "locked": True,
            "upcoming": True,
            "cleared": True,
            "assignment_prompt": "",
            "note_md": "",
            "words": [],
            "quiz": [],
            "attachment": None,
            "updated_at": _now_iso(),
        }
        days[str(day)] = stub
        _write_store_unlocked(store)
        view = _day_view(day, stub, admin=True)
    return jsonify(ok=True, message=f"Day {day} 자료가 삭제되었습니다.", day=view)


# --- public write: application --------------------------------------------


@app.post("/api/apply")
def api_apply():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _err(400, "invalid_json", "요청 형식이 올바르지 않습니다.")
    errors = {}
    name = _text(payload.get("name"))
    contact = _text(payload.get("contact"))
    target = _text(payload.get("target_score"))
    if not name:
        errors["name"] = "이름을 입력해 주세요."
    elif len(name) > 40:
        errors["name"] = "이름은 40자 이하로 입력해 주세요."
    if len(contact) < 2:
        errors["contact"] = "인스타그램 또는 카카오톡 ID를 입력해 주세요."
    elif len(contact) > 60:
        errors["contact"] = "ID는 60자 이하로 입력해 주세요."
    if not target:
        errors["target_score"] = "목표 점수를 선택해 주세요."
    elif len(target) > 30:
        errors["target_score"] = "목표 점수 형식이 올바르지 않습니다."
    # source_channel: which account brought the applicant. Missing/blank falls back
    # to 기타 (older clients); an unrecognised value is rejected.
    source_raw = _text(payload.get("source_channel"))
    source = DEFAULT_SOURCE
    if source_raw:
        source_key = _source_key(source_raw)
        if source_key:
            source = source_key
        else:
            errors["source_channel"] = "유입 계정을 선택해 주세요."
    if payload.get("consent") is False:
        errors["consent"] = "개인정보 수집·이용에 동의해 주세요."
    if errors:
        return _err(400, "validation_error", "입력 내용을 확인해 주세요.", errors)

    def _norm(s: str) -> str:
        return re.sub(r"[\s@]+", "", s).lower()

    norm = _norm(contact)
    with _store_guard():
        store = _read_store_unlocked()
        apps = store.setdefault("applicants", [])
        for a in apps:
            if _norm(str(a.get("contact") or "")) == norm:
                return jsonify(
                    ok=True,
                    duplicate=True,
                    application_id=a.get("id"),
                    message="이미 신청이 접수된 ID입니다. 같은 ID로 다시 신청하실 필요 없습니다.",
                )
        now = _now_iso()
        rec = {
            "id": _new_applicant_id(apps),
            "name": name,
            "contact": contact,
            "target_score": target,
            "source_channel": source,
            "status": "pending",
            "created_at": now,
            "updated_at": now,
        }
        apps.append(rec)
        _write_store_unlocked(store)
    return (
        jsonify(
            ok=True,
            duplicate=False,
            application_id=rec["id"],
            message="1기 신청이 접수되었습니다.",
            applicant={
                "id": rec["id"],
                "name": rec["name"],
                "target_score": rec["target_score"],
                "source_channel": rec["source_channel"],
                "status": rec["status"],
                "created_at": rec["created_at"],
            },
        ),
        201,
    )


# --- admin: assignments (daily 1-line submissions) -------------------------


@app.get("/api/admin/assignments")
def api_admin_assignments():
    guard = _admin_guard()
    if guard is not None:
        return guard
    store = _read_store()
    asg_all = store.get("assignments") or {}
    rows = []
    by_day = {}
    for d in range(1, TOTAL_DAYS + 1):
        recs = asg_all.get(str(d)) or []
        if not isinstance(recs, list):
            continue
        if recs:
            by_day[str(d)] = len(recs)
        for r in recs:
            if not isinstance(r, dict):
                continue
            rows.append(
                {
                    "day": d,
                    "id": r.get("id") or "",
                    "name_or_id": r.get("name_or_id") or "익명",
                    "text": r.get("text") or "",
                    "created_at": r.get("created_at") or "",
                    "updated_at": r.get("updated_at") or "",
                }
            )
    rows.sort(key=lambda r: (str(r.get("created_at") or ""), str(r.get("id") or "")), reverse=True)
    today = _now_iso()[:10]
    stats = {
        "total": len(rows),
        "today": sum(1 for r in rows if str(r.get("created_at") or "").startswith(today)),
        "active_days": len(by_day),
        "by_day": by_day,
    }
    return jsonify(ok=True, assignments=rows, stats=stats)


# --- public write: private 1:1 inquiry / improvement feedback --------------


@app.post("/api/inquiries")
def api_inquiry_create():
    """Student's private 1:1 question, improvement suggestion, or material request."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _err(400, "invalid_json", "요청 형식이 올바르지 않습니다.")
    errors = {}
    category = _inquiry_category_key(payload.get("category"))
    if not category:
        errors["category"] = "구분(질문·개선 건의·자료 요청)을 선택해 주세요."
    author = _text(payload.get("author"))
    if len(author) > MAX_INQUIRY_AUTHOR_CHARS:
        errors["author"] = f"이름 또는 닉네임은 {MAX_INQUIRY_AUTHOR_CHARS}자 이하로 입력해 주세요."
    contact = _text(payload.get("contact"))
    if len(contact) > MAX_INQUIRY_CONTACT_CHARS:
        errors["contact"] = f"연락처는 {MAX_INQUIRY_CONTACT_CHARS}자 이하로 입력해 주세요."
    message = re.sub(r"\r\n?", "\n", _text(payload.get("message")))
    message = re.sub(r"\n{3,}", "\n\n", message)
    if not message:
        errors["message"] = "내용을 입력해 주세요."
    elif len(message) < MIN_INQUIRY_MESSAGE_CHARS:
        errors["message"] = f"내용은 {MIN_INQUIRY_MESSAGE_CHARS}자 이상 입력해 주세요."
    elif len(message) > MAX_INQUIRY_MESSAGE_CHARS:
        errors["message"] = f"내용은 {MAX_INQUIRY_MESSAGE_CHARS}자 이하로 입력해 주세요."
    if errors:
        return _err(400, "validation_error", "입력 내용을 확인해 주세요.", errors)

    with _store_guard():
        store = _read_store_unlocked()
        inqs = store.get("inquiries")
        if not isinstance(inqs, list):
            inqs = []
            store["inquiries"] = inqs
        now = _now_iso()
        rec = {
            "id": _new_inquiry_id(inqs),
            "category": category,
            "author": author or "익명",
            "contact": contact,
            "message": message,
            "status": "new",
            "reply_note": "",
            "created_at": now,
            "updated_at": now,
            "replied_at": "",
        }
        inqs.append(rec)
        _write_store_unlocked(store)
        view = _inquiry_view(rec)
    return (
        jsonify(
            ok=True,
            inquiry_id=rec["id"],
            inquiry={
                "id": view["id"],
                "category": view["category"],
                "category_label": view["category_label"],
                "author": view["author"],
                "status": view["status"],
                "status_label": view["status_label"],
                "created_at": view["created_at"],
            },
            message="문의가 접수되었습니다. 운영자가 확인 후 답변드립니다.",
        ),
        201,
    )


# --- admin: inquiries (private 1:1 questions & feedback) -------------------


@app.get("/api/inquiries")
def api_inquiries():
    guard = _admin_guard()
    if guard is not None:
        return guard
    store = _read_store()
    inqs = store.get("inquiries") or []
    if not isinstance(inqs, list):
        inqs = []
    cat_filter = ""
    cat_raw = _text(request.args.get("category"))
    if cat_raw:
        cat_filter = _inquiry_category_key(cat_raw)
        if not cat_filter:
            return _err(
                400,
                "invalid_filter",
                "구분 필터는 전체·질문·개선 건의·자료 요청 중 하나여야 합니다.",
                {"category": "알 수 없는 구분입니다."},
            )
    status_filter = _text(request.args.get("status"))
    if status_filter and status_filter not in ALLOWED_INQUIRY_STATUSES:
        return _err(
            400,
            "invalid_filter",
            "상태 필터는 new 또는 replied 중 하나여야 합니다.",
            {"status": "알 수 없는 상태입니다."},
        )
    rows = []
    for idx, q in enumerate(inqs):
        if not isinstance(q, dict):
            continue
        view = _inquiry_view(q)
        if cat_filter and view["category"] != cat_filter:
            continue
        if status_filter and view["status"] != status_filter:
            continue
        rows.append((idx, view))
    rows.sort(key=lambda t: (str(t[1].get("created_at") or ""), t[0]), reverse=True)
    return jsonify(ok=True, inquiries=[v for _, v in rows], stats=_inquiry_stats(inqs))


@app.post("/api/inquiries/<inq_id>/status")
def api_inquiry_status(inq_id: str):
    guard = _admin_guard()
    if guard is not None:
        return guard
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _err(400, "invalid_json", "요청 형식이 올바르지 않습니다.")
    has_status = "status" in payload and payload.get("status") is not None
    has_note = "reply_note" in payload and payload.get("reply_note") is not None
    if not has_status and not has_note:
        return _err(
            400,
            "validation_error",
            "상태 또는 답변 메모를 보내 주세요.",
            {"status": "new 또는 replied"},
        )
    errors = {}
    status = _text(payload.get("status")) if has_status else ""
    if has_status and status not in ALLOWED_INQUIRY_STATUSES:
        errors["status"] = "상태는 new 또는 replied 중 하나여야 합니다."
    reply_note = ""
    if has_note:
        reply_note = re.sub(r"\r\n?", "\n", _text(payload.get("reply_note")))
        if len(reply_note) > MAX_INQUIRY_REPLY_NOTE_CHARS:
            errors["reply_note"] = f"답변 메모는 {MAX_INQUIRY_REPLY_NOTE_CHARS}자 이하로 입력해 주세요."
    if errors:
        return _err(400, "validation_error", "입력 내용을 확인해 주세요.", errors)
    with _store_guard():
        store = _read_store_unlocked()
        inqs = store.get("inquiries")
        if not isinstance(inqs, list):
            inqs = []
            store["inquiries"] = inqs
        rec = next((q for q in inqs if isinstance(q, dict) and q.get("id") == inq_id), None)
        if rec is None:
            return _err(404, "not_found", "해당 문의를 찾을 수 없습니다.")
        now = _now_iso()
        if has_status:
            rec["status"] = status
            if status == "replied":
                if not rec.get("replied_at"):
                    rec["replied_at"] = now
            else:
                rec["replied_at"] = ""
        if has_note:
            rec["reply_note"] = reply_note
        rec["updated_at"] = now
        _write_store_unlocked(store)
        view = _inquiry_view(rec)
        stats = _inquiry_stats(inqs)
    label = INQUIRY_STATUS_LABELS[view["status"]]
    if has_status and has_note:
        msg = f"{inq_id} 문의 상태를 '{label}'(으)로 바꾸고 답변 메모를 저장했습니다."
    elif has_status:
        msg = f"{inq_id} 문의 상태를 '{label}'(으)로 바꿨습니다."
    else:
        msg = f"{inq_id} 문의 답변 메모를 저장했습니다."
    return jsonify(ok=True, message=msg, inquiry=view, stats=stats)


# --- admin: applicants -----------------------------------------------------


@app.get("/api/applicants")
def api_applicants():
    guard = _admin_guard()
    if guard is not None:
        return guard
    store = _read_store()
    apps = list(store.get("applicants") or [])
    # newest first; ties (same second) fall back to insertion order, newest last-added first
    ordered = sorted(enumerate(apps), key=lambda t: (str(t[1].get("created_at") or ""), t[0]), reverse=True)
    apps_sorted = [_applicant_view(a) for _, a in ordered]
    return jsonify(ok=True, applicants=apps_sorted, stats=_applicant_stats(apps))


@app.post("/api/applicants/<app_id>/status")
def api_applicant_status(app_id: str):
    guard = _admin_guard()
    if guard is not None:
        return guard
    payload = request.get_json(silent=True) or {}
    status = _text(payload.get("status"))
    if status not in ALLOWED_STATUSES:
        return _err(400, "invalid_status", "상태는 pending, paid, approved 중 하나여야 합니다.")
    with _store_guard():
        store = _read_store_unlocked()
        apps = store.setdefault("applicants", [])
        rec = next((a for a in apps if a.get("id") == app_id), None)
        if rec is None:
            return _err(404, "not_found", "해당 신청자를 찾을 수 없습니다.")
        rec["status"] = status
        rec["updated_at"] = _now_iso()
        _write_store_unlocked(store)
        stats = _applicant_stats(apps)
    return jsonify(
        ok=True,
        message=f"{rec.get('name')}님 상태를 '{STATUS_LABELS[status]}'(으)로 바꿨습니다.",
        applicant=_applicant_view(rec),
        stats=stats,
    )


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    print(f" * 2주 토익 RC 3초컷 함정 챌린지 서버: http://{host}:{port}")
    print(f" * 운영 콘솔: http://{host}:{port}/admin")
    print(f" * 헬스체크: http://{host}:{port}/healthz")
    if _db_enabled():
        print(f" * 데이터 저장소: PostgreSQL (DATABASE_URL 설정됨, 테이블 {DB_TABLE})")
    else:
        print(f" * 데이터 폴더: {_data_dir()} (store: {_store_path()})")
    app.run(host=host, port=port, debug=False, threaded=True)
