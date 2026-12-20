"""Endpoint & static checks for the 2주 토익 RC 3초컷 함정 챌린지 backend.

Run:  python3 test_api.py
Uses a temporary DATA_DIR so the shipped data/store.json is never touched.
"""

import base64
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

try:
    import quickjs  # inline JS behavior checks for the theme switch (skipped if absent)
except Exception:  # pragma: no cover
    quickjs = None

APP_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP_DIR)

PASS = 0
FAIL = 0

# Privacy markers are assembled from char codes so this test file itself never
# contains the raw personal strings.
BAD_MARKERS = [
    "".join(chr(c) for c in (0xC870, 0xC131, 0xBBFC)),
    "".join(chr(c) for c in (0xC131, 0xBBFC)),
    "".join(chr(c) for c in (53, 48, 57, 54, 45, 52, 50, 49, 57)),
    "".join(chr(c) for c in (53, 48, 57, 54, 52, 50, 49, 57)),
    "".join(chr(c) for c in (99, 104, 111, 115, 101, 111, 110, 103, 109, 105, 110)),
]


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  PASS  {name}")
    else:
        FAIL += 1
        print(f"  FAIL  {name}  {detail}")


def _valid_quiz(q):
    return (
        isinstance(q, dict)
        and q.get("id")
        and q.get("section") in ("warmup", "drill")
        and len(q.get("options") or []) == 4
        and all(isinstance(o, str) and o.strip() for o in q["options"])
        and 0 <= int(q.get("answer", -1)) <= 3
        and len(q.get("options", [])) == len(set(q.get("options", [])))
        and (q.get("stem") or "").count("___") >= 1
        and q.get("trap")
        and q.get("cut")
        and len(q.get("explain") or "") >= 30
        and re.search(r"[가-힣]", q.get("explain") or "") is not None
    )


# --- tiny in-memory PostgreSQL stand-in for DATABASE_URL adapter tests ------
# Simulates the single-row KV table toeic_study_store: one committed row per id,
# transactions copying committed rows on connect and publishing them on commit
# (rollback discards). SELECT returns JSONB already decoded to Python objects,
# matching psycopg 3's jsonb loader.

class _FakePgDB:
    def __init__(self):
        self.rows = {}          # committed: id -> (payload_text, clock)
        self.schema_created = False
        self.statements = []    # every SQL string executed
        self.connects = []      # DSNs passed to connect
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


def _extract_inline_scripts(html):
    """Return the page's inline <script> bodies in document order."""
    return re.findall(r"<script>(.*?)</script>", html, re.S)


_THEME_HARNESS = r'''
var __store = __STORED__;
var __search = __SEARCH__;
var __action = __ACTION__;
var localStorage = {
  getItem: function (k) { return Object.prototype.hasOwnProperty.call(__store, k) ? __store[k] : null; },
  setItem: function (k, v) { __store[k] = String(v); }
};
var sessionStorage = { getItem: function () { return null; }, setItem: function () {} };
function __makeEl(name) {
  var e = { name: name, attrs: {}, classes: [], listeners: {}, textContent: '', innerHTML: '', hidden: false, disabled: false, value: '', checked: false, style: {} };
  e.classList = {
    add: function (c) { if (e.classes.indexOf(c) < 0) e.classes.push(c); },
    remove: function (c) { var i = e.classes.indexOf(c); if (i >= 0) e.classes.splice(i, 1); },
    contains: function (c) { return e.classes.indexOf(c) >= 0; }
  };
  e.setAttribute = function (k, v) { e.attrs[k] = String(v); };
  e.getAttribute = function (k) { return Object.prototype.hasOwnProperty.call(e.attrs, k) ? e.attrs[k] : null; };
  e.addEventListener = function (type, cb) { (e.listeners[type] = e.listeners[type] || []).push(cb); };
  e.querySelector = function () { return null; };
  e.querySelectorAll = function () { return []; };
  e.closest = function () { return null; };
  e.scrollIntoView = function () {};
  return e;
}
var __meta = __makeEl('meta');
__meta.setAttribute('content', '#F4EFE0');
var __html = __makeEl('html');
var __sf = __makeEl('field');
var __se = __makeEl('err');
var __form = __makeEl('form');
var __inputs = [
  { name: 'source_channel', value: 'toeic_voca_pick', checked: false },
  { name: 'source_channel', value: 'voca_moigosa', checked: false },
  { name: 'source_channel', value: 'other', checked: false }
];
__form.querySelectorAll = function (sel) {
  if (sel === 'input[name="source_channel"]') return __inputs;
  return [];
};
__form.querySelector = function (sel) {
  if (sel === '[data-field="source_channel"]') return __sf;
  if (sel === '[data-err="source_channel"]') return __se;
  return null;
};
var __ids = { applyForm: __form };
var document = {
  readyState: 'complete',
  hidden: false,
  documentElement: __html,
  body: { appendChild: function () {} },
  addEventListener: function () {},
  getElementById: function (id) { return Object.prototype.hasOwnProperty.call(__ids, id) ? __ids[id] : null; },
  querySelector: function (sel) { if (sel === 'meta[name="theme-color"]') return __meta; return null; },
  querySelectorAll: function () { return []; },
  createElement: function () { return __makeEl('tmp'); }
};
var window = {
  location: { search: __search },
  matchMedia: function () { return { matches: false }; }
};
var location = window.location;
var fetch = function () { var p = { then: function () { return p; }, catch: function () { return p; } }; return p; };
var setTimeout = function () { return 1; };
var clearTimeout = function () {};
var setInterval = function () { return 1; };
'''

_THEME_TAIL = r'''
if (__action) {
  var __ev = { target: { name: 'source_channel', value: __action } };
  var __ls = __form.listeners['change'] || [];
  for (var __i = 0; __i < __ls.length; __i++) __ls[__i](__ev);
}
JSON.stringify({
  theme: __html.getAttribute('data-theme'),
  switching: __html.classes.indexOf('theme-switching') >= 0,
  stored: Object.prototype.hasOwnProperty.call(__store, 'toeic:theme:source') ? __store['toeic:theme:source'] : null,
  checked: __inputs.filter(function (i) { return i.checked; }).map(function (i) { return i.value; }),
  meta: __meta.getAttribute('content')
});
'''


def _run_theme_js(boot_js, main_js, search="", stored=None, action=None):
    """Run the page's real inline scripts in quickjs with a tiny DOM stub and
    return the resulting theme state (data-theme, chip checked, storage, meta)."""
    stored = stored or {}
    pre = (_THEME_HARNESS
           .replace("__STORED__", json.dumps(stored))
           .replace("__SEARCH__", json.dumps(search))
           .replace("__ACTION__", json.dumps(action)))
    ctx = quickjs.Context()
    ctx.eval(pre)
    ctx.eval(boot_js)
    ctx.eval(main_js)
    return json.loads(ctx.eval(_THEME_TAIL))


# --- 1:1 inquiry form JS harness (synchronous thenable fetch + tiny DOM) ---
_INQUIRY_HARNESS = r'''
var __store = {};
var localStorage = {
  getItem: function (k) { return Object.prototype.hasOwnProperty.call(__store, k) ? __store[k] : null; },
  setItem: function (k, v) { __store[k] = String(v); }
};
var sessionStorage = { getItem: function () { return null; }, setItem: function () {} };
var __fetchCalls = [];
var __fetchResponse = null;
function __resolved(v) {
  var t = {
    then: function (cb) {
      try {
        var r = cb ? cb(v) : v;
        if (r && typeof r.then === 'function') return r;
        return __resolved(r);
      } catch (e) { return __rejected(e); }
    },
    catch: function () { return t; }
  };
  return t;
}
function __rejected(e) {
  var t = {
    then: function () { return t; },
    catch: function (cb) {
      try {
        var r = cb ? cb(e) : e;
        if (r && typeof r.then === 'function') return r;
        return __resolved(r);
      } catch (e2) { return __rejected(e2); }
    }
  };
  return t;
}
function __resp(status, body) {
  return { ok: status >= 200 && status < 300, status: status, json: function () { return __resolved(body); } };
}
var fetch = function (path, init) {
  __fetchCalls.push({ path: path, method: (init && init.method) || 'GET', body: (init && init.body) || null });
  if (path === 'api/inquiries' && init && init.method === 'POST') {
    if (__fetchResponse && __fetchResponse.reject) return __rejected(new Error('offline'));
    var fr = __fetchResponse || { status: 201, body: { ok: true, inquiry_id: 'INQ-TEST' } };
    return __resolved(__resp(fr.status, fr.body));
  }
  if (path === 'api/load') return __resolved(__resp(200, {}));
  return __resolved(__resp(200, { ok: true }));
};
function __makeEl(id, init) {
  init = init || {};
  var e = { id: id || '', name: init.name || '', attrs: {}, classes: [], listeners: {}, textContent: init.textContent || '', innerHTML: '', hidden: !!init.hidden, disabled: false, value: init.value || '', checked: !!init.checked, style: {} };
  e.classList = {
    add: function (c) { if (e.classes.indexOf(c) < 0) e.classes.push(c); },
    remove: function (c) { var i = e.classes.indexOf(c); if (i >= 0) e.classes.splice(i, 1); },
    contains: function (c) { return e.classes.indexOf(c) >= 0; }
  };
  e.setAttribute = function (k, v) { e.attrs[k] = String(v); };
  e.getAttribute = function (k) { return Object.prototype.hasOwnProperty.call(e.attrs, k) ? e.attrs[k] : null; };
  e.addEventListener = function (type, cb) { (e.listeners[type] = e.listeners[type] || []).push(cb); };
  e.focus = function () {};
  e.scrollIntoView = function () {};
  e.closest = function () { return null; };
  e.querySelector = function () { return null; };
  e.querySelectorAll = function () { return []; };
  e.remove = function () {};
  e.click = function () {};
  return e;
}
var __cats = [
  __makeEl('', { name: 'category', value: 'question', checked: true }),
  __makeEl('', { name: 'category', value: 'feedback' }),
  __makeEl('', { name: 'category', value: 'request' })
];
var __inqForm = __makeEl('inquiryForm');
__inqForm.querySelectorAll = function (sel) { return sel === 'input[name="category"]' ? __cats : []; };
__inqForm.reset = function () {
  __els['inq-author'].value = '';
  __els['inq-contact'].value = '';
  __els['inq-message'].value = '';
  __cats[0].checked = true; __cats[1].checked = false; __cats[2].checked = false;
};
var __els = {
  inquiryForm: __inqForm,
  inquiryCard: __makeEl('inquiryCard'),
  inquiryDone: __makeEl('inquiryDone', { hidden: true }),
  inquiryReceipt: __makeEl('inquiryReceipt'),
  inquiryDoneNote: __makeEl('inquiryDoneNote'),
  anotherInquiry: __makeEl('anotherInquiry'),
  inqBtn: __makeEl('inqBtn', { textContent: '1:1 질문 · 개선점 보내기' }),
  'inq-author': __makeEl('inq-author'),
  'inq-contact': __makeEl('inq-contact'),
  'inq-message': __makeEl('inq-message'),
  inqCount: __makeEl('inqCount', { textContent: '0 / 500' }),
  'inq-cat-field': __makeEl('inq-cat-field'),
  'inq-cat-err': __makeEl('inq-cat-err'),
  'inq-author-field': __makeEl('inq-author-field'),
  'inq-author-err': __makeEl('inq-author-err'),
  'inq-contact-field': __makeEl('inq-contact-field'),
  'inq-contact-err': __makeEl('inq-contact-err'),
  'inq-message-field': __makeEl('inq-message-field'),
  'inq-msg-err': __makeEl('inq-msg-err'),
  toast: __makeEl('toast')
};
var __meta = __makeEl('meta');
__meta.setAttribute('content', '#F4EFE0');
var __html = __makeEl('html');
var document = {
  readyState: 'complete',
  hidden: false,
  documentElement: __html,
  body: { appendChild: function () {} },
  addEventListener: function () {},
  getElementById: function (id) { return Object.prototype.hasOwnProperty.call(__els, id) ? __els[id] : null; },
  querySelector: function (sel) { if (sel === 'meta[name="theme-color"]') return __meta; return null; },
  querySelectorAll: function () { return []; },
  createElement: function () { return __makeEl('tmp'); }
};
var window = { location: { search: '', hash: '' }, matchMedia: function () { return { matches: false }; } };
var location = window.location;
var setTimeout = function () { return 1; };
var clearTimeout = function () {};
var setInterval = function () { return 1; };
'''

_INQUIRY_TAIL = r'''
(function () {
  var cfg = __CFG__;
  __els['inq-author'].value = cfg.author || '';
  __els['inq-contact'].value = cfg.contact || '';
  __els['inq-message'].value = cfg.message || '';
  __cats[0].checked = !!cfg.question;
  __cats[1].checked = !!cfg.feedback;
  __cats[2].checked = !!cfg.request;
  __fetchResponse = cfg.response || null;
  __els.toast.textContent = '';
  var submits = __inqForm.listeners['submit'] || [];
  if (submits.length) submits[0]({ preventDefault: function () {} });
  var posts = __fetchCalls.filter(function (c) { return c.path === 'api/inquiries'; });
  var post = posts.length ? posts[posts.length - 1] : null;
  var out = {
    postCount: posts.length,
    method: post ? post.method : null,
    body: post && post.body ? JSON.parse(post.body) : null,
    doneHidden: __els.inquiryDone.hidden,
    formHidden: __els.inquiryForm.hidden,
    receipt: __els.inquiryReceipt.textContent,
    doneNote: __els.inquiryDoneNote.innerHTML,
    msgErr: __els['inq-msg-err'].textContent,
    msgInvalid: __els['inq-message-field'].classList.contains('invalid'),
    catErr: __els['inq-cat-err'].textContent,
    authorErr: __els['inq-author-err'].textContent,
    contactErr: __els['inq-contact-err'].textContent,
    toast: __els.toast.textContent,
    count: __els.inqCount.textContent,
    btnDisabled: __els.inqBtn.disabled,
    btnText: __els.inqBtn.textContent
  };
  if (cfg.clickAgain) {
    var clicks = __els.anotherInquiry.listeners['click'] || [];
    if (clicks.length) clicks[0]();
    out.resetDoneHidden = __els.inquiryDone.hidden;
    out.resetFormHidden = __els.inquiryForm.hidden;
    out.resetMessage = __els['inq-message'].value;
    out.resetQuestionChecked = __cats[0].checked;
    out.resetCount = __els.inqCount.textContent;
  }
  return JSON.stringify(out);
})()
'''


def _run_inquiry_js(boot_js, main_js, cfg):
    """Run the page's real inline scripts in quickjs and submit the inquiry form
    with the given field values, returning the fetch call and resulting UI state."""
    ctx = quickjs.Context()
    ctx.eval(_INQUIRY_HARNESS)
    ctx.eval(boot_js)
    ctx.eval(main_js)
    return json.loads(ctx.eval(_INQUIRY_TAIL.replace("__CFG__", json.dumps(cfg, ensure_ascii=False))))


def main():
    tmp = tempfile.mkdtemp(prefix="toeic-test-")
    os.environ["DATA_DIR"] = tmp
    os.environ.pop("ADMIN_PIN", None)

    import app as m  # noqa: E402  (DATA_DIR must be set before the first read)

    client = m.app.test_client()

    # ---- [0] static / privacy checks ------------------------------------
    print("[0] static checks: privacy & page constraints")
    page_files = ["index.html", "admin.html", "quiz.html", "real.html", "app.py", "seed_days.py", "data/store.json", "test_api.py", "README.md"]
    texts = {}
    for fn in page_files:
        path = os.path.join(APP_DIR, fn)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as fh:
                texts[fn] = fh.read()
    for fn, txt in texts.items():
        hits = [mk for mk in BAD_MARKERS if mk in txt]
        check(f"{fn}: no personal info markers", not hits, str(hits))

    # Every project under projects/: no personal info markers; example name kept.
    projects_root = os.path.dirname(APP_DIR)
    proj_hits = []
    for root_dir, dirs, files in os.walk(projects_root):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__")]
        for fn in files:
            p = os.path.join(root_dir, fn)
            try:
                with open(p, "r", encoding="utf-8") as fh:
                    txt = fh.read()
            except (UnicodeDecodeError, OSError):
                continue
            for mk in BAD_MARKERS:
                if mk in txt:
                    proj_hits.append((os.path.relpath(p, projects_root), mk))
    check("projects/: no personal info markers in any project file", not proj_hits, str(proj_hits[:5]))

    idx = texts.get("index.html", "")
    adm = texts.get("admin.html", "")
    check("projects/toeic-study: example name 홍길동 kept in placeholders", idx.count("홍길동") >= 2 and 'placeholder="예) 홍길동"' in idx)
    check("index: single-file html with data-wide", '<html lang="ko" data-wide>' in idx)
    check("index: has safe-area + min-width:0", "env(safe-area-inset-bottom)" in idx and "min-width: 0" in idx)
    check("index: no external network resources (only user-facing <a> links allowed)",
          not re.search(r'\bsrc\s*=\s*["\']https?://', idx)
          and not re.search(r'<link[^>]+href\s*=\s*["\']https?://', idx)
          and not re.search(r"fetch\(\s*['\"]https?://", idx)
          and not re.search(r"url\(\s*['\"]?https?://", idx))
    check("index: only relative api/ fetches", "fetch('api/load'" in idx and "fetch('api/days/'" in idx and "fetch('api/apply'" in idx)
    check("index: no alert/confirm/prompt", not re.search(r"\b(?:window\.)?(?:alert|confirm|prompt)\s*\(", idx))
    check("admin: no window.alert/confirm/prompt", not re.search(r"\b(?:window\.)?(?:alert|confirm|prompt)\s*\(", adm))
    check("admin/app: no bank-account placeholder or direct-deposit guidance",
          all(not re.search(r"예금주|계좌\s*번호|입금\s*계좌|송금|이체|\b\d{2,3}-\d{2,6}-\d{2,7}\b", t)
              for t in (adm, texts.get("app.py", ""), texts.get("quiz.html", ""))))
    check("admin: header '운영 콘솔 · TOEIC 3초컷'", "운영 콘솔 · TOEIC 3초컷" in adm and "<title>운영 콘솔 · TOEIC 3초컷</title>" in adm)
    check("admin: variable question editor controls", "addQuestionBtn" in adm and "data-qremove" in adm and 'data-f="section"' in adm and "f_assignment" in adm)
    check("index: placeholder uses 홍길동", 'placeholder="예) 홍길동"' in idx)
    check("index: inflow channel question & 3 chip options",
          "어느 계정 보고 오셨나요?" in idx and 'value="toeic_voca_pick"' in idx and 'value="voca_moigosa"' in idx and 'value="other"' in idx
          and "@toeic.voca.pick" in idx and "@voca.moigosa" in idx and "기타 / 지인 추천" in idx)
    check("index: apply payload sends source_channel", "source_channel: source" in idx)
    check("admin: inflow channel stats card", 'id="sourceStats"' in adm and "유입 계정별 현황" in adm and "by_source" in adm and "source_channel" in adm)
    check("index: attendance per-day localStorage key", "toeic:assign:d" in idx)
    check("index: 160-question curriculum copy (no 180 overcount)", "160문항" in idx and "180문항" not in idx and "10문항" in idx and "20문항" in idx and "누적 모의고사" in idx)
    check("index: 1기 얼리버드 pricing (19,900원 단독 / 24,900원 69쪽 함정 노트 포함) + Kakao 1:1 payment guidance",
          "1기 얼리버드" in idx and "19,900원" in idx and "24,900원" in idx and "스터디 단독" in idx
          and "69쪽 함정 노트 포함" in idx and "입금 안내는 카카오톡 채널 1:1 채팅으로" in idx
          and "1기 모집 준비중" not in idx and "순차 발송" not in idx)
    check("index: only the decided prices appear (19,900원 / 24,900원) and no bank-account placeholder",
          sorted(set(re.findall(r"\d{1,3},\d{3}\s*원", idx))) == ["19,900원", "24,900원"]
          and not re.search(r"예금주|계좌\s*번호|입금\s*계좌|송금|이체|\b\d{2,3}-\d{2,6}-\d{2,7}\b", idx))
    check("index: Kakao channel 1:1 payment guidance buttons (apply section + apply done + inquiry)",
          idx.count('href="https://pf.kakao.com/_FxgJDX/chat" target="_blank" rel="noopener"') >= 3
          and "💬 카톡 채널 1:1로 입금 안내받기" in idx
          and "https://pf.kakao.com/_FxgJDX/chat" in idx)
    # ---- Kakao open-chat room: 1기 오픈채팅방 (출석 인증 · 분위기방) --------
    print("[0e] Kakao open-chat room link: 1기 오픈채팅방 (출석 인증 · 분위기방)")
    open_chat_url = "https://open.kakao.com/o/sB0KSe2i"
    open_chat_label = "1기 오픈채팅방 (출석 인증 · 분위기방)"
    open_chat_a = f'href="{open_chat_url}" target="_blank" rel="noopener"'
    check("index: open-chat link buttons in attend bar + apply section + apply done (new tab + noopener)",
          idx.count(open_chat_a) >= 3 and open_chat_label in idx and open_chat_url in idx,
          str(idx.count(open_chat_a)))
    check("index: open-chat guidance in study attend bar (Day N 완료! 출석 인증)",
          'class="attend-chat"' in idx and 'class="btn ghost sm attend-chat-btn"' in idx
          and "Day N 완료!" in idx and "출석 인증" in idx)
    check("index: apply section has a separate open-chat guide block (not mixed with deposit guidance)",
          'class="pay-guide open-chat-guide"' in idx
          and '<a class="btn ghost block" href="https://pf.kakao.com/_FxgJDX/chat" target="_blank" rel="noopener">💬 카톡 채널 1:1로 입금 안내받기</a>' in idx)
    check("index: apply-done screen adds open-chat button after Kakao channel deposit button",
          "'<a class=\"btn ghost block\" href=\"https://pf.kakao.com/_FxgJDX/chat\" target=\"_blank\" rel=\"noopener\">💬 카톡 채널 1:1로 입금 안내받기</a>' +" in idx
          and "'<p class=\"done-chat-note\">" in idx
          and f"'<a class=\"btn ghost block\" {open_chat_a}>💬 {open_chat_label}</a>' +" in idx)
    check("index: open-chat link does not replace or alter Kakao channel deposit guidance / no bank account",
          idx.count('pf.kakao.com/_FxgJDX/chat') >= 3
          and not re.search(r"예금주|계좌\s*번호|입금\s*계좌|송금|이체|\b\d{2,3}-\d{2,6}-\d{2,7}\b", idx))
    check("admin: sidebar open-chat room shortcut link (new tab + noopener)",
          open_chat_a in adm and open_chat_label in adm)
    check("app.py: SEED program exposes OPEN_CHAT_URL / OPEN_CHAT_LABEL",
          'OPEN_CHAT_URL = "https://open.kakao.com/o/sB0KSe2i"' in texts.get("app.py", "")
          and 'OPEN_CHAT_LABEL = "1기 오픈채팅방 (출석 인증 · 분위기방)"' in texts.get("app.py", ""))

    # ---- 1:1 inquiry static checks ----------------------------------------
    print("[0a] 1:1 inquiry: static checks (student form + admin tab)")
    check("index: inquiry section + form card",
          'id="inquiry"' in idx and 'id="inquiryForm"' in idx and 'id="inquiryCard"' in idx
          and "1:1 질문 · 개선점 보내기" in idx and 'id="inqBtn"' in idx)
    check("index: inquiry category chips question/feedback/request",
          'name="category" value="question"' in idx and 'name="category" value="feedback"' in idx and 'name="category" value="request"' in idx
          and "개선 건의" in idx and "자료 요청" in idx)
    check("index: inquiry author placeholder 홍길동 + anonymous note",
          'id="inq-author"' in idx and 'placeholder="예) 홍길동"' in idx and "익명" in idx)
    check("index: inquiry contact optional field",
          'id="inq-contact"' in idx and "연락 받을 이메일 또는 인스타 아이디" in idx)
    check("index: inquiry message 5~500 chars + counter",
          'id="inq-message"' in idx and 'maxlength="500"' in idx and "5~500자" in idx and 'id="inqCount"' in idx)
    check("index: inquiry success receipt badge (no alert/confirm/prompt)",
          'id="inquiryDone"' in idx and 'id="inquiryReceipt"' in idx and 'id="inquiryDoneStamp"' in idx
          and "접수 번호" in idx and "접수 완료" in idx)
    check("index: inquiry submit fetches api/inquiries and updates count",
          "fetch('api/inquiries'" in idx and "updateInquiryCount" in idx and "anotherInquiry" in idx)
    check("index: inquiry kakao channel link button (new tab + noopener)",
          '<a class="btn ghost block inq-kakao" href="https://pf.kakao.com/_FxgJDX/chat" target="_blank" rel="noopener">💬 카톡 채널로 1:1 문의</a>' in idx
          and idx.count('pf.kakao.com/_FxgJDX/chat') >= 1)
    check("index: inquiry reuses account theme tokens (chips/card in all 3 themes)",
          'html[data-theme="moigosa"] .inquiry-card' in idx and 'html[data-theme="pick"] .inquiry-card' in idx
          and 'class="apply-card inquiry-card"' in idx and "--red-soft" in idx)
    check("admin: inquiry nav tab with unanswered badge",
          'data-tab="inquiries"' in adm and "1:1 질문 · 건의함" in adm and 'id="navInquiryCount"' in adm)
    check("admin: inquiry panel stats/filters/list",
          'id="panel-inquiries"' in adm and 'id="inquiryStats"' in adm and 'id="inquiryCategoryFilters"' in adm
          and 'id="inquiryStatusFilters"' in adm and 'id="inquiryList"' in adm)
    check("admin: inquiry filters & per-row status toggle + reply note",
          "data-iq-cat" in adm and "data-iq-status-filter" in adm and "data-iq-status-btn" in adm
          and "data-iq-note" in adm and "data-iq-save" in adm and "개선 건의" in adm and "자료 요청" in adm)
    check("admin: inquiry API endpoints wired",
          "apiFetch('api/inquiries')" in adm and "'/status'" in adm and "reply_note" in adm)
    check("admin: no alert/confirm/prompt in inquiry code",
          not re.search(r"\b(?:window\.)?(?:alert|confirm|prompt)\s*\(", adm))

    # ---- account theme static checks --------------------------------------
    print("[0b] account themes: static checks (moigosa / pick / other)")
    check("index: three data-theme token blocks",
          'html[data-theme="moigosa"]' in idx and 'html[data-theme="pick"]' in idx and 'html[data-theme="other"]' in idx)
    check("index: moigosa exam-paper palette (#F4EFE0 / #1F1E1C / #B91C1C)",
          "#F4EFE0" in idx and "#1F1E1C" in idx and "#B91C1C" in idx and "#FAF6EB" in idx)
    check("index: pick palette (#FAF2E1 / #E8F1F9 / #B07A3A / #1A2332)",
          "#FAF2E1" in idx and "#E8F1F9" in idx and "#B07A3A" in idx and "#1A2332" in idx)
    check("index: pick pastel gradient background token used by body",
          "linear-gradient(168deg, #FAF2E1" in idx and "var(--page-bg-image" in idx)
    check("index: theme tokens override bg/paper/ink/accent/border",
          all(t in idx for t in ("--bg:", "--paper:", "--ink:", "--line:", "--red-strong:", "--accent-ink:", "--red-soft:", "--on-red:")))
    check("index: dark-mode variants for all three themes",
          idx.count('html[data-theme="moigosa"]') >= 2 and idx.count('html[data-theme="pick"]') >= 2 and idx.count('html[data-theme="other"]') >= 2)
    head_html = idx.split("</head>", 1)[0]
    check("index: early head bootstrap reads ?source= + localStorage before paint",
          "location.search" in head_html and "source=" in head_html and "toeic:theme:source" in head_html
          and "setAttribute('data-theme'" in head_html and "<script>" in head_html)
    check("index: URL source aliases (pick / moigosa / other) mapped in JS",
          "'pick': 'toeic_voca_pick'" in idx and "'moigosa': 'voca_moigosa'" in idx and "'toeic_voca_pick': 'toeic_voca_pick'" in idx
          and "'voca_moigosa': 'voca_moigosa'" in idx and "'other': 'other'" in idx)
    check("index: source→theme mapping for all three accounts",
          "toeic_voca_pick: { theme: 'pick'" in idx and "voca_moigosa: { theme: 'moigosa'" in idx and "other: { theme: 'other'" in idx)
    check("index: theme switch persists to localStorage and restores on load",
          "THEME_STORAGE_KEY = 'toeic:theme:source'" in idx and "rememberSource(applySourceTheme(t.value, true))" in idx
          and "initTheme();" in idx and "storageSet(THEME_STORAGE_KEY" in idx)
    check("index: smooth theme transition class + reduced-motion guard",
          "html.theme-switching" in idx and "transition: background-color .38s ease" in idx
          and "classList.add('theme-switching')" in idx
          and "html.theme-switching, html.theme-switching *" in idx.split("prefers-reduced-motion: reduce", 1)[1])
    check("index: theme-color meta follows the active theme",
          'name="theme-color"' in idx and "themeMetaColor" in idx and "meta.setAttribute('content'" in idx)
    check("index: pick soft white cards + gold/navy polish",
          'html[data-theme="pick"] .cover-card' in idx and "rgba(176, 122, 58" in idx and "#FBF7EE" in idx)
    check("index: pick gold-outlined badges, numbered option circles, and RC/800+ tag pills",
          'class="opt-key"><span class="opt-letter">' in idx and 'class="opt-no"' in idx
          and "html[data-theme=\"pick\"] .opt-key {" in idx and "width: 34px; height: 34px; border-radius: 50%" in idx
          and "html[data-theme=\"pick\"] .q-trap {" in idx and "html[data-theme=\"pick\"] .tag.pick-badge {" in idx
          and 'class="tag pick-badge">RC 빈출</span>' in idx and 'class="tag pick-badge">800+</span>' in idx
          and 'class="q-num-short">Q' in idx)
    check("index: default theme bootstrap falls back to pick",
          "THEMES[key] || 'pick'" in idx and "var DEFAULT_THEME = 'pick';" in idx
          and '<meta name="theme-color" content="#FAF2E1">' in idx)
    check("index: moigosa ink exam-paper boxes",
          'html[data-theme="moigosa"] .q-card' in idx and "border-color: var(--ink)" in idx)

    # ---- account theme JS behavior (real inline scripts in quickjs) --------
    print("[0c] account themes: JS behavior (URL query / chips / localStorage)")
    scripts = _extract_inline_scripts(idx)
    check("index: inline scripts are the head bootstrap + main app", len(scripts) == 2, str(len(scripts)))
    if quickjs is None or len(scripts) < 2:
        check("quickjs available for theme JS behavior checks", quickjs is not None)
    else:
        boot_js, main_js = scripts[0], scripts[1]

        def run(**kw):
            return _run_theme_js(boot_js, main_js, **kw)

        r0 = run()
        check("js: no query/storage -> default pick theme, no chip forced",
              r0["theme"] == "pick" and r0["checked"] == [] and r0["stored"] is None
              and r0["meta"] == "#FAF2E1", str(r0))

        for query, theme, source in (
            ("?source=toeic_voca_pick", "pick", "toeic_voca_pick"),
            ("?source=pick", "pick", "toeic_voca_pick"),
            ("?source=voca_moigosa", "moigosa", "voca_moigosa"),
            ("?source=moigosa", "moigosa", "voca_moigosa"),
            ("?source=other", "other", "other"),
            ("?source=%40toeic.voca.pick", "pick", "toeic_voca_pick"),
        ):
            r = run(search=query)
            check(f"js: {query} -> data-theme={theme}, chip {source} auto-selected, saved",
                  r["theme"] == theme and r["checked"] == [source] and r["stored"] == source, str(r))

        r = run(search="?source=pick&utm=ig")
        check("js: query with extra params still maps source",
              r["theme"] == "pick" and r["checked"] == ["toeic_voca_pick"], str(r))

        r = run(search="?source=instagram_ads")
        check("js: unknown ?source ignored -> default pick, nothing saved",
              r["theme"] == "pick" and r["stored"] is None and r["checked"] == [], str(r))

        for stored_key, theme in (("toeic_voca_pick", "pick"), ("voca_moigosa", "moigosa"), ("other", "other")):
            r = run(stored={"toeic:theme:source": stored_key})
            check(f"js: localStorage restores {stored_key} after reload (theme {theme}, chip checked)",
                  r["theme"] == theme and r["checked"] == [stored_key], str(r))

        r = run(search="?source=pick", stored={"toeic:theme:source": "voca_moigosa"})
        check("js: URL query wins over stored theme and updates storage",
              r["theme"] == "pick" and r["checked"] == ["toeic_voca_pick"] and r["stored"] == "toeic_voca_pick", str(r))

        r = run(search="?source=bogus", stored={"toeic:theme:source": "other"})
        check("js: invalid URL falls back to stored theme",
              r["theme"] == "other" and r["checked"] == ["other"], str(r))

        r = run(stored={"toeic:theme:source": "voca_moigosa"}, action="other")
        check("js: tapping another chip switches theme with soft transition class + saves",
              r["theme"] == "other" and r["switching"] is True and r["stored"] == "other" and r["checked"] == ["other"], str(r))

        r = run(action="toeic_voca_pick")
        check("js: tapping @toeic.voca.pick chip from default pick -> saved without redundant fade",
              r["theme"] == "pick" and r["switching"] is False and r["stored"] == "toeic_voca_pick" and r["checked"] == ["toeic_voca_pick"], str(r))
        r2 = run(stored={"toeic:theme:source": r["stored"]})
        check("js: manual chip choice persists to the next load (reload keeps pick)",
              r2["theme"] == "pick" and r2["checked"] == ["toeic_voca_pick"] and r2["switching"] is False, str(r2))

        r = run(action="voca_moigosa")
        check("js: tapping @voca.moigosa chip from default -> moigosa theme, saved",
              r["theme"] == "moigosa" and r["stored"] == "voca_moigosa" and r["checked"] == ["voca_moigosa"], str(r))

        check("js: theme-color meta follows theme (moigosa #F4EFE0 / pick #FAF2E1 / other #F6F5F2)",
              run(search="?source=moigosa")["meta"] == "#F4EFE0"
              and run(search="?source=pick")["meta"] == "#FAF2E1"
              and run(search="?source=other")["meta"] == "#F6F5F2")

    # ---- 1:1 inquiry form JS behavior (real inline scripts in quickjs) ----
    print("[0d] 1:1 inquiry: JS behavior (validation / submit / receipt / reset)")
    if quickjs is None or len(scripts) < 2:
        check("quickjs available for inquiry JS behavior checks", quickjs is not None)
    else:
        def run_inq(**cfg):
            return _run_inquiry_js(scripts[0], scripts[1], cfg)

        r = run_inq(question=True, author="홍길동", contact="@hong_toeic", message="Day 1의 complimentary와 complementary가 헷갈려요")
        check("js inquiry: valid submit POSTs api/inquiries with payload",
              r["postCount"] == 1 and r["method"] == "POST" and r["body"] == {
                  "category": "question", "author": "홍길동", "contact": "@hong_toeic",
                  "message": "Day 1의 complimentary와 complementary가 헷갈려요"
              }, str(r))
        check("js inquiry: success shows receipt badge INQ-TEST and hides form",
              r["doneHidden"] is False and r["formHidden"] is True and r["receipt"] == "INQ-TEST"
              and "INQ-TEST" in r["doneNote"] and "연락처로 답변" in r["doneNote"], str(r))
        check("js inquiry: success toast + button restored",
              r["toast"] == "문의가 접수되었습니다." and r["btnDisabled"] is False and r["btnText"] == "1:1 질문 · 개선점 보내기", str(r))

        r = run_inq(feedback=True, message="모바일에서 Day 칩이 조금 작아요")
        check("js inquiry: feedback chip selected -> category feedback, empty author/contact allowed",
              r["postCount"] == 1 and r["body"]["category"] == "feedback" and r["body"]["author"] == "" and r["body"]["contact"] == "", str(r))
        check("js inquiry: anonymous submit note without contact",
              r["doneHidden"] is False and "차근차근 확인" in r["doneNote"], str(r))

        r = run_inq(request=True, message="전치사 정리 노트를 한 장 더 받고 싶어요")
        check("js inquiry: request chip selected -> category request",
              r["postCount"] == 1 and r["body"]["category"] == "request", str(r))

        r = run_inq(question=True, message="")
        check("js inquiry: empty message blocked locally (no fetch), inline error",
              r["postCount"] == 0 and r["msgErr"] == "내용을 입력해 주세요." and r["msgInvalid"] is True
              and r["doneHidden"] is True and r["toast"] == "입력 내용을 확인해 주세요.", str(r))

        r = run_inq(question=True, message="짧음!")
        check("js inquiry: under 5 chars blocked with 5자 이상 error",
              r["postCount"] == 0 and "5자 이상" in r["msgErr"] and r["msgInvalid"] is True, str(r))

        r = run_inq(question=True, message="가" * 501)
        check("js inquiry: over 500 chars blocked with 500자 이하 error",
              r["postCount"] == 0 and "500자 이하" in r["msgErr"] and r["msgInvalid"] is True, str(r))

        r = run_inq(question=True, author="가" * 41, message="길이 제한을 넘는 이름 테스트입니다")
        check("js inquiry: overlong author blocked locally",
              r["postCount"] == 0 and "40자 이하" in r["authorErr"], str(r))

        r = run_inq(question=True, contact="@" + "a" * 80, message="연락처 길이 제한 테스트입니다")
        check("js inquiry: overlong contact blocked locally",
              r["postCount"] == 0 and "80자 이하" in r["contactErr"], str(r))

        r = run_inq(question=True, message="서버 검증 오류를 확인하는 문의 내용입니다",
                    response={"status": 400, "body": {"ok": False, "message": "입력 내용을 확인해 주세요.", "fields": {"message": "내용은 500자 이하로 입력해 주세요."}}})
        check("js inquiry: server field error shown inline, no receipt",
              r["postCount"] == 1 and r["doneHidden"] is True and r["msgErr"] == "내용은 500자 이하로 입력해 주세요."
              and r["msgInvalid"] is True, str(r))

        r = run_inq(question=True, message="서버와 연결이 끊긴 상황을 확인하는 문의입니다", response={"reject": True})
        check("js inquiry: network failure shows toast, button re-enabled",
              r["postCount"] == 1 and "서버에 연결할 수 없어" in r["toast"] and r["btnDisabled"] is False
              and r["doneHidden"] is True, str(r))

        r = run_inq(question=True, author="김문의", contact="@kim_q", message="새 문의 남기기 버튼을 확인하는 내용입니다", clickAgain=True)
        check("js inquiry: '새 문의 남기기' resets form and shows it again",
              r["resetDoneHidden"] is True and r["resetFormHidden"] is False and r["resetMessage"] == ""
              and r["resetQuestionChecked"] is True and r["resetCount"] == "0 / 500", str(r))

        r = run_inq(question=True, message="가" * 490)
        check("js inquiry: 490 chars accepted (near-limit counter class) and posted",
              r["postCount"] == 1 and len(r["body"]["message"]) == 490, str(r)[:200])

    # ---- seed / store creation -------------------------------------------
    print("[1] seed & public read API")
    r = client.get("/api/load")
    data = r.get_json()
    check("GET /api/load -> 200", r.status_code == 200)
    check("load returns 14 days", len(data.get("days", [])) == 14, str(len(data.get("days", []))))
    check("load.open_days == [1,2,3]", data.get("open_days") == [1, 2, 3], str(data.get("open_days")))
    check("load.program exposes open_chat_url + open_chat_label",
          data.get("program", {}).get("open_chat_url") == "https://open.kakao.com/o/sB0KSe2i"
          and data.get("program", {}).get("open_chat_label") == "1기 오픈채팅방 (출석 인증 · 분위기방)",
          str(data.get("program", {}).get("open_chat_url")))
    check("load keys only program/days/open_days", sorted(data.keys()) == ["days", "open_days", "program"], str(sorted(data.keys())))
    check("load never exposes applicants/assignments", "applicants" not in json.dumps(data) and "assignments" not in json.dumps(data))
    for n in (1, 2, 3):
        day = data["days"][n - 1]
        quiz = day.get("quiz", [])
        check(f"day {n} unlocked with 10 quiz", day["unlocked"] and len(quiz) == 10, str(len(quiz)))
        check(f"day {n} sections warmup 3 / drill 7",
              sum(1 for q in quiz if q.get("section") == "warmup") == 3 and sum(1 for q in quiz if q.get("section") == "drill") == 7,
              str([q.get("section") for q in quiz]))
        check(f"day {n} all quiz items valid", all(_valid_quiz(q) for q in quiz), str([i for i, q in enumerate(quiz) if not _valid_quiz(q)]))
        check(f"day {n} warmup are first 3", [q["section"] for q in quiz[:3]] == ["warmup"] * 3)
        check(f"day {n} has assignment_prompt", bool(day.get("assignment_prompt", "").strip()), str(day.get("assignment_prompt")))
        note_md = day.get("note_md", "")
        check(f"day {n} has note_md with 3-5 pairs", len(note_md) > 500 and note_md.count("3초컷:") >= 5, str(len(note_md)))
        check(f"day {n} ids d{n}q1..d{n}q10", [q["id"] for q in quiz] == [f"d{n}q{i}" for i in range(1, 11)])
        for q in quiz:
            assert len(q["options"]) == 4 and 0 <= q["answer"] <= 3 and q["explain"]
    d1 = data["days"][0]
    check("day 1 answer letters in explanation match option", "complimentary(B)" in d1["quiz"][0]["explain"] and d1["quiz"][0]["options"][d1["quiz"][0]["answer"]] == "complimentary")
    check("day 7 title is 1주차 누적 모의고사 (20문항)", data["days"][6]["title"] == "1주차 누적 모의고사 (20문항)", data["days"][6]["title"])
    check("day 14 title is 파이널 누적 모의고사 (20문항)", data["days"][13]["title"] == "파이널 누적 모의고사 (20문항)", data["days"][13]["title"])
    check("day 7,14 locked previews", data["days"][6]["locked"] and data["days"][13]["locked"] and data["days"][6]["quiz"] == [])
    check("locked days hide assignment_prompt & note_md", data["days"][3].get("assignment_prompt") == "" and data["days"][3].get("note_md") == "")
    check("day 4 locked and hides quiz", data["days"][3]["locked"] and not data["days"][3]["unlocked"] and data["days"][3]["quiz"] == [])
    check("seed store.json written to DATA_DIR", os.path.exists(os.path.join(tmp, "store.json")))

    r = client.get("/api/days")
    check("GET /api/days -> 200 & 14 days", r.status_code == 200 and len(r.get_json()["days"]) == 14)
    r = client.get("/api/days/2")
    check("GET /api/days/2 -> 10 questions", r.status_code == 200 and len(r.get_json()["day"]["quiz"]) == 10)
    r = client.get("/api/days/15")
    check("GET /api/days/15 -> 404", r.status_code == 404)
    r = client.get("/api/load")
    check("load is deterministic across calls", r.get_json() == data)

    # ---- pages ------------------------------------------------------------
    print("[2] pages")
    r = client.get("/")
    page = r.get_data(as_text=True)
    check("GET / -> 200 html", r.status_code == 200 and "2주 토익 RC" in page)
    for phrase in ("오늘의 짝꿍 노트", "데일리 한 줄 과제", "출석 완료", "출석 현황", "누적 모의고사", "160문항"):
        check(f"index serves '{phrase}'", phrase in page)
    r = client.get("/admin")
    check("GET /admin -> 200 html", r.status_code == 200 and "운영 콘솔" in r.get_data(as_text=True))
    r = client.get("/admin.html")
    check("GET /admin.html -> 200", r.status_code == 200)

    # ---- typography: self-hosted Pretendard (sleek, bold modern sans) -----
    print("[2-0] typography: self-hosted Pretendard + bold display hierarchy")
    font_link = '<link rel="stylesheet" href="/fonts/pretendard/pretendardvariable-dynamic-subset.css"'
    pretendard_stack = "'Pretendard Variable', Pretendard, 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif"
    for fn_name in ("index.html", "quiz.html", "admin.html"):
        txt = texts.get(fn_name, "")
        check(f"{fn_name}: loads self-hosted Pretendard stylesheet", font_link in txt)
        check(f"{fn_name}: legacy serif/mono display fonts removed", "Hahmlet" not in txt and "JetBrains Mono" not in txt)
        check(f"{fn_name}: Pretendard Variable fallback stack", pretendard_stack in txt)
        check(f"{fn_name}: body copy weight 500", re.search(r"font-weight:\s*500", txt) is not None)
    check("index: hero title 900 / -0.03em, section title 800 / -0.03em, price 900 / -0.03em enlarged",
          "font-family: var(--display); font-weight: 900;\n  font-size: clamp(35px, 6.6vw, 60px); line-height: 1.1; letter-spacing: -.03em;" in idx
          and ".sec-title { font-family: var(--display); font-weight: 800; font-size: clamp(25px, 3.8vw, 36px); letter-spacing: -.03em;" in idx
          and ".price-amount { font-family: var(--display); font-size: 30px; font-weight: 900; letter-spacing: -.03em;" in idx)
    check("quiz: hero title 900 / -0.03em and score number 900",
          "font-size: 29px;\n      font-weight: 900;\n      line-height: 1.22;\n      margin: 0 0 8px;\n      letter-spacing: -0.03em;" in texts.get("quiz.html", "")
          and "font-size: 48px;\n      font-weight: 900;\n      letter-spacing: -0.04em;" in texts.get("quiz.html", ""))
    check("admin: page title 900 / -0.03em",
          ".page-title { font-family: var(--display); font-size: clamp(23px, 3.3vw, 30px); font-weight: 900; letter-spacing: -.03em;" in adm)
    font_css = client.get("/fonts/pretendard/pretendardvariable-dynamic-subset.css")
    check("GET font stylesheet -> 200 text/css", font_css.status_code == 200 and "text/css" in (font_css.headers.get("Content-Type") or ""))
    font_css_body = font_css.get_data(as_text=True)
    check("font css points at local woff2 subsets only",
          "url(woff2-dynamic-subset/PretendardVariable.subset.0.woff2)" in font_css_body and "url(http" not in font_css_body)
    font_woff = client.get("/fonts/pretendard/woff2-dynamic-subset/PretendardVariable.subset.0.woff2")
    check("GET font woff2 -> 200 font/woff2", font_woff.status_code == 200 and "font/woff2" in (font_woff.headers.get("Content-Type") or "") and len(font_woff.get_data()) > 10000)
    check("font route blocks path traversal and missing files", client.get("/fonts/../app.py").status_code == 404 and client.get("/fonts/pretendard/nope.woff2").status_code == 404)

    # ---- /quiz (3초컷 함정 모의고사 합본) ---------------------------------
    print("[2a] /quiz: same-domain quiz page + ?source theme switch + study CTA")
    r = client.get("/quiz")
    quiz_html = r.get_data(as_text=True)
    check("GET /quiz -> 200 html", r.status_code == 200 and "text/html" in (r.headers.get("Content-Type") or ""))
    check("GET /quiz serves the 3초컷 함정 모의고사 page", "토익 RC 3초컷 함정 모의고사" in quiz_html and "complementary" in quiz_html and "considerate" in quiz_html)
    r = client.get("/quiz.html")
    check("GET /quiz.html -> 200 same page", r.status_code == 200 and "토익 RC 3초컷 함정 모의고사" in r.get_data(as_text=True))
    check("/quiz served with no-cache headers", "no-cache" in (client.get("/quiz").headers.get("Cache-Control") or ""))
    on_disk_quiz = ""
    quiz_path = os.path.join(APP_DIR, "quiz.html")
    if os.path.exists(quiz_path):
        with open(quiz_path, "r", encoding="utf-8") as fh:
            on_disk_quiz = fh.read()
    check("quiz.html exists in projects/toeic-study", bool(on_disk_quiz))
    check("quiz: no personal info markers", not [mk for mk in BAD_MARKERS if mk in quiz_html])
    check("quiz: no external network resources",
          not re.search(r'\bsrc\s*=\s*["\']https?://', quiz_html)
          and not re.search(r'<link[^>]+href\s*=\s*["\']https?://', quiz_html)
          and not re.search(r"fetch\(\s*['\"]https?://", quiz_html)
          and not re.search(r"url\(\s*['\"]?https?://", quiz_html))
    check("quiz: no alert/confirm/prompt", not re.search(r"\b(?:window\.)?(?:alert|confirm|prompt)\s*\(", quiz_html))
    check("quiz: theme bootstrap reads ?source= + localStorage before paint",
          "location.search" in quiz_html and "source=" in quiz_html and "toeic:theme:source" in quiz_html
          and "setAttribute(\"data-theme\"" in quiz_html)
    check("quiz: pick/moigosa theme aliases mapped in both scripts",
          '"toeic_voca_pick": "pick"' in quiz_html and '"pick": "pick"' in quiz_html
          and '"voca_moigosa": "moigosa"' in quiz_html and '"moigosa": "moigosa"' in quiz_html
          and 'toeic_voca_pick: { theme: "pick"' in quiz_html and 'voca_moigosa: { theme: "moigosa"' in quiz_html)
    check("quiz: study offer shows 1기 얼리버드 pricing + Kakao 1:1 payment note",
          "1기 얼리버드" in quiz_html and "19,900원" in quiz_html and "24,900원" in quiz_html
          and "69쪽 함정 노트 포함" in quiz_html and "입금 안내는 카카오톡 채널 1:1 채팅으로" in quiz_html)
    check("quiz: study application CTA targets same-domain / with ?source=",
          'function studyApplyHref(hash)' in quiz_html and 'return "/?source=" + theme' in quiz_html
          and 'class="cta-btn primary study-apply-link"' in quiz_html and 'href="${studyApplyHref()}"' in quiz_html
          and 'href="${studyApplyHref(\'#inquiry\')}"' in quiz_html and 'data-study-hash="#inquiry"' in quiz_html)
    check("quiz: existing e-book CTA kept as secondary external link (new tab + noopener)",
          'href="https://link.inpock.co.kr/toeic.voca.pick" target="_blank" rel="noopener"' in quiz_html
          and 'class="cta-btn secondary" href="https://link.inpock.co.kr/toeic.voca.pick"' in quiz_html)
    check("quiz: all non-JS href/src are relative or the single e-book link",
          all(h == "https://link.inpock.co.kr/toeic.voca.pick" or h.startswith("/") or h.startswith("#")
              for h in re.findall(r'(?:href|src)="([^"]+)"', re.sub(r'href="\$\{[^}]+\}"', 'href="/"', quiz_html))))

    quiz_scripts = _extract_inline_scripts(quiz_html)
    check("quiz: inline scripts are the head bootstrap + main app", len(quiz_scripts) == 2, str(len(quiz_scripts)))
    if quickjs is not None and len(quiz_scripts) == 2:
        q_boot, q_main = quiz_scripts[0], quiz_scripts[1]
        _QUIZ_HARNESS = r'''
var __store = __STORED__;
var __search = __SEARCH__;
var localStorage = {
  getItem: function (k) { return Object.prototype.hasOwnProperty.call(__store, k) ? __store[k] : null; },
  setItem: function (k, v) { __store[k] = String(v); },
  removeItem: function (k) { delete __store[k]; }
};
function __makeEl(name) {
  var e = { name: name, attrs: {}, classes: [], listeners: {}, textContent: '', innerHTML: '', style: {} };
  e.classList = {
    add: function (c) { if (e.classes.indexOf(c) < 0) e.classes.push(c); },
    remove: function (c) { var i = e.classes.indexOf(c); if (i >= 0) e.classes.splice(i, 1); },
    contains: function (c) { return e.classes.indexOf(c) >= 0; }
  };
  e.setAttribute = function (k, v) { e.attrs[k] = String(v); };
  e.getAttribute = function (k) { return Object.prototype.hasOwnProperty.call(e.attrs, k) ? e.attrs[k] : null; };
  e.addEventListener = function (type, cb) { (e.listeners[type] = e.listeners[type] || []).push(cb); };
  return e;
}
var __root = __makeEl('html');
var __meta = __makeEl('meta');
__meta.setAttribute('content', '#FAF2E1');
var __chipPick = __makeEl('chip'); __chipPick.setAttribute('data-theme-choice', 'pick'); __chipPick.setAttribute('aria-pressed', 'true');
var __chipMoigosa = __makeEl('chip'); __chipMoigosa.setAttribute('data-theme-choice', 'moigosa'); __chipMoigosa.setAttribute('aria-pressed', 'false');
var __chips = [__chipPick, __chipMoigosa];
var __links = [];
var __container = __makeEl('quizContainer');
var __segs = [__makeEl('seg'), __makeEl('seg'), __makeEl('seg')];
var __byId = { quizContainer: __container };
var document = {
  documentElement: __root,
  querySelector: function (sel) { return sel === 'meta[name="theme-color"]' ? __meta : null; },
  querySelectorAll: function (sel) {
    if (sel === '.theme-chip') return __chips;
    if (sel === '.prog-seg') return __segs;
    if (sel === '.study-apply-link') return __links;
    return [];
  },
  getElementById: function (id) { return Object.prototype.hasOwnProperty.call(__byId, id) ? __byId[id] : null; }
};
var window = {
  location: { search: __search, hash: '', href: '/quiz' + __search },
  matchMedia: function () { return { matches: false }; },
  history: null
};
var location = window.location;
var setTimeout = function () { return 1; };
var clearTimeout = function () {};
'''
        _QUIZ_TAIL = r'''
(function () {
  var out = {
    theme: __root.getAttribute('data-theme'),
    meta: __meta.getAttribute('content'),
    stored: Object.prototype.hasOwnProperty.call(__store, 'toeic:theme:source') ? __store['toeic:theme:source'] : null,
    firstHtml: __container.innerHTML,
    pickPressed: __chipPick.getAttribute('aria-pressed'),
    moigosaPressed: __chipMoigosa.getAttribute('aria-pressed')
  };
  var clicks = __chipMoigosa.listeners['click'] || [];
  if (clicks.length) clicks[0].call(__chipMoigosa);
  out.afterClickTheme = __root.getAttribute('data-theme');
  out.afterClickStored = __store['toeic:theme:source'];
  out.afterClickMeta = __meta.getAttribute('content');
  renderQuestion();
  out.afterClickHtml = __container.innerHTML;
  var a = __makeEl('a'); a.setAttribute('data-study-hash', '#inquiry'); __links.push(a);
  var clicksPick = __chipPick.listeners['click'] || [];
  if (clicksPick.length) clicksPick[0].call(__chipPick);
  out.pickLinkHref = a.getAttribute('href');
  out.finalTheme = __root.getAttribute('data-theme');
  return JSON.stringify(out);
})()
'''

        def run_quiz(search="", stored=None):
            st = {"voca_quiz_results": "[true,true,true]"}
            if stored:
                st.update(stored)
            pre = _QUIZ_HARNESS.replace("__STORED__", json.dumps(st)).replace("__SEARCH__", json.dumps(search))
            ctx = quickjs.Context()
            ctx.eval(pre)
            ctx.eval(q_boot)
            ctx.eval(q_main)
            return json.loads(ctx.eval(_QUIZ_TAIL))

        q = run_quiz()
        check("quiz js: default theme pick + study CTA href /?source=pick on result screen",
              q["theme"] == "pick" and q["meta"] == "#FAF2E1" and q["stored"] is None
              and 'href="/?source=pick"' in q["firstHtml"] and "2주 스터디 1기 신청하러 가기" in q["firstHtml"]
              and 'href="/?source=pick#inquiry"' in q["firstHtml"] and "3 / 3" in q["firstHtml"], str(q)[:400])
        check("quiz js: ?source=moigosa -> moigosa theme + CTA href /?source=moigosa",
              run_quiz(search="?source=moigosa")["theme"] == "moigosa"
              and 'href="/?source=moigosa"' in run_quiz(search="?source=moigosa")["firstHtml"]
              and run_quiz(search="?source=moigosa")["stored"] == "voca_moigosa")
        check("quiz js: ?source=pick -> pick theme + CTA href /?source=pick",
              run_quiz(search="?source=pick")["theme"] == "pick"
              and 'href="/?source=pick"' in run_quiz(search="?source=pick")["firstHtml"]
              and run_quiz(search="?source=pick")["stored"] == "toeic_voca_pick")
        qm = run_quiz(search="?source=voca_moigosa")
        check("quiz js: ?source=voca_moigosa (full handle key) -> moigosa theme",
              qm["theme"] == "moigosa" and qm["meta"] == "#F4EFE0", str(qm)[:200])
        qs = run_quiz(stored={"toeic:theme:source": "voca_moigosa"})
        check("quiz js: saved localStorage theme restores moigosa without query",
              qs["theme"] == "moigosa" and 'href="/?source=moigosa"' in qs["firstHtml"])
        check("quiz js: tapping @voca.moigosa chip switches theme, saves, re-renders CTA to /?source=moigosa",
              q["afterClickTheme"] == "moigosa" and q["afterClickStored"] == "voca_moigosa"
              and q["afterClickMeta"] == "#F4EFE0" and 'href="/?source=moigosa"' in q["afterClickHtml"], str(q)[:400])
        check("quiz js: tapping back to @toeic.voca.pick chip syncs study links to /?source=pick#inquiry",
              q["finalTheme"] == "pick" and q["pickLinkHref"] == "/?source=pick#inquiry", str(q.get("pickLinkHref")))

    # ---- /real (@toeic.real.pick 전자책 랜딩 & 판매 페이지) -----------------
    print("[2b] /real: @toeic.real.pick chalkboard landing & ebook sales page")
    r = client.get("/real")
    real_html = r.get_data(as_text=True)
    check("GET /real -> 200 html", r.status_code == 200 and "text/html" in (r.headers.get("Content-Type") or ""))
    check("GET /real.html -> 200 same page", client.get("/real.html").status_code == 200 and "3초컷 실전 바이블" in client.get("/real.html").get_data(as_text=True))
    check("/real served with no-cache headers", "no-cache" in (client.get("/real").headers.get("Cache-Control") or ""))
    check("real: title + book name + @toeic.real.pick",
          "토익 LC/RC" in real_html and "3초컷 실전 바이블" in real_html and "@toeic.real.pick" in real_html)
    check("real: chalkboard identity colors (#132A22 #FAF6EC #D4B254)",
          "#132A22" in real_html and "#FAF6EC" in real_html and "#D4B254" in real_html)
    check("real: launch price 12,900원", "12,900" in real_html and "런칭 특가" in real_html)
    check("real: Kakao channel purchase/inquiry link",
          "pf.kakao.com/_FxgJDX/chat" in real_html and real_html.count("pf.kakao.com/_FxgJDX/chat") >= 3)
    check("real: cross links to /quiz?source=real and /?source=real",
          'href="/quiz?source=real"' in real_html and 'href="/?source=real"' in real_html)
    check("real: intro · TOC · sample preview · buy sections present",
          'id="intro"' in real_html and 'id="toc"' in real_html and 'id="preview"' in real_html and 'id="buy"' in real_html)
    check("real: 6 sample preview images wired to /real/preview/",
          real_html.count("/real/preview/real_preview_0") >= 6)
    for pn in ("real_preview_01_cover.jpg", "real_preview_02_lc2_formula.jpg", "real_preview_03_map_drill.jpg",
               "real_preview_04_rc_conjunction.jpg", "real_preview_05_sentence_insertion.jpg", "real_preview_06_red_pen.jpg"):
        rr = client.get("/real/preview/" + pn)
        check(f"GET /real/preview/{pn} -> 200 image/jpeg",
              rr.status_code == 200 and "image/jpeg" in (rr.headers.get("Content-Type") or "") and len(rr.get_data()) > 20000, str(rr.status_code))
    check("real preview: blocks traversal and unknown/non-image files",
          client.get("/real/preview/../app.py").status_code == 404 and client.get("/real/preview/nope.jpg").status_code == 404)
    check("real: no personal info markers", not [mk for mk in BAD_MARKERS if mk in real_html])
    check("real: no external network resources",
          not re.search(r'\bsrc\s*=\s*["\']https?://', real_html)
          and not re.search(r'<link[^>]+href\s*=\s*["\']https?://', real_html)
          and not re.search(r"url\(\s*['\"]?https?://", real_html))
    check("real: uses self-hosted Pretendard CSS", '/fonts/pretendard/pretendardvariable-dynamic-subset.css' in real_html)
    check("real: responsive viewport meta", 'name="viewport"' in real_html)
    on_disk_real = ""
    real_path = os.path.join(APP_DIR, "real.html")
    if os.path.exists(real_path):
        with open(real_path, "r", encoding="utf-8") as fh:
            on_disk_real = fh.read()
    check("real.html exists in projects/toeic-study", bool(on_disk_real) and "3초컷 실전 바이블" in on_disk_real)

    # ---- attachments ------------------------------------------------------
    print("[3] attachments (seeded notes)")
    r = client.get("/api/days/1/attachment")
    note = r.get_data(as_text=True)
    check("GET day 1 note -> 200 markdown", r.status_code == 200 and "complimentary" in note and "adopt" in note and "personnel" in note)
    check("day 1 note covers 5 pairs", all(w in note for w in ("complementary", "adapt", "quite", "principal", "principle")))
    check("note has attachment disposition", "attachment" in (r.headers.get("Content-Disposition") or ""))
    r = client.get("/api/days/2/attachment")
    note2 = r.get_data(as_text=True)
    check("day 2 note covers 5 pairs", r.status_code == 200 and all(w in note2 for w in ("economical", "compliance", "considerate", "effective", "historic")))
    r = client.get("/api/days/3/attachment")
    note3 = r.get_data(as_text=True)
    check("day 3 note covers 5 pairs", r.status_code == 200 and all(w in note3 for w in ("respective", "sensible", "affect", "expend", "employee")))
    r = client.get("/api/days/4/attachment")
    check("locked day 4 attachment -> 403 locked (prefilled note hidden)", r.status_code == 403 and r.get_json().get("error") == "locked", str(r.status_code))

    # ---- applications -----------------------------------------------------
    print("[4] applications")
    r = client.post("/api/apply", json={"name": "김토익", "contact": "@toeic_kim", "target_score": "850점대", "consent": True})
    body = r.get_json()
    check("POST /api/apply -> 201", r.status_code == 201 and body.get("ok") and not body.get("duplicate"), str(body))
    app_id = body.get("application_id")
    check("application id format APP-XXXX", isinstance(app_id, str) and app_id.startswith("APP-") and len(app_id) == 8)
    r = client.post("/api/apply", json={"name": "김토익", "contact": " @TOEIC_KIM ", "target_score": "850점대"})
    check("duplicate contact -> duplicate:true", r.status_code == 200 and r.get_json().get("duplicate") is True)
    r = client.post("/api/apply", json={"name": "", "contact": "x", "target_score": ""})
    check("invalid apply -> 400 with fields", r.status_code == 400 and "name" in r.get_json().get("fields", {}))
    r = client.post("/api/apply", json={"name": "박함정", "contact": "kakao_park", "target_score": "900점 이상", "consent": True})
    check("second applicant -> 201", r.status_code == 201)
    app2_id = r.get_json().get("application_id")

    r = client.get("/api/applicants")
    body = r.get_json()
    check("GET /api/applicants -> 2 applicants", r.status_code == 200 and len(body.get("applicants", [])) == 2)
    check("stats total=2 pending=2 rate=0", body["stats"]["total"] == 2 and body["stats"]["pending"] == 2 and body["stats"]["confirm_rate"] == 0, str(body["stats"]))
    check("applicants sorted newest first", body["applicants"][0]["id"] == app2_id)

    r = client.post(f"/api/applicants/{app_id}/status", json={"status": "paid"})
    body = r.get_json()
    check("status -> paid", r.status_code == 200 and body["applicant"]["status"] == "paid")
    check("stats after paid: confirmed=1 rate=50.0", body["stats"]["confirmed"] == 1 and body["stats"]["confirm_rate"] == 50.0, str(body["stats"]))
    r = client.post(f"/api/applicants/{app2_id}/status", json={"status": "approved"})
    check("status -> approved", r.status_code == 200 and r.get_json()["applicant"]["status"] == "approved")
    r = client.post(f"/api/applicants/{app_id}/status", json={"status": "bogus"})
    check("invalid status -> 400", r.status_code == 400)
    r = client.post("/api/applicants/APP-ZZZZ/status", json={"status": "paid"})
    check("unknown applicant -> 404", r.status_code == 404)

    # ---- inflow channel (source_channel) -----------------------------------
    print("[4b] inflow channel: source_channel validation & stats")
    r = client.post("/api/apply", json={"name": "이유입", "contact": "@from_pick", "target_score": "900점 이상", "source_channel": "toeic_voca_pick", "consent": True})
    body = r.get_json()
    check("apply with source_channel toeic_voca_pick -> 201", r.status_code == 201 and body["applicant"].get("source_channel") == "toeic_voca_pick", str(body))
    pick_id = body.get("application_id")
    r = client.post("/api/apply", json={"name": "정모이", "contact": "@from_moigosa", "target_score": "800점대", "source_channel": "@voca.moigosa", "consent": True})
    body = r.get_json()
    check("apply with @voca.moigosa handle -> voca_moigosa", r.status_code == 201 and body["applicant"].get("source_channel") == "voca_moigosa", str(body))
    moi_id = body.get("application_id")
    r = client.post("/api/apply", json={"name": "최기타", "contact": "@from_other", "target_score": "700점대", "source_channel": "other", "consent": True})
    check("apply with source_channel other -> 201", r.status_code == 201 and r.get_json()["applicant"].get("source_channel") == "other", str(r.get_json()))
    r = client.post("/api/apply", json={"name": "한누락", "contact": "@no_source", "target_score": "700점대", "consent": True})
    check("apply without source_channel -> defaults to other", r.status_code == 201 and r.get_json()["applicant"].get("source_channel") == "other", str(r.get_json()))
    r = client.post("/api/apply", json={"name": "오류", "contact": "@bad_source", "target_score": "700점대", "source_channel": "instagram_ads", "consent": True})
    check("unknown source_channel -> 400 fields.source_channel", r.status_code == 400 and "source_channel" in r.get_json().get("fields", {}), str(r.get_json()))

    r = client.get("/api/applicants")
    body = r.get_json()
    by = (body.get("stats") or {}).get("by_source", {})
    check("stats.by_source has 3 channels", sorted(by.keys()) == ["other", "toeic_voca_pick", "voca_moigosa"], str(sorted(by.keys())))
    check("by_source labels", by.get("toeic_voca_pick", {}).get("label") == "@toeic.voca.pick" and by.get("voca_moigosa", {}).get("label") == "@voca.moigosa" and by.get("other", {}).get("label") == "기타 / 지인 추천", str(by))
    check("by_source totals pick 1 / moi 1 / other 4", by["toeic_voca_pick"]["total"] == 1 and by["voca_moigosa"]["total"] == 1 and by["other"]["total"] == 4, str({k: v["total"] for k, v in by.items()}))
    check("by_source confirmed other 2, pick 0, moi 0", by["other"]["confirmed"] == 2 and by["toeic_voca_pick"]["confirmed"] == 0 and by["voca_moigosa"]["confirmed"] == 0, str(by))
    rows = {a["id"]: a for a in body["applicants"]}
    check("applicant row carries source_channel & source_label", rows[pick_id].get("source_channel") == "toeic_voca_pick" and rows[pick_id].get("source_label") == "@toeic.voca.pick", str(rows.get(pick_id)))
    check("applicant row without source shows 기타 label", rows[[a["id"] for a in body["applicants"] if a.get("contact") == "@no_source"][0]].get("source_label") == "기타 / 지인 추천")
    check("by_source shares sum to 100", abs(sum(float(v.get("share", 0)) for v in by.values()) - 100.0) < 0.2, str({k: v.get("share") for k, v in by.items()}))

    r = client.post(f"/api/applicants/{pick_id}/status", json={"status": "paid"})
    body = r.get_json()
    by = (body.get("stats") or {}).get("by_source", {})
    check("pick paid -> by_source pick confirmed 1 rate 100", by["toeic_voca_pick"]["confirmed"] == 1 and by["toeic_voca_pick"]["confirm_rate"] == 100.0, str(by.get("toeic_voca_pick")))
    r = client.post(f"/api/applicants/{moi_id}/status", json={"status": "approved"})
    body = r.get_json()
    by = (body.get("stats") or {}).get("by_source", {})
    check("status response includes stats.by_source", bool(by))
    check("moi approved -> pick 1 / moi 1 / other 2 confirmed", by["toeic_voca_pick"]["confirmed"] == 1 and by["voca_moigosa"]["confirmed"] == 1 and by["other"]["confirmed"] == 2, str(by))
    check("by_source rates pick 100 / moi 100 / other 50", by["toeic_voca_pick"]["confirm_rate"] == 100.0 and by["voca_moigosa"]["confirm_rate"] == 100.0 and by["other"]["confirm_rate"] == 50.0, str({k: v["confirm_rate"] for k, v in by.items()}))
    check("status response applicant has source_label", body["applicant"].get("source_label") == "@voca.moigosa", str(body.get("applicant")))
    r = client.get("/api/load")
    raw_load = r.get_data(as_text=True)
    check("applicants' source_channel never in public /api/load", "source_channel" not in raw_load and "@from_pick" not in raw_load)

    # ---- daily assignment / attendance -------------------------------------
    print("[5] daily assignment & attendance API")
    r = client.post("/api/days/1/assignment", json={"name_or_id": "홍길동", "text": "공짜는 complimentary(i), 보완은 complementary(e)"})
    body = r.get_json()
    check("POST day 1 assignment -> 201", r.status_code == 201 and body.get("ok") and body.get("updated") is False, str(body))
    asg_id = (body.get("assignment") or {}).get("id", "")
    check("assignment id format ASG-XXXX", asg_id.startswith("ASG-") and len(asg_id) == 8, asg_id)
    check("assignment saved day/name/text", body["assignment"]["day"] == 1 and body["assignment"]["name_or_id"] == "홍길동" and "complimentary" in body["assignment"]["text"])
    # duplicate name updates the same record
    r = client.post("/api/days/1/assignment", json={"name_or_id": " 홍길동 ", "text": "무료는 complimentary, 보완은 complementary로 기억"})
    body2 = r.get_json()
    check("resubmit same name -> 200 updated", r.status_code == 200 and body2.get("updated") is True and body2["assignment"]["id"] == asg_id, str(body2))
    # anonymous second submission
    r = client.post("/api/days/1/assignment", json={"text": "adapt to 환경, adopt 예산"})
    body3 = r.get_json()
    check("anonymous assignment -> 201 익명", r.status_code == 201 and body3["assignment"]["name_or_id"] == "익명")
    r = client.post("/api/days/2/assignment", json={"name_or_id": "김토익", "text": "in full compliance with는 명사 compliance"})
    check("day 2 assignment -> 201", r.status_code == 201)
    r = client.post("/api/days/1/assignment", json={"name_or_id": "홍길동", "text": "   "})
    check("blank assignment -> 400 fields.text", r.status_code == 400 and "text" in r.get_json().get("fields", {}))
    r = client.post("/api/days/1/assignment", json={"text": "가" * 301})
    check("overlong assignment -> 400 fields.text", r.status_code == 400 and "text" in r.get_json().get("fields", {}))
    r = client.post("/api/days/4/assignment", json={"name_or_id": "홍길동", "text": "잠긴 날 제출"})
    check("locked day assignment -> 403 locked", r.status_code == 403 and r.get_json().get("error") == "locked", str(r.status_code))
    r = client.post("/api/days/99/assignment", json={"text": "범위 밖"})
    check("day 99 assignment -> 404", r.status_code == 404)

    r = client.get("/api/admin/assignments")
    body = r.get_json()
    check("GET /api/admin/assignments -> 200", r.status_code == 200 and body.get("ok"))
    check("admin assignments total=4 (day1 2 + day2 1 + ...)", body["stats"]["total"] == 3 and body["stats"]["by_day"].get("1") == 2 and body["stats"]["by_day"].get("2") == 1, str(body["stats"]))
    check("admin assignments active_days=2", body["stats"]["active_days"] == 2)
    check("admin assignments sorted newest first", all(
        str(body["assignments"][i].get("created_at") or "") >= str(body["assignments"][i + 1].get("created_at") or "")
        for i in range(len(body["assignments"]) - 1)
    ) and {a["day"] for a in body["assignments"]} == {1, 2})
    r = client.get("/api/load")
    raw_load = r.get_data(as_text=True)
    check("assignments never in GET /api/load", "assignments" not in raw_load and "ASG-" not in raw_load and "홍길동" not in raw_load and "김토익" not in raw_load)

    # ---- 1:1 inquiries (private questions & feedback) ----------------------
    print("[5b] 1:1 inquiries: create / validate / list / status / privacy")
    r = client.get("/api/inquiries")
    body = r.get_json()
    check("GET /api/inquiries initially empty -> 200", r.status_code == 200 and body.get("ok") and body.get("inquiries") == [] and body["stats"]["total"] == 0 and body["stats"]["new"] == 0, str(body))

    r = client.post("/api/inquiries", json={"category": "question", "author": "문의닉네임", "contact": "@secret_inquiry_dm", "message": "Day 1 어휘 SECRET_MSG_1234 가 헷갈려요"})
    body = r.get_json()
    check("POST /api/inquiries question -> 201 with INQ id", r.status_code == 201 and body.get("ok") and body.get("inquiry_id", "").startswith("INQ-") and len(body["inquiry_id"]) == 8, str(body))
    inq1 = body.get("inquiry_id")
    check("POST inquiry response returns receipt fields only", body["inquiry"]["category"] == "question" and body["inquiry"]["category_label"] == "질문" and body["inquiry"]["status"] == "new" and body["inquiry"]["author"] == "문의닉네임" and "contact" not in body["inquiry"] and "reply_note" not in body["inquiry"], str(body.get("inquiry")))

    r = client.post("/api/inquiries", json={"category": "feedback", "message": "  Day 칩이 조금 작아서 누르기 불편해요  "})
    body = r.get_json()
    check("POST inquiry anonymous feedback -> 201 author 익명", r.status_code == 201 and body["inquiry"]["author"] == "익명" and body["inquiry"]["category"] == "feedback", str(body))
    inq2 = body.get("inquiry_id")

    r = client.post("/api/inquiries", json={"category": "자료 요청", "author": "자료요청자", "contact": "request@example.com", "message": "전치사 정리 노트를 한 장 더 받고 싶어요"})
    check("POST inquiry category alias '자료 요청' -> request", r.status_code == 201 and r.get_json()["inquiry"]["category"] == "request", str(r.get_json()))
    inq3 = r.get_json().get("inquiry_id")

    r = client.post("/api/inquiries", json={"category": "bogus", "message": "구분이 잘못된 문의입니다"})
    check("invalid category -> 400 fields.category", r.status_code == 400 and "category" in r.get_json().get("fields", {}), str(r.get_json()))
    r = client.post("/api/inquiries", json={"message": "구분이 빠진 문의입니다"})
    check("missing category -> 400 fields.category", r.status_code == 400 and "category" in r.get_json().get("fields", {}))
    r = client.post("/api/inquiries", json={"category": "question", "message": "짧아"})
    check("message under 5 chars -> 400 fields.message", r.status_code == 400 and "message" in r.get_json().get("fields", {}), str(r.get_json()))
    r = client.post("/api/inquiries", json={"category": "question", "message": "가" * 501})
    check("message over 500 chars -> 400 fields.message", r.status_code == 400 and "message" in r.get_json().get("fields", {}))
    r = client.post("/api/inquiries", json={"category": "question", "message": "   "})
    check("blank message -> 400 fields.message", r.status_code == 400 and "message" in r.get_json().get("fields", {}))
    r = client.post("/api/inquiries", json={"category": "question", "author": "가" * 41, "message": "이름이 너무 긴 문의입니다"})
    check("author over 40 chars -> 400 fields.author", r.status_code == 400 and "author" in r.get_json().get("fields", {}))
    r = client.post("/api/inquiries", json={"category": "question", "contact": "@" + "x" * 80, "message": "연락처가 너무 긴 문의입니다"})
    check("contact over 80 chars -> 400 fields.contact", r.status_code == 400 and "contact" in r.get_json().get("fields", {}))
    r = client.post("/api/inquiries", data="not-json", content_type="application/json")
    check("non-JSON inquiry body -> 400", r.status_code == 400)

    r = client.get("/api/inquiries")
    body = r.get_json()
    check("GET /api/inquiries -> 3 inquiries newest first", r.status_code == 200 and len(body["inquiries"]) == 3 and body["inquiries"][0]["id"] == inq3 and body["inquiries"][-1]["id"] == inq1, str([x["id"] for x in body["inquiries"]]))
    st = body["stats"]
    check("inquiry stats total=3 new=3 replied=0 today=3", st["total"] == 3 and st["new"] == 3 and st["replied"] == 0 and st["today"] == 3, str(st))
    check("inquiry stats by_category question/feedback/request each 1", st["by_category"]["question"]["total"] == 1 and st["by_category"]["feedback"]["total"] == 1 and st["by_category"]["request"]["total"] == 1 and st["by_category"]["question"]["label"] == "질문", str(st.get("by_category")))
    row = {x["id"]: x for x in body["inquiries"]}
    check("inquiry row keeps message/contact/reply_note fields for admin", row[inq1]["contact"] == "@secret_inquiry_dm" and "SECRET_MSG_1234" in row[inq1]["message"] and row[inq1]["reply_note"] == "", str(row.get(inq1)))

    r = client.get("/api/inquiries?category=feedback")
    body = r.get_json()
    check("GET /api/inquiries?category=feedback filters list, stats stay global", len(body["inquiries"]) == 1 and body["inquiries"][0]["id"] == inq2 and body["stats"]["total"] == 3, str(body))
    r = client.get("/api/inquiries?status=new")
    check("GET /api/inquiries?status=new returns all 3 new", len(r.get_json()["inquiries"]) == 3)
    r = client.get("/api/inquiries?category=bogus")
    check("GET /api/inquiries invalid filter -> 400", r.status_code == 400)

    r = client.post(f"/api/inquiries/{inq1}/status", json={"status": "replied", "reply_note": "complimentary는 무료, complementary는 보완입니다."})
    body = r.get_json()
    check("POST inquiry status replied + note -> 200", r.status_code == 200 and body["inquiry"]["status"] == "replied" and body["inquiry"]["status_label"] == "답변 완료" and body["inquiry"]["reply_note"].startswith("complimentary") and bool(body["inquiry"]["replied_at"]), str(body)[:300])
    check("status response stats new=2 replied=1", body["stats"]["new"] == 2 and body["stats"]["replied"] == 1, str(body.get("stats")))
    r = client.get("/api/inquiries?status=replied")
    check("GET /api/inquiries?status=replied returns inq1", [x["id"] for x in r.get_json()["inquiries"]] == [inq1])

    r = client.post(f"/api/inquiries/{inq1}/status", json={"reply_note": "메모만 수정"})
    body = r.get_json()
    check("POST inquiry note only keeps replied status", r.status_code == 200 and body["inquiry"]["status"] == "replied" and body["inquiry"]["reply_note"] == "메모만 수정", str(body)[:300])

    r = client.post(f"/api/inquiries/{inq1}/status", json={"status": "new"})
    body = r.get_json()
    check("POST inquiry status new reopens and clears replied_at", r.status_code == 200 and body["inquiry"]["status"] == "new" and body["inquiry"]["replied_at"] == "" and body["stats"]["new"] == 3 and body["stats"]["replied"] == 0, str(body)[:300])

    r = client.post(f"/api/inquiries/{inq2}/status", json={"status": "replied"})
    check("status replied without note keeps existing note", r.status_code == 200 and r.get_json()["inquiry"]["status"] == "replied")

    r = client.post(f"/api/inquiries/{inq1}/status", json={"status": "bogus"})
    check("invalid inquiry status -> 400 fields.status", r.status_code == 400 and "status" in r.get_json().get("fields", {}))
    r = client.post(f"/api/inquiries/{inq1}/status", json={"reply_note": "가" * 1001})
    check("reply_note over 1000 chars -> 400 fields.reply_note", r.status_code == 400 and "reply_note" in r.get_json().get("fields", {}))
    r = client.post(f"/api/inquiries/{inq1}/status", json={})
    check("empty inquiry status payload -> 400", r.status_code == 400)
    r = client.post("/api/inquiries/INQ-ZZZZ/status", json={"status": "replied"})
    check("unknown inquiry id -> 404", r.status_code == 404)

    pub = client.get("/api/load").get_data(as_text=True)
    check("public /api/load never exposes inquiries", "inquiries" not in pub and "INQ-" not in pub and "SECRET_MSG_1234" not in pub and "@secret_inquiry_dm" not in pub and "문의닉네임" not in pub and "reply_note" not in pub)
    for path in ("/api/days", "/api/days/1"):
        raw = client.get(path).get_data(as_text=True)
        check(f"{path} never exposes inquiry content", "SECRET_MSG_1234" not in raw and "INQ-" not in raw and "@secret_inquiry_dm" not in raw)
    check("load keys stay program/days/open_days only", sorted(client.get("/api/load").get_json().keys()) == ["days", "open_days", "program"])

    with open(os.path.join(tmp, "store.json"), "r", encoding="utf-8") as fh:
        stored = json.load(fh)
    check("store.json contains inquiries array with 3 records", isinstance(stored.get("inquiries"), list) and len(stored["inquiries"]) == 3 and stored["inquiries"][0]["id"] == inq1)

    # ---- content manager: create / validate / lock / delete ---------------
    print("[6] content manager: create / validate / lock / delete")
    new_day = {
        "day": 4,
        "title": "단골 짝 단어: respectful vs respectable",
        "topic": "헷갈리는 짝 단어",
        "summary": "테스트용 Day 4",
        "assignment_prompt": "오늘 헷갈린 짝 하나를 한 줄로 적어 보세요.",
        "locked": False,
        "quiz": [
            {
                "trap": "닮은꼴 · 오답률 70%",
                "stem": "The interns were very _______ toward the senior engineers.",
                "options": ["respectable", "respectful", "respective", "respecting"],
                "answer": 1,
                "cut": "존경심을 갖춘 → respectful",
                "explain": "respectful은 '존경하는·예의 바른'입니다.",
            }
        ],
        "attachment": {"type": "none"},
    }
    r = client.post("/api/days", json=new_day)
    body = r.get_json()
    check("POST /api/days (day 4) -> 200 ok", r.status_code == 200 and body.get("ok"), str(body))
    check("new day unlocked, public", body["day"]["unlocked"] and not body["day"]["locked"])
    check("assignment_prompt saved & returned", body["day"]["assignment_prompt"] == new_day["assignment_prompt"])
    check("1-question day defaults to warmup section", body["day"]["quiz"][0]["section"] == "warmup")
    r = client.get("/api/load")
    check("day 4 now public in load", 4 in r.get_json()["open_days"] and len(r.get_json()["days"][3]["quiz"]) == 1)

    # variable question counts: 10-question day with explicit sections
    quiz10 = []
    for i in range(10):
        quiz10.append({
            "id": f"d4q{i + 1}",
            "section": "warmup" if i < 3 else "drill",
            "trap": "품사 자리",
            "stem": "The staff were _______ to receive the new equipment.",
            "options": ["please", "pleased", "pleasing", "pleasure"],
            "answer": 1,
            "cut": "be pleased to = 기뻐하다",
            "explain": "be pleased to는 '~하게 되어 기쁘다'라는 굳어진 표현입니다. 따라서 pleased(B)가 정답입니다.",
        })
    r = client.post("/api/days", json=dict(new_day, quiz=quiz10))
    body = r.get_json()
    check("POST /api/days 10 questions -> 200", r.status_code == 200 and body.get("ok") and body["day"]["question_count"] == 10, str(body)[:200])
    check("10-question sections 3 warmup / 7 drill", body["day"]["warmup_count"] == 3 and body["day"]["drill_count"] == 7, str((body["day"].get("warmup_count"), body["day"].get("drill_count"))))
    r = client.post("/api/days", json=dict(new_day, quiz=quiz10 + [dict(quiz10[0], id="")] * 21))
    check("31 questions -> 400 fields.quiz", r.status_code == 400 and "quiz" in r.get_json().get("fields", {}), str(r.status_code))

    bad = {"day": 4, "title": "", "quiz": [{"stem": "", "options": ["a", "", "c", "d"], "answer": 9, "explain": ""}]}
    r = client.post("/api/days", json=bad)
    fields = r.get_json().get("fields", {})
    check("invalid day payload -> 400 fields", r.status_code == 400 and "title" in fields and "q0.stem" in fields and "q0.options" in fields and "q0.answer" in fields and "q0.explain" in fields, str(fields))
    r = client.post("/api/days", json={"day": 99, "title": "x", "quiz": []})
    check("day 99 -> 400", r.status_code == 400)

    r = client.post("/api/days/4/lock", json={"locked": True})
    check("lock day 4 -> locked", r.status_code == 200 and r.get_json()["day"]["locked"] is True)
    pub4 = client.get("/api/days/4").get_json()["day"]
    check("locked day hides quiz publicly", pub4["locked"] and not pub4["unlocked"] and pub4["quiz"] == [] and pub4["note_md"] == "" and pub4["assignment_prompt"] == "")
    adm4 = [d for d in client.get("/api/admin/days").get_json()["days"] if d["day"] == 4][0]
    check("admin view still shows quiz while locked", adm4["locked"] and len(adm4["quiz"]) == 10 and adm4["question_count"] == 10)
    r = client.post("/api/days/4/lock", json={"locked": False})
    check("unlock day 4 -> unlocked", r.status_code == 200 and r.get_json()["day"]["unlocked"] is True)
    r = client.post("/api/days/9/lock", json={"locked": False})
    check("prefilled day 9 can be unlocked -> 200", r.status_code == 200 and r.get_json()["day"]["unlocked"] is True, str(r.status_code))
    client.post("/api/days/9/lock", json={"locked": True})

    # update with note attachment, keeping quiz ids
    upd = dict(new_day)
    upd["locked"] = True
    upd["attachment"] = {"type": "note", "title": "Day 4 정리 노트", "content": "# Day 4\n- respectful: 존경하는"}
    r = client.post("/api/days", json=upd)
    body = r.get_json()
    check("save with note attachment", r.status_code == 200 and body["day"]["attachment"]["type"] == "note" and body["day"]["has_attachment"], str(body)[:200])
    check("note_md synced from attachment content", "respectful" in body["day"]["note_md"])
    r = client.get("/api/days/4/attachment")
    check("locked note download refused (403)", r.status_code == 403)
    r = client.post("/api/days/4/lock", json={"locked": False})
    r = client.get("/api/days/4/attachment")
    check("unlocked note download -> 200", r.status_code == 200 and "respectful" in r.get_data(as_text=True))

    # keep existing attachment when saving with {keep:true}
    upd2 = dict(new_day)
    upd2["locked"] = False
    upd2["attachment"] = {"keep": True}
    r = client.post("/api/days", json=upd2)
    check("attachment keep:true preserves note", r.status_code == 200 and r.get_json()["day"]["attachment"]["type"] == "note")

    # file attachment (small png-ish bytes)
    blob = b"hello study sheet"
    upd3 = dict(new_day)
    upd3["locked"] = False
    upd3["attachment"] = {"type": "file", "filename": "cheatsheet.txt", "mime": "text/plain", "data": base64.b64encode(blob).decode()}
    r = client.post("/api/days", json=upd3)
    check("save file attachment", r.status_code == 200 and r.get_json()["day"]["attachment"]["type"] == "file")
    r = client.get("/api/days/4/attachment")
    check("file attachment download matches bytes", r.status_code == 200 and r.get_data() == blob)
    # too large
    big = base64.b64encode(b"x" * 120000).decode()
    upd4 = dict(new_day)
    upd4["attachment"] = {"type": "file", "filename": "big.pdf", "mime": "application/pdf", "data": big}
    r = client.post("/api/days", json=upd4)
    check("oversized attachment -> 400", r.status_code == 400 and "attachment" in r.get_json().get("fields", {}))
    # bad mime
    upd5 = dict(new_day)
    upd5["attachment"] = {"type": "file", "filename": "evil.exe", "mime": "application/x-msdownload", "data": base64.b64encode(b"MZ").decode()}
    r = client.post("/api/days", json=upd5)
    check("disallowed mime -> 400", r.status_code == 400)

    r = client.delete("/api/days/4")
    check("DELETE day 4 -> stub locked", r.status_code == 200 and r.get_json()["day"]["locked"] and not r.get_json()["day"]["has_content"] and r.get_json()["day"]["assignment_prompt"] == "")
    r = client.delete("/api/days/4")
    check("DELETE empty day 4 -> 404", r.status_code == 404)
    r = client.post("/api/days/4/lock", json={"locked": False})
    check("unlock cleared (empty) day 4 -> 400", r.status_code == 400 and r.get_json().get("error") == "no_content", str(r.status_code))
    r = client.get("/api/days/4")
    check("cleared day 4 stays empty on re-read (seed merge does not restore it)", r.get_json()["day"]["quiz"] == [] and not r.get_json()["day"]["has_content"])

    # ---- admin guard (ADMIN_PIN, X-User-Role) ------------------------------
    print("[7] admin guard (ADMIN_PIN, X-User-Role)")
    os.environ["ADMIN_PIN"] = "2468"
    try:
        r = client.get("/api/applicants")
        check("PIN set: GET applicants -> 401 pin_required", r.status_code == 401 and r.get_json().get("error") == "pin_required")
        r = client.get("/api/applicants", headers={"X-Admin-Pin": "0000"})
        check("wrong PIN -> 401", r.status_code == 401)
        r = client.get("/api/applicants", headers={"X-Admin-Pin": "2468"})
        check("right PIN -> 200", r.status_code == 200 and r.get_json()["ok"])
        r = client.get("/api/admin/assignments")
        check("PIN set: GET admin assignments -> 401", r.status_code == 401 and r.get_json().get("error") == "pin_required")
        r = client.get("/api/admin/assignments", headers={"X-Admin-Pin": "0000"})
        check("PIN set: wrong PIN assignments -> 401", r.status_code == 401)
        r = client.get("/api/admin/assignments", headers={"X-Admin-Pin": "2468"})
        check("PIN set: right PIN assignments -> 200", r.status_code == 200 and r.get_json()["ok"] and r.get_json()["stats"]["total"] == 3)
        r = client.get("/api/admin/assignments", headers={"X-Admin-Pin": "2468", "X-User-Role": "member"})
        check("X-User-Role member assignments -> 403", r.status_code == 403)
        r = client.post("/api/days/3/lock", json={"locked": True})
        check("PIN set: POST lock without pin -> 401", r.status_code == 401)
        r = client.post("/api/days/3/lock", json={"locked": True}, headers={"X-Admin-Pin": "2468"})
        check("PIN set: POST lock with pin -> 200", r.status_code == 200)
        client.post("/api/days/3/lock", json={"locked": False}, headers={"X-Admin-Pin": "2468"})
        r = client.get("/api/admin/days", headers={"X-Admin-Pin": "2468", "X-User-Role": "member"})
        check("X-User-Role member -> 403", r.status_code == 403)
        r = client.get("/api/admin/days", headers={"X-Admin-Pin": "2468", "X-User-Role": "owner"})
        check("X-User-Role owner -> 200", r.status_code == 200)
        r = client.get("/api/load")
        check("public /api/load works without pin", r.status_code == 200)
        r = client.post("/api/apply", json={"name": "핀테스트", "contact": "@pintest", "target_score": "800점대", "consent": True})
        check("public /api/apply works without pin", r.status_code == 201)
        r = client.post("/api/days/3/assignment", json={"name_or_id": "핀테스트", "text": "공개 Day 과제는 PIN 없이 제출"})
        check("public assignment POST works without pin", r.status_code == 201)
        r = client.get("/api/inquiries")
        check("PIN set: GET inquiries -> 401 pin_required", r.status_code == 401 and r.get_json().get("error") == "pin_required")
        r = client.get("/api/inquiries", headers={"X-Admin-Pin": "0000"})
        check("PIN set: wrong PIN inquiries -> 401", r.status_code == 401)
        r = client.get("/api/inquiries", headers={"X-Admin-Pin": "2468"})
        check("PIN set: right PIN inquiries -> 200", r.status_code == 200 and r.get_json().get("ok") and r.get_json()["stats"]["total"] == 3)
        r = client.get("/api/inquiries", headers={"X-Admin-Pin": "2468", "X-User-Role": "member"})
        check("X-User-Role member inquiries -> 403", r.status_code == 403)
        r = client.post("/api/inquiries/INQ-ZZZZ/status", json={"status": "replied"})
        check("PIN set: inquiry status without pin -> 401", r.status_code == 401)
        r = client.post(f"/api/inquiries/{inq1}/status", json={"status": "replied"}, headers={"X-Admin-Pin": "2468", "X-User-Role": "member"})
        check("PIN set: inquiry status member -> 403", r.status_code == 403, str(r.status_code))
        r = client.post(f"/api/inquiries/{inq1}/status", json={"status": "replied"}, headers={"X-Admin-Pin": "2468"})
        check("PIN set: inquiry status with pin -> 200", r.status_code == 200 and r.get_json()["inquiry"]["status"] == "replied")
        r = client.post("/api/inquiries", json={"category": "question", "message": "PIN 없이 공개 문의 접수됩니다"})
        check("public POST /api/inquiries works without pin", r.status_code == 201)
    finally:
        os.environ.pop("ADMIN_PIN", None)

    # ---- seed file shipped in data/store.json ------------------------------
    print("[8] seed file shipped in data/store.json")
    seed_path = os.path.join(APP_DIR, "data", "store.json")
    check("data/store.json exists", os.path.exists(seed_path))
    with open(seed_path, "r", encoding="utf-8") as fh:
        shipped = json.load(fh)
    check("shipped store version 2", shipped.get("version") == 2)
    check("shipped store has Day 1-3 quizzes (10 each)", all(len(shipped["days"][str(d)]["quiz"]) == 10 for d in (1, 2, 3)))
    check("shipped store Day 1-3 sections 3/7", all(
        sum(1 for q in shipped["days"][str(d)]["quiz"] if q.get("section") == "warmup") == 3 and
        sum(1 for q in shipped["days"][str(d)]["quiz"] if q.get("section") == "drill") == 7
        for d in (1, 2, 3)))
    check("shipped store has assignment prompts & note_md", all(shipped["days"][str(d)].get("assignment_prompt") and shipped["days"][str(d)].get("note_md") for d in (1, 2, 3)))
    check("shipped store day 7/14 mock titles", shipped["days"]["7"]["title"] == "1주차 누적 모의고사 (20문항)" and shipped["days"]["14"]["title"] == "파이널 누적 모의고사 (20문항)")
    check("shipped store has 14 days, 0 applicants, 0 assignments", len(shipped["days"]) == 14 and shipped.get("applicants") == [] and shipped.get("assignments") == {})
    check("shipped store keeps version 2 and has inquiries: []", shipped.get("version") == 2 and shipped.get("inquiries") == [])
    check("shipped store program.open_chat_url + label = 1기 오픈채팅방 (출석 인증 · 분위기방)",
          shipped.get("program", {}).get("open_chat_url") == "https://open.kakao.com/o/sB0KSe2i"
          and shipped.get("program", {}).get("open_chat_label") == "1기 오픈채팅방 (출석 인증 · 분위기방)",
          str(shipped.get("program", {}).get("open_chat_url")))
    check("shipped store program matches SEED program (incl. open_chat_url)",
          shipped.get("program") == m.SEED["program"])

    # ---- Day 1–14 full curriculum completeness (160 questions) -------------
    print("[8b] Day 1–14 curriculum completeness (160 questions / 14 notes / prompts)")
    LETTERS = "ABCD"
    MOCK_DAYS = (7, 14)
    WEEKDAY_DAYS = tuple(d for d in range(1, 15) if d not in MOCK_DAYS)
    PLACEHOLDERS = ("준비 중", "TODO", "TBD", "placeholder", "Lorem", "Coming soon")
    day_topics = []
    all_ids, all_stems, all_explains, all_notes, all_cuts = [], [], [], [], []
    total_q = 0
    structure_problems = []
    placeholder_hits = []
    letter_mismatch = []
    for d in range(1, 15):
        raw = shipped["days"].get(str(d))
        if not isinstance(raw, dict):
            structure_problems.append(f"day {d}: missing")
            continue
        quiz = raw.get("quiz") or []
        want = 20 if d in MOCK_DAYS else 10
        total_q += len(quiz)
        day_topics.append(raw.get("topic") or "")
        if len(quiz) != want:
            structure_problems.append(f"day {d}: {len(quiz)} != {want}")
        if [q.get("id") for q in quiz] != [f"d{d}q{i}" for i in range(1, want + 1)]:
            structure_problems.append(f"day {d}: ids")
        sec = [q.get("section") for q in quiz]
        if d in MOCK_DAYS:
            if sec != ["drill"] * 20:
                structure_problems.append(f"day {d}: mock sections")
        else:
            if sec != ["warmup"] * 3 + ["drill"] * 7:
                structure_problems.append(f"day {d}: weekday sections")
        if not all(_valid_quiz(q) for q in quiz):
            structure_problems.append(f"day {d}: invalid quiz item")
        for q in quiz:
            opts = q.get("options") or [""] * 4
            ans_i = int(q.get("answer", 0))
            if f"{opts[ans_i]}({LETTERS[ans_i]})" not in (q.get("explain") or ""):
                letter_mismatch.append(q.get("id"))
            all_ids.append(q.get("id"))
            all_stems.append(q.get("stem"))
            all_explains.append(q.get("explain"))
            all_cuts.append(q.get("cut"))
        note = raw.get("note_md") or ""
        att = raw.get("attachment")
        all_notes.append(note)
        if len(note) < 500 or note.count("3초컷:") != 5:
            structure_problems.append(f"day {d}: note pairs")
        if not (isinstance(att, dict) and att.get("type") == "note" and att.get("content") == note and att.get("size") == len(note.encode("utf-8"))):
            structure_problems.append(f"day {d}: note attachment")
        for field in ("topic", "title", "summary", "assignment_prompt"):
            if not (raw.get(field) or "").strip():
                structure_problems.append(f"day {d}: {field} empty")
        blob = " ".join([note, raw.get("title") or "", raw.get("summary") or "", raw.get("assignment_prompt") or ""] + [f"{q.get('stem', '')} {q.get('explain', '')} {q.get('cut', '')}" for q in quiz])
        for ph in PLACEHOLDERS:
            if ph in blob:
                placeholder_hits.append(f"day {d}: {ph}")
    check("curriculum: 14 days all present with valid schema (10 weekday / 20 mock, 3 warmup + 7 drill)", len(shipped.get("days", {})) == 14 and not structure_problems, str(structure_problems[:6]))
    check("curriculum: weekday 12 days x 10 + mock 2 days x 20 = total 160 questions", total_q == 160 and len(WEEKDAY_DAYS) == 12, str(total_q))
    check("curriculum: every day has a distinct trap theme (14 unique topics)", len(set(day_topics)) == 14 and all(day_topics), str(day_topics))
    check("curriculum: 160 unique question ids", len(all_ids) == 160 and len(set(all_ids)) == 160)
    check("curriculum: no duplicate stems across 160 questions", len(set(all_stems)) == 160, str(len(set(all_stems))))
    check("curriculum: no duplicate explanations across 160 questions", len(set(all_explains)) == 160, str(len(set(all_explains))))
    check("curriculum: no duplicate 3초컷 cut lines across 160 questions", len(set(all_cuts)) == 160, str(len(set(all_cuts))))
    check("curriculum: explanation answer letter matches option index for all 160", not letter_mismatch, str(letter_mismatch[:8]))
    check("curriculum: all 14 notes are distinct 5-pair notes (3초컷 x5)", len(set(all_notes)) == 14 and all(n.count("3초컷:") == 5 for n in all_notes))
    check("curriculum: no placeholder/TODO text in any day content", not placeholder_hits, str(placeholder_hits[:6]))
    check("curriculum: day 4–14 prefilled but locked; day 1–3 open previews", all(shipped["days"][str(d)].get("locked") is True for d in range(4, 15)) and all(shipped["days"][str(d)].get("locked") is False for d in (1, 2, 3)))
    check("curriculum: day 14 asks for a completion reflection (완주 소감)", "완주" in shipped["days"]["14"].get("assignment_prompt", "") and "소감" in shipped["days"]["14"].get("assignment_prompt", ""))
    check("curriculum: day 7 asks for a review assignment (틀린 문항/한 줄)", "틀린" in shipped["days"]["7"].get("assignment_prompt", "") and "한 줄" in shipped["days"]["7"].get("assignment_prompt", ""))
    check("curriculum: program.total_questions == 160", shipped.get("program", {}).get("total_questions") == 160 and shipped.get("program", {}).get("duration_days") == 14)
    pub_views = [m._day_view(d, shipped["days"][str(d)], admin=False) for d in range(1, 15)]
    adm_views = [m._day_view(d, shipped["days"][str(d)], admin=True) for d in range(1, 15)]
    check("curriculum: public view locks Day 4–14 content (quiz/note/attachment/prompt hidden, has_content kept)",
          all(pub_views[d - 1]["locked"] and not pub_views[d - 1]["unlocked"] and pub_views[d - 1]["quiz"] == [] and pub_views[d - 1]["note_md"] == "" and pub_views[d - 1]["attachment"] is None and pub_views[d - 1]["assignment_prompt"] == "" and pub_views[d - 1]["has_content"] and pub_views[d - 1]["title"] for d in range(4, 15))
          and [v["unlocked"] for v in pub_views[:3]] == [True, True, True])
    adm_counts = [v["question_count"] for v in adm_views]
    check("curriculum: admin view shows 10 questions per weekday and 20 per mock day (sum 160)",
          adm_counts == [10, 10, 10, 10, 10, 10, 20, 10, 10, 10, 10, 10, 10, 20] and sum(adm_counts) == 160, str(adm_counts))
    check("curriculum: admin view exposes prefilled Day 4–14 quiz, note & prompt",
          all(adm_views[d - 1]["has_content"] and adm_views[d - 1]["note_md"] and adm_views[d - 1]["has_attachment"] and adm_views[d - 1]["assignment_prompt"] for d in range(4, 15)))
    check("curriculum: admin view weekday warmup/drill counts 3/7, mock 0/20",
          all((adm_views[d - 1]["warmup_count"], adm_views[d - 1]["drill_count"]) == ((0, 20) if d in MOCK_DAYS else (3, 7)) for d in range(1, 15)))

    # ---- v1 -> v2 migration -------------------------------------------------
    print("[9] v1 store migration")
    mig_dir = tempfile.mkdtemp(prefix="toeic-mig-")
    try:
        v1 = {
            "version": 1,
            "updated_at": "2026-12-20T06:30:00+09:00",
            "program": {"title": "old", "handles": []},
            "days": {
                "1": {"day": 1, "week": 1, "topic": "헷갈리는 짝 단어", "title": "한 끗 철자 짝꿍 3종", "summary": "old", "locked": False, "upcoming": False,
                      "quiz": [{"id": "d1q1"}, {"id": "d1q2"}, {"id": "d1q3"}], "attachment": {"type": "note", "content": "old note"}},
                "2": {"day": 2, "week": 1, "topic": "", "title": "Admin edited day 2", "summary": "", "locked": False, "upcoming": False,
                      "quiz": [{"id": "d2q1", "stem": "x", "options": ["a", "b", "c", "d"], "answer": 0, "explain": "y"}], "attachment": None},
                "4": {"day": 4, "week": 1, "topic": "", "title": "", "summary": "", "locked": True, "upcoming": True, "quiz": [], "attachment": None},
                "7": {"day": 7, "week": 1, "topic": "주간 복습", "title": "Week 1 함정 총정리 3문항", "summary": "old", "locked": True, "upcoming": True, "quiz": [], "attachment": None},
                "14": {"day": 14, "week": 2, "topic": "최종 점검", "title": "2주 완주 최종 점검 3문항", "summary": "old", "locked": True, "upcoming": True, "quiz": [], "attachment": None},
            },
            "applicants": [{"id": "APP-TEST", "name": "김신청", "contact": "@keep_me", "status": "pending"}],
            "assignments": {"1": [{"id": "ASG-AAAA", "day": 1, "name_or_id": "홍길동", "text": "keep me"}]},
        }
        with open(os.path.join(mig_dir, "store.json"), "w", encoding="utf-8") as fh:
            json.dump(v1, fh, ensure_ascii=False)
        old_env = os.environ.get("DATA_DIR")
        # import a fresh module instance so migration reads mig_dir
        spec = __import__("importlib.util").util.spec_from_file_location("app_mig", os.path.join(APP_DIR, "app.py"))
        m2 = __import__("importlib.util").util.module_from_spec(spec)
        os.environ["DATA_DIR"] = mig_dir
        spec.loader.exec_module(m2)
        c2 = m2.app.test_client()
        mig = c2.get("/api/load").get_json()
        check("migration: untouched v1 day 1 replaced with 10 questions", len(mig["days"][0]["quiz"]) == 10 and mig["days"][0]["title"] == "한 끗 철자 짝꿍 5쌍")
        check("migration: admin-edited day 2 kept", mig["days"][1]["title"] == "Admin edited day 2" and len(mig["days"][1]["quiz"]) == 1)
        check("migration: day 7/14 mock titles refreshed", mig["days"][6]["title"] == "1주차 누적 모의고사 (20문항)" and mig["days"][13]["title"] == "파이널 누적 모의고사 (20문항)")
        check("migration: program upgraded", mig["program"].get("total_questions") == 160 and mig["program"].get("daily_questions") == 10)
        r = c2.get("/api/applicants")
        check("migration: applicants preserved", r.get_json()["stats"]["total"] == 1 and r.get_json()["applicants"][0]["contact"] == "@keep_me")
        r = c2.get("/api/admin/assignments")
        check("migration: assignments preserved", r.get_json()["stats"]["total"] == 1 and r.get_json()["assignments"][0]["text"] == "keep me")
        r = c2.get("/api/applicants")
        mig_apps = r.get_json()
        check("migration: legacy applicant without source_channel counted in 기타",
              mig_apps["stats"]["by_source"]["other"]["total"] == 1 and mig_apps["applicants"][0].get("source_label") == "기타 / 지인 추천",
              str(mig_apps.get("stats", {}).get("by_source")))
        with open(os.path.join(mig_dir, "store.json"), encoding="utf-8") as fh:
            saved = json.load(fh)
        check("migration: store version bumped to 2", saved.get("version") == 2)
        r = c2.get("/api/inquiries")
        check("migration: legacy store without inquiries key -> empty list", r.status_code == 200 and r.get_json()["inquiries"] == [] and r.get_json()["stats"]["total"] == 0)
        r = c2.post("/api/inquiries", json={"category": "question", "message": "마이그레이션 뒤 첫 문의 접수"})
        check("migration: inquiry POST works on migrated store", r.status_code == 201)
        r = c2.get("/api/load")
        check("migration: inquiry still hidden from public load", "마이그레이션 뒤" not in r.get_data(as_text=True) and "inquiries" not in r.get_data(as_text=True))
        if old_env is None:
            os.environ.pop("DATA_DIR", None)
        else:
            os.environ["DATA_DIR"] = old_env
    finally:
        shutil.rmtree(mig_dir, ignore_errors=True)

    # ---- v2 store compatibility (no inquiries key yet) ---------------------
    print("[9b] v2 store without 'inquiries' key stays compatible")
    v2_dir = tempfile.mkdtemp(prefix="toeic-v2-compat-")
    try:
        with open(seed_path, "r", encoding="utf-8") as fh:
            v2 = json.load(fh)
        v2.pop("inquiries", None)
        v2["applicants"] = [{"id": "APP-KEEP", "name": "기존신청", "contact": "@keep_v2", "target_score": "800점대", "source_channel": "voca_moigosa", "status": "pending", "created_at": "2026-12-20T06:00:00+09:00", "updated_at": "2026-12-20T06:00:00+09:00"}]
        v2["assignments"] = {"1": [{"id": "ASG-KEEP", "day": 1, "name_or_id": "홍길동", "text": "기존 과제 유지", "created_at": "2026-12-20T06:00:00+09:00", "updated_at": "2026-12-20T06:00:00+09:00"}]}
        with open(os.path.join(v2_dir, "store.json"), "w", encoding="utf-8") as fh:
            json.dump(v2, fh, ensure_ascii=False)
        old_env = os.environ.get("DATA_DIR")
        spec = __import__("importlib.util").util.spec_from_file_location("app_v2c", os.path.join(APP_DIR, "app.py"))
        m3 = __import__("importlib.util").util.module_from_spec(spec)
        os.environ["DATA_DIR"] = v2_dir
        spec.loader.exec_module(m3)
        c3 = m3.app.test_client()
        r = c3.get("/api/inquiries")
        check("v2 compat: missing inquiries key read as empty list", r.status_code == 200 and r.get_json()["inquiries"] == [])
        r = c3.get("/api/applicants")
        check("v2 compat: applicants untouched", r.get_json()["stats"]["total"] == 1 and r.get_json()["applicants"][0]["contact"] == "@keep_v2")
        r = c3.get("/api/admin/assignments")
        check("v2 compat: assignments untouched", r.get_json()["stats"]["total"] == 1 and r.get_json()["assignments"][0]["text"] == "기존 과제 유지")
        r = c3.post("/api/inquiries", json={"category": "request", "message": "기존 v2 스토어에 문의 추가"})
        check("v2 compat: inquiry appended to existing v2 store", r.status_code == 201)
        with open(os.path.join(v2_dir, "store.json"), "r", encoding="utf-8") as fh:
            saved2 = json.load(fh)
        check("v2 compat: version stays 2 and existing data preserved alongside inquiries", saved2.get("version") == 2 and len(saved2.get("inquiries", [])) == 1 and len(saved2.get("applicants", [])) == 1 and saved2["assignments"]["1"][0]["id"] == "ASG-KEEP" and len(saved2["days"]["1"]["quiz"]) == 10)
        if old_env is None:
            os.environ.pop("DATA_DIR", None)
        else:
            os.environ["DATA_DIR"] = old_env
    finally:
        shutil.rmtree(v2_dir, ignore_errors=True)

    # ---- v2 store Day 4–14 auto-merge (old mini-app store upgrade) ---------
    print("[9c] v2 store auto-merge: prefilled Day 4–14 backfilled on first read")
    old_dir = tempfile.mkdtemp(prefix="toeic-merge-")
    try:
        with open(seed_path, "r", encoding="utf-8") as fh:
            old = json.load(fh)
        old.pop("inquiries", None)
        old["program"]["total_questions"] = 180
        old["program"]["open_days_label"] = "Day 1–3 무료 맛보기 공개 중 (구버전)"
        for d in range(4, 15):
            old["days"][str(d)] = {
                "day": d, "week": 1 if d <= 7 else 2,
                "topic": "예전 주제", "title": "예전 예고 제목", "summary": "예전 요약",
                "locked": True, "upcoming": True, "assignment_prompt": "", "note_md": "",
                "quiz": [], "attachment": None, "updated_at": "2026-12-20T07:10:00+09:00",
            }
        del old["days"]["8"]  # missing day key must also be filled
        old["days"]["5"] = {
            "day": 5, "week": 1, "topic": "관리자 주제", "title": "관리자가 수정한 Day 5", "summary": "관리자 요약",
            "locked": False, "upcoming": False, "assignment_prompt": "관리자 과제", "note_md": "",
            "quiz": [{"id": "d5q1", "section": "warmup", "trap": "관리자 문항", "stem": "The staff were _______ to hear the news.",
                      "options": ["please", "pleased", "pleasing", "pleasure"], "answer": 1,
                      "cut": "be pleased to = 기뻐하다", "explain": "be pleased to는 '~하게 되어 기쁘다'라는 표현입니다. 따라서 pleased(B)가 정답입니다."}],
            "attachment": None, "updated_at": "2026-12-20T07:30:00+09:00",
        }
        old["days"]["6"]["cleared"] = True  # admin-deleted day must stay empty
        old["applicants"] = [{"id": "APP-OLD", "name": "기존신청", "contact": "@old_keep", "target_score": "850점대", "source_channel": "toeic_voca_pick", "status": "paid", "created_at": "2026-12-19T10:00:00+09:00", "updated_at": "2026-12-19T10:00:00+09:00"}]
        old["assignments"] = {"1": [{"id": "ASG-OLD", "day": 1, "name_or_id": "홍길동", "text": "기존 과제", "created_at": "2026-12-19T10:00:00+09:00", "updated_at": "2026-12-19T10:00:00+09:00"}]}
        with open(os.path.join(old_dir, "store.json"), "w", encoding="utf-8") as fh:
            json.dump(old, fh, ensure_ascii=False)
        old_env = os.environ.get("DATA_DIR")
        spec = __import__("importlib.util").util.spec_from_file_location("app_merge", os.path.join(APP_DIR, "app.py"))
        m4 = __import__("importlib.util").util.module_from_spec(spec)
        os.environ["DATA_DIR"] = old_dir
        spec.loader.exec_module(m4)
        c4 = m4.app.test_client()
        lr = c4.get("/api/load").get_json()
        check("merge: open_days stays [1,2,3] + admin's open Day 5 (merged Day 4–14 stay locked)", lr.get("open_days") == [1, 2, 3, 5], str(lr.get("open_days")))
        check("merge: program refreshed to 160 questions", lr["program"].get("total_questions") == 160 and lr["program"].get("open_days_label") == shipped["program"].get("open_days_label"), str(lr["program"].get("total_questions")))
        check("merge: existing store gains program.open_chat_url (1기 오픈채팅방)",
              lr["program"].get("open_chat_url") == "https://open.kakao.com/o/sB0KSe2i"
              and lr["program"].get("open_chat_label") == "1기 오픈채팅방 (출석 인증 · 분위기방)", str(lr["program"].get("open_chat_url")))
        adm = {d["day"]: d for d in c4.get("/api/admin/days").get_json()["days"]}
        check("merge: Day 4–14 placeholder stubs backfilled (10 weekday / 20 mock, incl. missing Day 8)",
              all(adm[d]["question_count"] == (20 if d in (7, 14) else 10) for d in (4, 7, 8, 9, 10, 11, 12, 13, 14)),
              str({d: adm[d]["question_count"] for d in range(4, 15)}))
        check("merge: backfilled days stay locked (no accidental unlock)", all(adm[d]["locked"] and not adm[d]["unlocked"] for d in (4, 7, 8, 13, 14)))
        check("merge: admin-customised Day 5 kept (title + 1 custom question, unlocked)",
              adm[5]["title"] == "관리자가 수정한 Day 5" and adm[5]["question_count"] == 1 and adm[5]["unlocked"] and adm[5]["assignment_prompt"] == "관리자 과제",
              str((adm[5]["title"], adm[5]["question_count"])))
        check("merge: admin-cleared Day 6 stays empty", adm[6]["question_count"] == 0 and not adm[6]["has_content"] and adm[6]["locked"])
        check("merge: backfilled Day 4 carries 5-pair note + attachment + prompt", adm[4]["has_attachment"] and adm[4]["note_md"].count("3초컷:") == 5 and bool(adm[4]["assignment_prompt"]))
        pub = lr["days"]
        check("merge: public load still hides backfilled Day 4–14 quiz/notes",
              all(pub[d - 1]["quiz"] == [] and pub[d - 1]["note_md"] == "" for d in (4, 7, 8, 13, 14)) and len(pub[4]["quiz"]) == 1)
        with open(os.path.join(old_dir, "store.json"), "r", encoding="utf-8") as fh:
            saved_old = json.load(fh)
        check("merge: store version stays 2 and merged content persisted",
              saved_old.get("version") == 2 and len(saved_old["days"]["4"]["quiz"]) == 10 and len(saved_old["days"]["8"]["quiz"]) == 10 and saved_old["days"]["6"]["quiz"] == [] and saved_old["days"]["5"]["title"] == "관리자가 수정한 Day 5")
        check("merge: applicants & assignments preserved",
              len(saved_old.get("applicants", [])) == 1 and saved_old["applicants"][0]["id"] == "APP-OLD" and saved_old["assignments"]["1"][0]["id"] == "ASG-OLD")
        check("merge: inquiries default added as empty list", saved_old.get("inquiries") == [])
        first_updated = saved_old.get("updated_at")
        c4.get("/api/load")
        with open(os.path.join(old_dir, "store.json"), "r", encoding="utf-8") as fh:
            saved_old2 = json.load(fh)
        check("merge: second read is a no-op (no repeated rewrite)", saved_old2.get("updated_at") == first_updated and len(saved_old2["days"]["4"]["quiz"]) == 10)
        check("merge: merged Day 4–14 content matches shipped seed exactly",
              all(saved_old2["days"][str(d)]["quiz"] == shipped["days"][str(d)]["quiz"] for d in (4, 7, 8, 9, 10, 11, 12, 13, 14)))
        if old_env is None:
            os.environ.pop("DATA_DIR", None)
        else:
            os.environ["DATA_DIR"] = old_env
    finally:
        shutil.rmtree(old_dir, ignore_errors=True)

    # ---- live server smoke test -------------------------------------------
    print("[10] live server smoke test (python3 app.py + HTTP)")
    live_dir = tempfile.mkdtemp(prefix="toeic-live-")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = dict(os.environ, DATA_DIR=live_dir, PORT=str(port), HOST="127.0.0.1")
    env.pop("ADMIN_PIN", None)
    proc = subprocess.Popen([sys.executable, "app.py"], cwd=APP_DIR, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    base = f"http://127.0.0.1:{port}"
    try:
        ready = False
        for _ in range(60):
            try:
                with urllib.request.urlopen(base + "/api/load", timeout=1) as resp:
                    if resp.status == 200:
                        ready = True
                        break
            except Exception:
                time.sleep(0.15)
        check("live server responded on /api/load", ready)
        if ready:
            with urllib.request.urlopen(base + "/api/load", timeout=3) as resp:
                live_load = json.loads(resp.read().decode("utf-8"))
                check("live /api/load day1 has 10 questions", len(live_load["days"][0]["quiz"]) == 10 and live_load["open_days"] == [1, 2, 3])
                check("live /api/load has no assignments key", "assignments" not in live_load)
            with urllib.request.urlopen(base + "/", timeout=3) as resp:
                html = resp.read().decode("utf-8")
                check("live GET / -> html", resp.status == 200 and "3초컷 함정 챌린지" in html and "오늘의 짝꿍 노트" in html)
            with urllib.request.urlopen(base + "/admin", timeout=3) as resp:
                adm_html = resp.read().decode("utf-8")
                check("live GET /admin -> html", resp.status == 200 and "운영 콘솔 · TOEIC 3초컷" in adm_html)
            with urllib.request.urlopen(base + "/quiz", timeout=3) as resp:
                q_html = resp.read().decode("utf-8")
                check("live GET /quiz -> html", resp.status == 200 and "토익 RC 3초컷 함정 모의고사" in q_html and "studyApplyHref" in q_html)
            with urllib.request.urlopen(base + "/quiz?source=moigosa", timeout=3) as resp:
                q_html_m = resp.read().decode("utf-8")
                check("live GET /quiz?source=moigosa -> same page (client-side theme switch)", resp.status == 200 and "토익 RC 3초컷 함정 모의고사" in q_html_m)
            req = urllib.request.Request(
                base + "/api/apply",
                data=json.dumps({"name": "라이브", "contact": "@live_test", "target_score": "800점대", "source_channel": "toeic_voca_pick", "consent": True}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                check("live POST /api/apply -> 201", resp.status == 201 and body.get("ok"))
                check("live apply returns source_channel", (body.get("applicant") or {}).get("source_channel") == "toeic_voca_pick")
            with urllib.request.urlopen(base + "/api/applicants", timeout=3) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                check("live GET /api/applicants -> 1 applicant", resp.status == 200 and len(body["applicants"]) == 1)
                check("live applicants stats.by_source pick total 1", body["stats"]["by_source"]["toeic_voca_pick"]["total"] == 1 and body["applicants"][0].get("source_label") == "@toeic.voca.pick")
            req = urllib.request.Request(
                base + "/api/days/1/assignment",
                data=json.dumps({"name_or_id": "홍길동", "text": " complimentary는 무료의 뜻"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                check("live POST /api/days/1/assignment -> 201", resp.status == 201 and body.get("ok") and body["assignment"]["name_or_id"] == "홍길동")
            with urllib.request.urlopen(base + "/api/admin/assignments", timeout=3) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                check("live GET /api/admin/assignments -> 1 row", resp.status == 200 and body["stats"]["total"] == 1 and body["assignments"][0]["day"] == 1)
            req = urllib.request.Request(
                base + "/api/inquiries",
                data=json.dumps({"category": "question", "author": "라이브문의", "contact": "@live_q", "message": "라이브 서버 문의 접수 테스트입니다"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                check("live POST /api/inquiries -> 201", resp.status == 201 and body.get("ok") and str(body.get("inquiry_id", "")).startswith("INQ-"))
                live_inq = body.get("inquiry_id")
            with urllib.request.urlopen(base + "/api/inquiries", timeout=3) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                check("live GET /api/inquiries -> 1 new", resp.status == 200 and body["stats"]["total"] == 1 and body["stats"]["new"] == 1 and body["inquiries"][0]["id"] == live_inq)
            req = urllib.request.Request(
                base + f"/api/inquiries/{live_inq}/status",
                data=json.dumps({"status": "replied", "reply_note": "라이브 답변 메모"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                check("live POST inquiry status -> replied", resp.status == 200 and body["inquiry"]["status"] == "replied" and body["stats"]["new"] == 0)
            with urllib.request.urlopen(base + "/api/load", timeout=3) as resp:
                raw_live = resp.read().decode("utf-8")
                check("live /api/load still hides inquiries", "inquiries" not in raw_live and "라이브 서버 문의" not in raw_live and "INQ-" not in raw_live)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        out = proc.stdout.read() if proc.stdout else ""
        check("live server stopped cleanly (returncode %s)" % proc.returncode, proc.returncode in (0, -15, 143))
        if out and "Traceback" in out:
            print("  server output had traceback:\n" + out[-800:])

    # ---- production deploy package ----------------------------------------
    print("[11] production deploy package (requirements / Procfile / render.yaml)")
    req_path = os.path.join(APP_DIR, "requirements.txt")
    proc_path = os.path.join(APP_DIR, "Procfile")
    render_path = os.path.join(APP_DIR, "render.yaml")
    check("requirements.txt exists", os.path.exists(req_path))
    req_txt = ""
    if os.path.exists(req_path):
        with open(req_path, "r", encoding="utf-8") as fh:
            req_txt = fh.read()
    check("requirements.txt declares Flask>=3.0", re.search(r"^\s*Flask\s*>=\s*3\.0\s*$", req_txt, re.M | re.I) is not None, req_txt)
    check("requirements.txt declares gunicorn>=21.2", re.search(r"^\s*gunicorn\s*>=\s*21\.2\s*$", req_txt, re.M | re.I) is not None, req_txt)
    check("requirements.txt declares psycopg[binary]>=3.1", re.search(r"^\s*psycopg\[binary\]\s*>=\s*3\.1\s*$", req_txt, re.M | re.I) is not None, req_txt)
    proc_txt = ""
    if os.path.exists(proc_path):
        with open(proc_path, "r", encoding="utf-8") as fh:
            proc_txt = fh.read()
    check("Procfile exists with the exact gunicorn web command",
          "web: gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 app:app" in proc_txt.splitlines(), proc_txt)
    render_txt = ""
    if os.path.exists(render_path):
        with open(render_path, "r", encoding="utf-8") as fh:
            render_txt = fh.read()
    check("render.yaml exists", bool(render_txt.strip()))
    check("render.yaml: free web service toeic-rc-study (python runtime)",
          re.search(r"^\s*(?:-\s*)?type:\s*web\s*$", render_txt, re.M) is not None
          and re.search(r"^\s*name:\s*toeic-rc-study\s*$", render_txt, re.M) is not None
          and re.search(r"^\s*plan:\s*free\s*$", render_txt, re.M) is not None
          and re.search(r"^\s*runtime:\s*python\s*$", render_txt, re.M) is not None)
    check("render.yaml: build + start commands match the Procfile",
          "buildCommand: pip install -r requirements.txt" in render_txt
          and "startCommand: gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 app:app" in render_txt)
    check("render.yaml: healthCheckPath /api/load", re.search(r"^\s*healthCheckPath:\s*/api/load\b", render_txt, re.M) is not None)
    check("render.yaml: ADMIN_PIN env var kept out of the file (sync: false)",
          re.search(r"key:\s*ADMIN_PIN\b", render_txt) is not None and re.search(r"sync:\s*false\b", render_txt) is not None)
    check("render.yaml: DATABASE_URL env var added with sync: false",
          re.search(r"key:\s*DATABASE_URL\b", render_txt) is not None
          and re.search(r"key:\s*DATABASE_URL\s*\n\s*sync:\s*false\b", render_txt) is not None,
          render_txt)
    try:
        import yaml  # noqa: F401
    except Exception:
        yaml = None
    parsed_ok = False
    if yaml is not None:
        try:
            parsed_doc = yaml.safe_load(render_txt)
            svc = (parsed_doc or {}).get("services", [{}])[0]
            env_keys = [e.get("key") for e in svc.get("envVars", []) if isinstance(e, dict)]
            db_env = next((e for e in svc.get("envVars", []) if isinstance(e, dict) and e.get("key") == "DATABASE_URL"), None)
            parsed_ok = (
                svc.get("type") == "web"
                and svc.get("name") == "toeic-rc-study"
                and svc.get("plan") == "free"
                and svc.get("runtime") == "python"
                and svc.get("healthCheckPath") == "/api/load"
                and "ADMIN_PIN" in env_keys
                and db_env is not None
                and db_env.get("sync") is False
                and "value" not in db_env
            )
        except Exception as exc:  # pragma: no cover
            print(f"  render.yaml parse error: {exc}")
            parsed_ok = False
    else:
        parsed_ok = "services:" in render_txt and "ADMIN_PIN" in render_txt
    check("render.yaml parses to one service with ADMIN_PIN and DATABASE_URL(sync:false)", parsed_ok)

    # ---- healthz ----------------------------------------------------------
    print("[11a] GET /healthz")
    r = client.get("/healthz")
    check("GET /healthz -> 200", r.status_code == 200, str(r.status_code))
    check("GET /healthz JSON is exactly {ok: true, status: ok}", r.get_json() == {"ok": True, "status": "ok"}, str(r.get_json()))
    check("HEAD /healthz -> 200", client.head("/healthz").status_code == 200)
    check("GET /healthz needs no PIN and leaks no store data",
          client.get("/healthz", headers={"X-Admin-Pin": "wrong"}).status_code == 200
          and len(client.get("/healthz").get_data()) < 120)

    # ---- admin guard: every admin endpoint, no role-header bypass ---------
    print("[11b] admin guard coverage (ADMIN_PIN) + non-ASCII PIN header safety")
    admin_app_id = ((client.get("/api/applicants").get_json() or {}).get("applicants") or [{}])[0].get("id") or "APP-0000"
    admin_inq_id = ((client.get("/api/inquiries").get_json() or {}).get("inquiries") or [{}])[0].get("id") or "INQ-0000"
    admin_endpoints = [
        ("GET", "/api/admin/days", None),
        ("GET", "/api/admin/assignments", None),
        ("GET", "/api/applicants", None),
        ("GET", "/api/inquiries", None),
        ("POST", "/api/days", {"day": 13, "title": "핀 테스트", "quiz": []}),
        ("POST", "/api/days/13/lock", {"locked": True}),
        ("DELETE", "/api/days/13", None),
        ("POST", f"/api/applicants/{admin_app_id}/status", {"status": "pending"}),
        ("POST", f"/api/inquiries/{admin_inq_id}/status", {"status": "new"}),
    ]
    os.environ["ADMIN_PIN"] = "2468"
    try:
        for method, path, payload in admin_endpoints:
            kw = {"json": payload} if payload is not None else {}
            r = client.open(path, method=method, **kw)
            check(f"PIN set: {method} {path} without PIN -> 401", r.status_code == 401 and (r.get_json() or {}).get("error") == "pin_required", str(r.status_code))
            r = client.open(path, method=method, headers={"X-User-Role": "owner"}, **kw)
            check(f"PIN set: {method} {path} with owner role but no PIN -> 401", r.status_code == 401, str(r.status_code))
            r = client.open(path, method=method, headers={"X-Admin-Pin": "0000"}, **kw)
            check(f"PIN set: {method} {path} wrong PIN -> 401", r.status_code == 401, str(r.status_code))
        r = client.get("/api/admin/days", headers={"X-Admin-Pin": "2468"})
        check("PIN set: right PIN GET /api/admin/days -> 200", r.status_code == 200 and (r.get_json() or {}).get("ok"))
        check("PIN set: header name is case-insensitive", client.get("/api/admin/days", headers={"x-admin-pin": "2468"}).status_code == 200)
        check("PIN set: surrounding whitespace in PIN header tolerated", client.get("/api/admin/days", headers={"X-Admin-Pin": " 2468 "}).status_code == 200)
        check("PIN set: non-ASCII PIN header -> 401 (no 500)", client.get("/api/admin/days", headers={"X-Admin-Pin": "\xe9"}).status_code == 401)
        r = client.get("/admin")
        check("PIN set: /admin shell still served for the client-side PIN gate", r.status_code == 200 and "pinGate" in r.get_data(as_text=True))
        check("PIN set: /healthz still 200", client.get("/healthz").status_code == 200)
    finally:
        os.environ.pop("ADMIN_PIN", None)

    # ---- fail-closed admin guard on public hosting ------------------------
    print("[11c] fail-closed admin guard on public hosting when ADMIN_PIN is missing")
    env_keys = ("ADMIN_PIN", "REQUIRE_ADMIN_PIN", "RENDER", "RENDER_SERVICE_ID", "RAILWAY_ENVIRONMENT", "DYNO", "FLY_APP_NAME", "K_SERVICE")
    saved_env = {k: os.environ.get(k) for k in env_keys}
    try:
        for k in env_keys:
            os.environ.pop(k, None)
        check("no ADMIN_PIN, local default: admin stays open (mini-app/standalone compat)", client.get("/api/admin/days").status_code == 200)
        check("no ADMIN_PIN, X-User-Role owner -> 200 (mini-app compat)", client.get("/api/applicants", headers={"X-User-Role": "owner"}).status_code == 200)
        check("no ADMIN_PIN, X-User-Role member -> 403 (mini-app compat)", client.get("/api/applicants", headers={"X-User-Role": "member"}).status_code == 403)
        os.environ["REQUIRE_ADMIN_PIN"] = "1"
        for method, path, payload in admin_endpoints:
            kw = {"json": payload} if payload is not None else {}
            r = client.open(path, method=method, **kw)
            check(f"REQUIRE_ADMIN_PIN=1: {method} {path} without PIN -> 503", r.status_code == 503 and (r.get_json() or {}).get("error") == "admin_pin_not_configured", str(r.status_code))
        check("fail-closed: public /api/load still 200", client.get("/api/load").status_code == 200)
        check("fail-closed: /healthz still 200", client.get("/healthz").status_code == 200)
        check("fail-closed: public assignment POST still 201", client.post("/api/days/1/assignment", json={"name_or_id": "잠금테스트", "text": "공개 과제는 계속 제출 가능"}).status_code == 201)
        check("fail-closed: public inquiry POST still 201", client.post("/api/inquiries", json={"category": "question", "message": "관리자 잠금 중에도 공개 문의 접수됩니다"}).status_code == 201)
        check("fail-closed: public apply POST still 201", client.post("/api/apply", json={"name": "잠금신청", "contact": "@lock_test", "target_score": "800점대", "consent": True}).status_code == 201)
        os.environ["ADMIN_PIN"] = "2468"
        check("REQUIRE_ADMIN_PIN=1 + ADMIN_PIN set: no PIN -> 401 (not 503)", client.get("/api/admin/days").status_code == 401)
        check("REQUIRE_ADMIN_PIN=1 + ADMIN_PIN set: right PIN -> 200", client.get("/api/admin/days", headers={"X-Admin-Pin": "2468"}).status_code == 200)
        os.environ.pop("ADMIN_PIN", None)
        r = client.get("/api/admin/days", environ_base={"SERVER_SOFTWARE": "gunicorn/21.2.0"})
        check("gunicorn (Procfile) without ADMIN_PIN -> 503 fail closed", r.status_code == 503 and (r.get_json() or {}).get("error") == "admin_pin_not_configured", str(r.status_code))
        os.environ.pop("REQUIRE_ADMIN_PIN", None)
        os.environ["RENDER"] = "true"
        check("Render env without ADMIN_PIN -> 503 fail closed", client.get("/api/applicants").status_code == 503)
        os.environ["REQUIRE_ADMIN_PIN"] = "0"
        check("REQUIRE_ADMIN_PIN=0 overrides platform detection (open, local dev opt-out)", client.get("/api/applicants").status_code == 200)
    finally:
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    # ---- STORE_PATH env (external disk mount / explicit store file) -------
    print("[11d] STORE_PATH env (external disk mount / explicit store file)")
    sp_root = tempfile.mkdtemp(prefix="toeic-storepath-")
    try:
        other_data = os.path.join(sp_root, "data_dir_unused")
        mount_dir = os.path.join(sp_root, "mnt", "toeic")
        explicit_file = os.path.join(sp_root, "disk", "custom", "toeic.json")
        old_env = {k: os.environ.get(k) for k in ("DATA_DIR", "STORE_PATH", "ADMIN_PIN", "REQUIRE_ADMIN_PIN", "RENDER")}
        try:
            for k in ("ADMIN_PIN", "REQUIRE_ADMIN_PIN", "RENDER"):
                os.environ.pop(k, None)
            os.environ["DATA_DIR"] = other_data
            os.environ["STORE_PATH"] = mount_dir
            spec4 = importlib.util.spec_from_file_location("app_sp_dir", os.path.join(APP_DIR, "app.py"))
            m4 = importlib.util.module_from_spec(spec4)
            spec4.loader.exec_module(m4)
            check("STORE_PATH mount dir -> <mount>/store.json", m4._store_path() == os.path.join(os.path.abspath(mount_dir), "store.json"), m4._store_path())
            check("STORE_PATH wins over DATA_DIR", m4._data_dir() == os.path.abspath(mount_dir), m4._data_dir())
            c4 = m4.app.test_client()
            r = c4.post("/api/apply", json={"name": "저장경로", "contact": "@store_path", "target_score": "800점대", "consent": True})
            check("STORE_PATH: apply POST -> 201", r.status_code == 201)
            check("STORE_PATH: store.json created under mount path", os.path.exists(os.path.join(mount_dir, "store.json")))
            check("STORE_PATH: DATA_DIR folder not used", not os.path.exists(os.path.join(other_data, "store.json")))
            with open(os.path.join(mount_dir, "store.json"), "r", encoding="utf-8") as fh:
                saved_sp = json.load(fh)
            check("STORE_PATH: applicant persisted at mount path", len(saved_sp.get("applicants", [])) == 1 and saved_sp["applicants"][0]["contact"] == "@store_path")
            r = c4.get("/api/load")
            check("STORE_PATH: GET /api/load reads the same store", r.status_code == 200 and r.get_json()["open_days"] == [1, 2, 3])
            os.environ["STORE_PATH"] = explicit_file
            spec5 = importlib.util.spec_from_file_location("app_sp_file", os.path.join(APP_DIR, "app.py"))
            m5 = importlib.util.module_from_spec(spec5)
            spec5.loader.exec_module(m5)
            check("STORE_PATH .json file path used as-is", m5._store_path() == os.path.abspath(explicit_file), m5._store_path())
            c5 = m5.app.test_client()
            r = c5.post("/api/inquiries", json={"category": "question", "message": "명시적 store.json 파일 경로 저장 테스트"})
            check("STORE_PATH file: inquiry POST -> 201", r.status_code == 201)
            check("STORE_PATH file: custom file created in a new subfolder", os.path.exists(explicit_file))
            os.environ["STORE_PATH"] = mount_dir + os.sep
            check("STORE_PATH trailing slash treated as directory", m5._store_path() == os.path.join(os.path.abspath(mount_dir), "store.json"), m5._store_path())
            os.environ.pop("STORE_PATH", None)
            os.environ["DATA_DIR"] = os.path.join(sp_root, "fallback")
            check("no STORE_PATH: DATA_DIR fallback unchanged", m5._store_path() == os.path.join(os.environ["DATA_DIR"], "store.json"), m5._store_path())
        finally:
            for k, v in old_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    finally:
        shutil.rmtree(sp_root, ignore_errors=True)

    # ---- live production smoke: PORT + STORE_PATH + ADMIN_PIN -------------- 
    print("[11e] live production smoke (PORT + STORE_PATH + ADMIN_PIN)")
    prod_root = tempfile.mkdtemp(prefix="toeic-prod-live-")
    prod_store = os.path.join(prod_root, "disk", "store.json")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port2 = s.getsockname()[1]
    env2 = dict(os.environ, PORT=str(port2), HOST="127.0.0.1", ADMIN_PIN="2468", STORE_PATH=prod_store)
    env2.pop("DATA_DIR", None)
    for _k in ("REQUIRE_ADMIN_PIN", "RENDER", "RAILWAY_ENVIRONMENT"):
        env2.pop(_k, None)
    proc2 = subprocess.Popen([sys.executable, "app.py"], cwd=APP_DIR, env=env2, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    base2 = f"http://127.0.0.1:{port2}"

    def _http2(method, path, data=None, headers=None):
        h = dict(headers or {})
        body_bytes = None
        if data is not None:
            body_bytes = json.dumps(data).encode("utf-8")
            h["Content-Type"] = "application/json"
        req = urllib.request.Request(base2 + path, data=body_bytes, headers=h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=3) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8")

    try:
        ready2 = False
        for _ in range(60):
            try:
                with urllib.request.urlopen(base2 + "/healthz", timeout=1) as resp:
                    if resp.status == 200:
                        ready2 = True
                        break
            except Exception:
                time.sleep(0.15)
        check("live prod: /healthz ready 200", ready2)
        if ready2:
            st, txt = _http2("GET", "/healthz")
            check("live prod: /healthz JSON ok", st == 200 and json.loads(txt) == {"ok": True, "status": "ok"}, txt[:100])
            st, _ = _http2("GET", "/api/admin/days")
            check("live prod: admin API without PIN -> 401", st == 401, str(st))
            st, _ = _http2("GET", "/api/admin/days", headers={"X-User-Role": "owner"})
            check("live prod: admin API with owner header only -> 401", st == 401, str(st))
            st, _ = _http2("GET", "/api/admin/days", headers={"X-Admin-Pin": "0000"})
            check("live prod: admin API wrong PIN -> 401", st == 401, str(st))
            st, txt = _http2("GET", "/api/admin/days", headers={"X-Admin-Pin": "2468"})
            check("live prod: admin API right PIN -> 200", st == 200 and json.loads(txt).get("ok"), str(st))
            st, txt = _http2("POST", "/api/apply", {"name": "프로드라이브", "contact": "@prod_live", "target_score": "800점대", "consent": True})
            check("live prod: public apply -> 201", st == 201, str(st))
            check("live prod: store.json written at STORE_PATH", os.path.exists(prod_store))
            st, txt = _http2("GET", "/api/load")
            check("live prod: public /api/load -> 200", st == 200 and json.loads(txt).get("open_days") == [1, 2, 3], str(st))
            st, txt = _http2("GET", "/api/applicants", headers={"X-Admin-Pin": "2468"})
            check("live prod: applicant persisted and visible with PIN", st == 200 and json.loads(txt)["stats"]["total"] == 1, str(st))
            st, txt = _http2("GET", "/api/applicants")
            check("live prod: applicant list hidden without PIN", st == 401 and "@prod_live" not in txt, str(st))
    finally:
        proc2.terminate()
        try:
            proc2.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc2.kill()
            proc2.wait(timeout=5)
        out2 = proc2.stdout.read() if proc2.stdout else ""
        check("live prod: server stopped cleanly (returncode %s)" % proc2.returncode, proc2.returncode in (0, -15, 143))
        if out2 and "Traceback" in out2:
            print("  server output had traceback:\n" + out2[-800:])
        shutil.rmtree(prod_root, ignore_errors=True)

    # ---- DATABASE_URL PostgreSQL KV backend ------------------------------
    print("[11f] DATABASE_URL PostgreSQL KV backend (adapter / serialization / migration / fallback)")
    db_root = tempfile.mkdtemp(prefix="toeic-db-")
    saved_db_env = {k: os.environ.get(k) for k in ("DATABASE_URL", "DATA_DIR", "STORE_PATH", "ADMIN_PIN", "REQUIRE_ADMIN_PIN", "RENDER")}
    try:
        for k in ("DATABASE_URL", "STORE_PATH", "ADMIN_PIN", "REQUIRE_ADMIN_PIN", "RENDER"):
            os.environ.pop(k, None)

        # -- static shape of the adapter SQL in app.py --
        app_src = texts.get("app.py", "")
        check("db: table toeic_study_store with id TEXT PRIMARY KEY / payload JSONB / updated_at TIMESTAMPTZ",
              "CREATE TABLE IF NOT EXISTS toeic_study_store" in app_src
              and re.search(r"id\s+TEXT\s+PRIMARY\s+KEY", app_src) is not None
              and re.search(r"payload\s+JSONB", app_src) is not None
              and re.search(r"updated_at\s+TIMESTAMPTZ", app_src) is not None)
        check("db: atomic read/write SQL uses SELECT ... FOR UPDATE + upsert ON CONFLICT",
              "FOR UPDATE" in app_src and "ON CONFLICT (id) DO UPDATE" in app_src)
        check("db: psycopg imported lazily inside _pg_connect (not at module top level)",
              "import psycopg" in app_src and re.search(r"^import psycopg", app_src, re.M) is None)

        # -- serialization helpers --
        fake = _FakePgDB()
        os.environ["DATABASE_URL"] = "postgres://u:p@db.example.test:5432/toeic"
        os.environ["DATA_DIR"] = os.path.join(db_root, "unused_data")
        spec_db = importlib.util.spec_from_file_location("app_db", os.path.join(APP_DIR, "app.py"))
        m_db = importlib.util.module_from_spec(spec_db)
        spec_db.loader.exec_module(m_db)
        check("db: DATABASE_URL enables DB backend and postgres:// alias normalizes to postgresql://",
              m_db._db_enabled() and m_db._database_url() == "postgresql://u:p@db.example.test:5432/toeic", m_db._database_url())
        check("db: module import does not open a DB connection (lazy)", len(fake.connects) == 0)
        m_db._pg_connect = fake.connect
        sample = {"version": 2, "days": {"1": {"title": "한 끗 철자 짝꿍", "quiz": [{"id": "d1q1"}]}}, "applicants": [], "note": "한글 JSON"}
        encoded = m_db._encode_store_payload(sample)
        check("db serialize: JSON text keeps Korean unescaped", isinstance(encoded, str) and "한글 JSON" in encoded and "\\u" not in encoded, encoded[:80])
        check("db serialize: str round-trip", m_db._decode_store_payload(encoded) == sample)
        check("db serialize: UTF-8 bytes round-trip", m_db._decode_store_payload(encoded.encode("utf-8")) == sample)
        check("db serialize: psycopg-decoded JSONB dict passed through", m_db._decode_store_payload(dict(sample)) == sample)

        # -- full API flow through the fake KV table --
        cdb = m_db.app.test_client()
        r = cdb.get("/api/load")
        check("db: first GET /api/load seeds the row -> 200 open days [1,2,3]",
              r.status_code == 200 and r.get_json()["open_days"] == [1, 2, 3], str(r.status_code))
        check("db: seed row inserted under id 'store' with full v2 curriculum",
              "store" in fake.rows and fake.payload()["version"] == 2 and len(fake.payload()["days"]["4"]["quiz"]) == 10)
        check("db: CREATE TABLE IF NOT EXISTS ran and SELECT ... FOR UPDATE used",
              fake.schema_created and any("FOR UPDATE" in st for st in fake.statements))
        check("db: local store.json not written when DATABASE_URL is set",
              not os.path.exists(os.path.join(os.environ["DATA_DIR"], "store.json")))
        check("db: guard commits and closes the connection (no rollback)",
              fake.commits >= 1 and fake.rollbacks == 0 and fake.closes == len(fake.connects) and len(fake.connects) >= 1)
        check("db: schema DDL cached per process (runs once)",
              sum(1 for st in fake.statements if st.startswith("CREATE TABLE")) == 1)

        r = cdb.post("/api/apply", json={"name": "디비신청", "contact": "@db_applicant", "target_score": "850점대", "source_channel": "toeic_voca_pick", "consent": True})
        check("db: POST /api/apply -> 201", r.status_code == 201, str(r.status_code))
        r = cdb.post("/api/days/1/assignment", json={"name_or_id": "디비학생", "text": "DB에 저장되는 한 줄 과제"})
        check("db: POST /api/days/1/assignment -> 201", r.status_code == 201, str(r.status_code))
        r = cdb.post("/api/inquiries", json={"category": "question", "author": "디비학생", "message": "DB에 저장되는 1대1 문의입니다"})
        check("db: POST /api/inquiries -> 201", r.status_code == 201, str(r.status_code))
        stored = fake.payload()
        check("db: applicant persisted in JSONB payload",
              len(stored["applicants"]) == 1 and stored["applicants"][0]["contact"] == "@db_applicant" and stored["applicants"][0]["source_channel"] == "toeic_voca_pick")
        check("db: assignment persisted in JSONB payload",
              stored["assignments"]["1"][0]["text"] == "DB에 저장되는 한 줄 과제")
        check("db: inquiry persisted in JSONB payload",
              len(stored["inquiries"]) == 1 and stored["inquiries"][0]["message"] == "DB에 저장되는 1대1 문의입니다")
        check("db: writes use upsert (ON CONFLICT (id) DO UPDATE) with updated_at = now()",
              any("ON CONFLICT (id) DO UPDATE" in st and "updated_at = now()" in st for st in fake.statements))

        # -- restart simulation: a fresh module instance reads the committed row --
        spec_db2 = importlib.util.spec_from_file_location("app_db2", os.path.join(APP_DIR, "app.py"))
        m_db2 = importlib.util.module_from_spec(spec_db2)
        spec_db2.loader.exec_module(m_db2)
        m_db2._pg_connect = fake.connect
        cdb2 = m_db2.app.test_client()
        r = cdb2.get("/api/applicants")
        check("db restart: applicant survives in DB (new module instance)",
              r.status_code == 200 and r.get_json()["stats"]["total"] == 1 and r.get_json()["applicants"][0]["contact"] == "@db_applicant", str(r.status_code))
        r = cdb2.get("/api/inquiries")
        check("db restart: inquiry survives in DB", r.status_code == 200 and r.get_json()["stats"]["total"] == 1)
        r = cdb2.get("/api/admin/assignments")
        check("db restart: assignment survives in DB", r.status_code == 200 and r.get_json()["stats"]["total"] == 1)
        r = cdb2.get("/api/load")
        check("db restart: public /api/load hides applicant and inquiry data",
              r.status_code == 200 and "@db_applicant" not in r.get_data(as_text=True) and "DB에 저장되는 1대1 문의" not in r.get_data(as_text=True))
        check("db restart: fresh module runs CREATE TABLE IF NOT EXISTS again (idempotent)",
              sum(1 for st in fake.statements if st.startswith("CREATE TABLE")) == 2)

        # -- transaction rollback: exception inside guard discards writes --
        rollback_raised = False
        try:
            with m_db2._store_guard():
                st = m_db2._read_store_unlocked()
                st["applicants"].append({"id": "APP-ROLL", "name": "롤백", "contact": "@rollback_probe", "status": "pending"})
                m_db2._write_store_unlocked(st)
                check("db tx: uncommitted upsert invisible to committed snapshot before commit",
                      all(a.get("contact") != "@rollback_probe" for a in fake.payload()["applicants"]))
                raise _RollbackProbe()
        except _RollbackProbe:
            rollback_raised = True
        check("db tx: exception rolls the transaction back (data discarded)",
              rollback_raised and fake.rollbacks >= 1 and all(a.get("contact") != "@rollback_probe" for a in fake.payload()["applicants"]))

        # -- v1 -> v2 migration on a DB row --
        v1_db = {
            "version": 1,
            "updated_at": "2026-12-20T06:30:00+09:00",
            "program": {"title": "old", "handles": []},
            "days": {
                "1": {"day": 1, "week": 1, "topic": "헷갈리는 짝 단어", "title": "한 끗 철자 짝꿍 3종", "summary": "old", "locked": False, "upcoming": False,
                      "quiz": [{"id": "d1q1"}, {"id": "d1q2"}, {"id": "d1q3"}], "attachment": {"type": "note", "content": "old note"}},
                "2": {"day": 2, "week": 1, "topic": "", "title": "Admin edited day 2", "summary": "", "locked": False, "upcoming": False,
                      "quiz": [{"id": "d2q1", "stem": "x", "options": ["a", "b", "c", "d"], "answer": 0, "explain": "y"}], "attachment": None},
                "4": {"day": 4, "week": 1, "topic": "", "title": "", "summary": "", "locked": True, "upcoming": True, "quiz": [], "attachment": None},
                "7": {"day": 7, "week": 1, "topic": "주간 복습", "title": "Week 1 함정 총정리 3문항", "summary": "old", "locked": True, "upcoming": True, "quiz": [], "attachment": None},
                "14": {"day": 14, "week": 2, "topic": "최종 점검", "title": "2주 완주 최종 점검 3문항", "summary": "old", "locked": True, "upcoming": True, "quiz": [], "attachment": None},
            },
            "applicants": [{"id": "APP-TEST", "name": "김신청", "contact": "@keep_me", "status": "pending"}],
            "assignments": {"1": [{"id": "ASG-AAAA", "day": 1, "name_or_id": "홍길동", "text": "keep me"}]},
        }
        mig_db = _FakePgDB()
        mig_db.rows["store"] = (json.dumps(v1_db, ensure_ascii=False), 1)
        spec_mig_db = importlib.util.spec_from_file_location("app_db_mig", os.path.join(APP_DIR, "app.py"))
        m_dbm = importlib.util.module_from_spec(spec_mig_db)
        spec_mig_db.loader.exec_module(m_dbm)
        m_dbm._pg_connect = mig_db.connect
        cm = m_dbm.app.test_client()
        r = cm.get("/api/load")
        check("db migration: v1 DB row upgraded to v2 on first read",
              r.status_code == 200 and len(r.get_json()["days"][0]["quiz"]) == 10 and r.get_json()["days"][0]["title"] == "한 끗 철자 짝꿍 5쌍", str(r.status_code))
        saved_mig = mig_db.payload()
        check("db migration: migrated store written back to DB (version 2, applicant preserved)",
              saved_mig.get("version") == 2 and saved_mig["applicants"][0]["contact"] == "@keep_me" and len(saved_mig["days"]["1"]["quiz"]) == 10)
        check("db migration: admin-edited Day 2 kept, mock titles refreshed, inquiries default added",
              saved_mig["days"]["2"]["title"] == "Admin edited day 2" and saved_mig["days"]["7"]["title"] == "1주차 누적 모의고사 (20문항)"
              and saved_mig["days"]["14"]["title"] == "파이널 누적 모의고사 (20문항)" and saved_mig.get("inquiries") == [])
        r = cm.get("/api/applicants")
        check("db migration: applicant readable via admin API after DB migration",
              r.status_code == 200 and r.get_json()["stats"]["total"] == 1 and r.get_json()["applicants"][0]["contact"] == "@keep_me")
        r = cm.get("/api/load")
        check("db migration: inquiries stay hidden from public load", "inquiries" not in r.get_data(as_text=True))

        # -- v2 store Day 4-14 auto-merge on a DB row --
        old_v2 = json.loads(json.dumps(shipped, ensure_ascii=False))
        old_v2.pop("inquiries", None)
        old_v2["program"]["total_questions"] = 180
        for d in range(4, 15):
            old_v2["days"][str(d)] = {
                "day": d, "week": 1 if d <= 7 else 2,
                "topic": "예전 주제", "title": "예전 예고 제목", "summary": "예전 요약",
                "locked": True, "upcoming": True, "assignment_prompt": "", "note_md": "",
                "quiz": [], "attachment": None, "updated_at": "2026-12-20T07:10:00+09:00",
            }
        old_v2["days"]["6"]["cleared"] = True
        old_v2["days"]["5"] = {
            "day": 5, "week": 1, "topic": "관리자 주제", "title": "관리자가 수정한 Day 5", "summary": "관리자 요약",
            "locked": False, "upcoming": False, "assignment_prompt": "관리자 과제", "note_md": "",
            "quiz": [{"id": "d5q1", "section": "warmup", "trap": "관리자 문항", "stem": "The staff were _______ to hear the news.",
                      "options": ["please", "pleased", "pleasing", "pleasure"], "answer": 1,
                      "cut": "be pleased to = 기뻐하다", "explain": "be pleased to는 '~하게 되어 기쁘다'라는 표현입니다. 따라서 pleased(B)가 정답입니다."}],
            "attachment": None, "updated_at": "2026-12-20T07:30:00+09:00",
        }
        old_v2["applicants"] = [{"id": "APP-OLD", "name": "기존신청", "contact": "@old_keep", "target_score": "850점대", "source_channel": "toeic_voca_pick", "status": "paid", "created_at": "2026-12-19T10:00:00+09:00", "updated_at": "2026-12-19T10:00:00+09:00"}]
        merge_db = _FakePgDB()
        merge_db.rows["store"] = (json.dumps(old_v2, ensure_ascii=False), 1)
        spec_merge_db = importlib.util.spec_from_file_location("app_db_merge", os.path.join(APP_DIR, "app.py"))
        m_dbm2 = importlib.util.module_from_spec(spec_merge_db)
        spec_merge_db.loader.exec_module(m_dbm2)
        m_dbm2._pg_connect = merge_db.connect
        cm2 = m_dbm2.app.test_client()
        r = cm2.get("/api/load")
        check("db merge: GET /api/load -> 200, open days [1,2,3,5]",
              r.status_code == 200 and r.get_json()["open_days"] == [1, 2, 3, 5], str(r.get_json().get("open_days")))
        adm_db = {d["day"]: d for d in cm2.get("/api/admin/days").get_json()["days"]}
        check("db merge: Day 4-14 stubs backfilled (10 weekday / 20 mock) and stay locked",
              all(adm_db[d]["question_count"] == (20 if d in (7, 14) else 10) and adm_db[d]["locked"] for d in (4, 7, 8, 13, 14)))
        check("db merge: admin-customised Day 5 kept, admin-cleared Day 6 stays empty",
              adm_db[5]["title"] == "관리자가 수정한 Day 5" and adm_db[5]["question_count"] == 1
              and adm_db[6]["question_count"] == 0 and not adm_db[6]["has_content"])
        saved_merge = merge_db.payload()
        check("db merge: merged content persisted in DB payload; version stays 2; applicant kept",
              saved_merge.get("version") == 2 and len(saved_merge["days"]["4"]["quiz"]) == 10 and len(saved_merge["days"]["8"]["quiz"]) == 10
              and saved_merge["days"]["6"]["quiz"] == [] and saved_merge["program"].get("total_questions") == 160
              and saved_merge["applicants"][0]["id"] == "APP-OLD" and saved_merge.get("inquiries") == [])
        upserts_after_first = sum(1 for st in merge_db.statements if "DO UPDATE" in st)
        cm2.get("/api/load")
        upserts_after_second = sum(1 for st in merge_db.statements if "DO UPDATE" in st)
        check("db merge: second read is a no-op (no extra upsert)", upserts_after_first == 1 and upserts_after_second == 1,
              f"{upserts_after_first} -> {upserts_after_second}")

        # -- invalid payload root recovers with seed --
        bad_db = _FakePgDB()
        bad_db.rows["store"] = (json.dumps(["not", "an", "object"]), 1)
        spec_bad = importlib.util.spec_from_file_location("app_db_bad", os.path.join(APP_DIR, "app.py"))
        m_badb = importlib.util.module_from_spec(spec_bad)
        spec_bad.loader.exec_module(m_badb)
        m_badb._pg_connect = bad_db.connect
        cbad = m_badb.app.test_client()
        r = cbad.get("/api/load")
        check("db corrupt root: falls back to seed and overwrites row",
              r.status_code == 200 and isinstance(bad_db.payload(), dict) and bad_db.payload().get("version") == 2, str(r.status_code))

        # -- fallback: DATABASE_URL unset (or blank) keeps local store.json --
        os.environ.pop("DATABASE_URL", None)
        os.environ["DATA_DIR"] = os.path.join(db_root, "fallback_data")
        spec_fb = importlib.util.spec_from_file_location("app_db_fallback", os.path.join(APP_DIR, "app.py"))
        m_fb = importlib.util.module_from_spec(spec_fb)
        spec_fb.loader.exec_module(m_fb)

        def _must_not_connect(dsn):
            raise AssertionError("DATABASE_URL unset but _pg_connect was called")

        m_fb._pg_connect = _must_not_connect
        cfb = m_fb.app.test_client()
        check("fallback: DATABASE_URL unset -> file backend selected", not m_fb._db_enabled())
        r = cfb.post("/api/apply", json={"name": "폴백신청", "contact": "@fallback_user", "target_score": "800점대", "consent": True})
        check("fallback: POST /api/apply -> 201 via local store.json (no DB connect)", r.status_code == 201, str(r.status_code))
        fb_path = os.path.join(os.environ["DATA_DIR"], "store.json")
        check("fallback: store.json written under DATA_DIR", os.path.exists(fb_path) and m_fb._store_path() == fb_path)
        with open(fb_path, "r", encoding="utf-8") as fh:
            fb_saved = json.load(fh)
        check("fallback: local store.json contains the new applicant",
              len(fb_saved["applicants"]) == 1 and fb_saved["applicants"][0]["contact"] == "@fallback_user")
        os.environ["DATABASE_URL"] = "   "
        check("fallback: whitespace-only DATABASE_URL treated as unset", not m_fb._db_enabled() and not m_fb._store_path().startswith("postgres"))
    finally:
        for k, v in saved_db_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(db_root, ignore_errors=True)

    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(live_dir, ignore_errors=True)

    print(f"\nRESULT: {PASS} passed, {FAIL} failed")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
