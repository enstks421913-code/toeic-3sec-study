"""2주 토익 RC 3초컷 함정 챌린지 · 1기 — Flask backend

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
TOTAL_DAYS = 14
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
MAX_QUESTIONS = 30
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

SEED_UPDATED_AT = "2026-12-20T10:45:00+09:00"


def _day1_note() -> str:
    return """# Day 1 · 한 끗 철자 짝꿍 5쌍 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. complimentary (무료의) vs complementary (상호 보완적인)
   - 호텔·식사·서비스가 '무료' -> i가 들어간 complimentary
   - "A is complementary to B" (A는 B를 보완한다) -> e
   - 동사 complement(보완하다) vs compliment(칭찬하다): 보완은 e, 칭찬은 i
   - 3초컷: 공짜는 complimentary(i), 짝꿍은 complementary(e)

2. adopt (채택하다) vs adapt (적응하다) vs adept (능숙한)
   - adopt + 목적어(제안·예산·정책) -> ~을 채택하다
   - adapt to + 환경/변화 -> ~에 적응하다
   - be adept at ~ -> ~에 능숙한 (형용사) / aptitude -> 적성 (명사)
   - 3초컷: 예산·정책을 통과시키는 건 a-d-o-p-t, 새 환경에 적응하는 건 adapt to

3. personnel (직원들·인사과) vs personal (개인의)
   - personnel department = 인사과 / personnel files = 인사 기록
   - personal belongings = 개인 소지품 / personal online shopping = 개인 용무
   - personnel은 '직원들' 뜻일 때 복수 취급 (personnel are ...)
   - 3초컷: 회사 '인사과'는 personnel, '개인의'는 personal

4. quite (꽤) vs quiet (조용한) vs quit (그만두다)
   - quite + 형용사/부사 -> '꽤, 상당히' (quite unusual)
   - quiet = 조용한 (발음 [콰이엇]) / quit = 그만두다, 중단하다 (quit production)
   - 3초컷: 형용사 앞 '꽤'는 quite, '중단하다'는 동사 quit

5. principal (주된·교장·원금) vs principle (원칙)
   - principal = 주된 (the principal reason), 교장, 원금
   - principle = 원칙, 원리 (a matter of principle, in principle)
   - 3초컷: '주된'은 principal(a), '원칙'은 principle(e)

## 셀프 체크
- "무료 조식" -> ( i / e )가 들어간 complimentary
- "예산안을 채택하다" -> adopt
- "인사과" -> personnel department
- "주된 이유" -> principal / "원칙" -> principle
"""


def _day2_note() -> str:
    return """# Day 2 · 품사·자리 함정 5쌍 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. economic (경제의) vs economical (비용이 절약되는)
   - economic growth / economic downturn = 경제의
   - an economical car / more economical than = 절약되는, 경제적인
   - economy = 경제 (명사) / economically = 경제적으로 (부사)
   - 3초컷: 'more + ___ + than' 자리 + 비용 절약 -> economical

2. comply (동사) / compliant (형용사) / compliance (명사)
   - comply with + 목적어 -> 준수하다 (must comply with)
   - be compliant with -> 준수하는 (형용사)
   - in full compliance with -> ~에 따라 (전치사 in 뒤 명사 compliance)
   - 3초컷: 조동사 뒤는 동사 원형 comply, in 뒤는 명사 compliance

3. considerate (사려 깊은) vs considerable (상당한)
   - considerate = 사람·태도의 배려 (be considerate toward/of)
   - considerable = 양·정도가 상당한 (a considerable amount of)
   - consideration = 고려, 배려 (명사) / considering = ~을 고려하면 (전치사)
   - 3초컷: 사람 + toward -> considerate, 양 + amount -> considerable

4. efficient (효율적인) vs effective (효과적인)
   - efficient = 적은 노력·낭비 없이 일을 해내는 (more efficient workflow)
   - effective = 원하는 결과·성과를 내는 (highly effective in boosting sales)
   - efficiency = 효율 (명사) / effectively = 효과적으로 (부사)
   - 3초컷: 결과가 나오면 effective, 낭비를 줄이면 efficient

5. historic (역사적으로 중요한) vs historical (역사와 관련된)
   - historic building / historic decision = 역사적으로 의미 있는
   - historical documents / historical research = 역사 기록·연구와 관련된
   - historian = 역사학자 / historically = 역사적으로
   - 3초컷: '기념비적·역사적 사건'은 historic, '역사 자료·연구'는 historical

## 자리별 품사 공식
- 관사(a/the) + ___ + 명사 -> 형용사 자리
- be + more ___ + than -> 형용사 자리
- 전치사(in/with/by) + ___ -> 명사 자리
- 조동사(must/will) + ___ -> 동사 원형 자리

## 셀프 체크
- "비용이 절약되는 프린터" -> economical
- "in full compliance with" -> 명사 compliance
- "환자 가족에게 사려 깊은" -> considerate
- "역사적으로 중요한 건물" -> historic
"""


def _day3_note() -> str:
    return """# Day 3 · 닮은꼴 어휘 구별 5쌍 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. respectful / respective / respectable
   - respectful = 존경·예의를 갖춘 (be respectful to/toward)
   - respective = 각자의, 각각의 (+ 복수명사: their respective departments)
   - respectable = 존경할 만한, 괜찮은 (a respectable reputation)
   - 3초컷: '각자의' -> respective, 뒤에 복수명사가 온다

2. sensible vs sensitive
   - sensible = 현명한, 분별 있는 (a sensible decision)
   - sensitive = 민감한 (sensitive to / sensitive topics)
   - senseless = 무의미한, 어리석은 / sensory = 감각의
   - 3초컷: '현명한 판단' -> sensible, '민감한 정보·주제' -> sensitive

3. affect vs effect
   - affect = ~에 영향을 주다 (동사: will affect costs)
   - effect = 결과, 영향 (명사: have a direct effect on)
   - effective = 효과적인 / effectively = 효과적으로
   - 3초컷: 조동사 뒤 동사는 affect, a/the + ___ + on은 명사 effect

4. expand vs expend vs expense
   - expand = 확장하다 (expand its operations)
   - expend = 돈·시간·노력을 쓰다, 소비하다 (expend additional funds)
   - expense = 비용 (명사) / expensive = 값비싼 (형용사)
   - 3초컷: 규모를 키우면 expand, 돈을 쓰면 expend

5. employ / employee / employer / employment
   - employ = 고용하다 (동사)
   - employee = 직원 (-ee: 고용되는 사람)
   - employer = 고용주 (-er: 고용하는 사람)
   - employment = 고용, 일자리 (명사)
   - 3초컷: '-ee는 직원, -er은 사장'

## 셀프 체크
- "각 부서장이 각자의 매출 수치를" -> respective
- "현명한 결정" -> sensible
- "생산성에 직접적인 영향" -> (a) effect on
- "사업을 확장하다" -> expand / "자금을 쓰다" -> expend
"""


def _quiz_item(qid, section, trap, stem, options, answer, cut, explain):
    return {
        "id": qid,
        "section": section,
        "trap": trap,
        "stem": stem,
        "options": options,
        "answer": answer,
        "cut": cut,
        "explain": explain,
    }


SEED = {
    "version": 2,
    "updated_at": SEED_UPDATED_AT,
    "program": {
        "title": "2주 토익 RC 3초컷 함정 챌린지",
        "cohort": "1기",
        "tagline": "매일 오전 8시, 3초컷 워밍업 3문항 + 실전 드릴 7문항 + 빨간펜 해설지",
        "duration_days": TOTAL_DAYS,
        "daily_questions": 10,
        "warmup_questions": 3,
        "drill_questions": 7,
        "total_questions": 160,
        "open_days_label": "Day 1–3 무료 맛보기 공개 중",
        "enrollment_label": "1기 얼리버드 모집 중 · 스터디 단독 19,900원 / 69쪽 함정 노트 포함 24,900원 · 입금 안내는 카카오톡 채널 1:1 채팅으로",
        "open_chat_url": OPEN_CHAT_URL,
        "open_chat_label": OPEN_CHAT_LABEL,
        "handles": ["@voca.moigosa", "@toeic.voca.pick"],
    },
    "days": {
        "1": {
            "day": 1,
            "week": 1,
            "topic": "철자 짝 단어",
            "title": "한 끗 철자 짝꿍 5쌍",
            "summary": "철자 e/i, a/o 한 끗으로 뜻이 갈리는 빈출 짝 5쌍을 오전 8시 워밍업 3문항과 실전 드릴 7문항으로 완전히 손에 익히는 날입니다.",
            "locked": False,
            "upcoming": False,
            "assignment_prompt": "오늘 가장 헷갈렸던 어휘 쌍 1개를 골라 3초컷 구분 기준을 한 줄로 적어 보세요.",
            "note_md": _day1_note(),
            "quiz": [
                _quiz_item(
                    "d1q1",
                    "warmup",
                    "철자 한 끗 · 오답률 72%",
                    "The hotel offers _______ breakfast to all guests staying more than two nights.",
                    ["complementary", "complimentary", "compliant", "complicated"],
                    1,
                    "호텔 무료 조식 = 공짜(i) complimentary. '보완하는'은 complementary(e).",
                    "complimentary는 '무료의·칭찬하는', complementary는 '상호 보완적인'입니다. 철자 e와 i 한 끗 차이라 시험장에서 매번 낚이는 대표 함정이죠. '호텔이 제공하는 공짜 조식'이므로 i가 들어간 complimentary(B)가 정답입니다.",
                ),
                _quiz_item(
                    "d1q2",
                    "warmup",
                    "a/o 한 끗 · 오답률 64%",
                    "The committee voted to _______ the proposed budget without any revisions.",
                    ["adopt", "adapt", "adept", "aptitude"],
                    0,
                    "예산·정책을 '채택' → adopt. '적응'은 adapt to.",
                    "adopt는 뒤에 목적어를 바로 받아 '~을 채택하다'. adapt는 'adapt to(~에 적응하다)'로 전치사 to가 함께 오고, adept는 '~에 능숙한(be adept at)' 형용사, aptitude는 '적성·소질' 명사입니다. '예산안을 수정 없이 채택하다'이므로 adopt(A)가 정답입니다.",
                ),
                _quiz_item(
                    "d1q3",
                    "warmup",
                    "인사 vs 개인 · 오답률 58%",
                    "Please contact the _______ department if you need to update your direct deposit information.",
                    ["person", "personal", "personnel", "personally"],
                    2,
                    "회사 '인사과'는 personnel department.",
                    "personnel은 '직원들·인사과', personal은 '개인의'입니다. personnel department는 '인사과'라는 굳어진 표현으로, 직원 급여 계좌 정보를 바꾸려면 인사과에 연락해야 하죠. personal이 들어가면 '개인 부서'라는 말이 되어 어색합니다. 따라서 personnel(C)가 정답입니다.",
                ),
                _quiz_item(
                    "d1q4",
                    "drill",
                    "꽤 vs 조용한 · 오답률 63%",
                    "The client's request was _______ unusual, so the manager asked for more details before approving it.",
                    ["quiet", "quite", "quit", "quietly"],
                    1,
                    "형용사 unusual 앞을 꾸미는 '꽤' → quite. quiet는 '조용한', quit은 '그만두다'.",
                    "unusual는 형용사이므로 이를 꾸미는 부사 quite('꽤, 상당히')가 와야 합니다. quiet는 '조용한'이라는 형용사라서 형용사 unusual를 꾸밀 수 없고, quietly('조용히')도 문맥에 맞지 않습니다. quit은 동사 원형 '그만두다'입니다. 따라서 quite(B)가 정답입니다.",
                ),
                _quiz_item(
                    "d1q5",
                    "drill",
                    "원칙 vs 주된 · 오답률 68%",
                    "Before approving the loan, the bank will review the borrower's credit history as a matter of _______.",
                    ["principal", "principle", "principled", "principally"],
                    1,
                    "'원칙·원리'는 principle(e). '주된·교장·원금'은 principal(a).",
                    "as a matter of principle은 '원칙상, 원칙 문제로'라는 굳어진 표현입니다. principal은 '주된·교장·원금'이라는 뜻의 형용사·명사이고, principled는 '원칙을 지키는' 형용사, principally는 '주로'라는 부사입니다. 전치사 of 뒤에는 명사 principle(B)이 와야 합니다.",
                ),
                _quiz_item(
                    "d1q6",
                    "drill",
                    "주된 vs 원칙 · 오답률 61%",
                    "The _______ reason for relocating the warehouse was its close proximity to the port.",
                    ["principal", "principle", "principally", "principled"],
                    0,
                    "명사 reason을 꾸미는 '주된' → principal. '원칙'은 principle(e).",
                    "명사 reason 앞에서 '주된, 주요한'이라는 뜻을 전하는 형용사 자리이므로 principal(A)이 정답입니다. principle은 '원칙'이라는 명사여서 명사를 꾸밀 수 없고, principally는 부사, principled는 '원칙을 지키는'이라는 뜻이라 문맥과 맞지 않습니다.",
                ),
                _quiz_item(
                    "d1q7",
                    "drill",
                    "보완 vs 칭찬 · 오답률 66%",
                    "The new lighting system was designed to _______ the historic architecture of the lobby.",
                    ["complement", "compliment", "compliant", "compete"],
                    0,
                    "서로 '보완하다'는 complement(e), '칭찬하다'는 compliment(i).",
                    "to 뒤에 동사 원형이 오는 자리입니다. complement는 '~을 보완하다, 어울리다'라는 뜻으로 조명이 역사적인 건축 양식을 보완하도록 설계됐다는 문맥에 맞습니다. compliment는 '칭찬하다', compete는 '경쟁하다'라서 어색하고, compliant는 '준수하는'이라는 형용사라 동사 자리에 올 수 없습니다. e는 보완, i는 칭찬으로 기억하세요. 따라서 complement(A)가 정답입니다.",
                ),
                _quiz_item(
                    "d1q8",
                    "drill",
                    "a/o 한 끗 · 적응 · 오답률 64%",
                    "All new hires are expected to _______ quickly to the company's project-based workflow.",
                    ["adopt", "adapt", "adept", "aptitude"],
                    1,
                    "to 앞에서 '~에 적응하다' → adapt. 채택은 adopt.",
                    "뒤에 오는 to와 함께 'adapt to(~에 적응하다)' 패턴을 이루는 동사가 필요합니다. adopt는 '채택하다'라서 to와 자연스럽게 연결되지 않고, adept는 '능숙한' 형용사, aptitude는 '적성' 명사입니다. 신입 사원이 업무 방식에 적응해야 한다는 문맥이므로 adapt(B)가 정답입니다.",
                ),
                _quiz_item(
                    "d1q9",
                    "drill",
                    "개인 vs 인사 · 오답률 59%",
                    "Employees are reminded not to use company computers for _______ online shopping during work hours.",
                    ["personnel", "personal", "person", "personally"],
                    1,
                    "'개인의·개인 용무의' → personal. 직원·인사과는 personnel.",
                    "명사 online shopping을 꾸미는 '개인의, 개인적인'이라는 형용사 자리이므로 personal(B)이 정답입니다. personnel은 '직원들·인사과'라는 명사, person은 '사람', personally는 '개인적으로'라는 부사입니다. '개인 용무'는 personal use/shopping으로 기억해 두세요.",
                ),
                _quiz_item(
                    "d1q10",
                    "drill",
                    "중단 vs 꽤 vs 조용한 · 오답률 62%",
                    "The factory will _______ production of the older model once the new line is fully operational.",
                    ["quiet", "quite", "quit", "quietly"],
                    2,
                    "조동사 will 뒤 '중단하다' → 동사 원형 quit. quite는 '꽤', quiet는 '조용한'.",
                    "조동사 will 뒤에는 동사 원형이 와야 합니다. quit은 '그만두다, 중단하다'라는 뜻으로 생산을 중단한다는 문맥에 맞습니다. quite는 '꽤'라는 부사, quiet는 '조용한' 형용사, quietly는 '조용히' 부사라 모두 동사 자리에 올 수 없습니다. 따라서 quit(C)이 정답입니다.",
                ),
            ],
            "attachment": {
                "type": "note",
                "title": "Day 1 짝꿍 노트 · 한 끗 철자 짝꿍 5쌍",
                "filename": "Day1_짝꿍노트.md",
                "content": _day1_note(),
                "size": len(_day1_note().encode("utf-8")),
            },
            "updated_at": SEED_UPDATED_AT,
        },
        "2": {
            "day": 2,
            "week": 1,
            "topic": "품사 함정",
            "title": "품사·자리 함정 5쌍",
            "summary": "빈칸의 자리만 보면 형용사·명사·부사가 갈립니다. economic/economical, comply·compliance, considerate/considerable, efficient/effective, historic/historical 5쌍을 자리 공식으로 정리합니다.",
            "locked": False,
            "upcoming": False,
            "assignment_prompt": "오늘 배운 품사 자리 공식 중 하나를 골라, 헷갈렸던 문장과 함께 한 줄로 정리해 보세요.",
            "note_md": _day2_note(),
            "quiz": [
                _quiz_item(
                    "d2q1",
                    "warmup",
                    "품사 자리 · 오답률 69%",
                    "The new printing system is far more _______ than the previous one, cutting paper costs in half.",
                    ["economy", "economic", "economical", "economically"],
                    2,
                    "more + ___ + than 자리 + '비용 절약' → economical.",
                    "more ___ than은 형용사 자리입니다. economy는 '경제(명사)', economically는 '경제적으로(부사)'라 탈락. economic은 '경제의(경제와 관련된)', economical은 '비용이 절약되는, 경제적인'이라는 뜻으로, 종이값을 절반으로 줄였다는 문맥에는 economical(C)이 정답입니다.",
                ),
                _quiz_item(
                    "d2q2",
                    "warmup",
                    "전치사+명사 · 오답률 71%",
                    "The audit revealed that the branch had been operating in full _______ with local regulations.",
                    ["compliant", "compliance", "comply", "compliantly"],
                    1,
                    "in full compliance with = 통째로 외우는 명사 compliance.",
                    "in이 전치사이므로 뒤에는 명사가 와야 합니다. comply는 동사(comply with), compliant는 형용사(be compliant with), compliantly는 부사. 'in compliance with(~에 따라, ~을 준수하여)'는 통째로 외워두면 1초 만에 풀리는 표현입니다. 따라서 compliance(B)가 정답입니다.",
                ),
                _quiz_item(
                    "d2q3",
                    "warmup",
                    "형용사 혼동 · 오답률 66%",
                    "The nursing team was very _______ toward patients' families during visiting hours.",
                    ["considerate", "considerable", "considering", "considered"],
                    0,
                    "사람 성향 + toward → considerate. considerable은 '상당한'.",
                    "considerable은 '상당한(양·정도)'으로 사물·수량을 꾸미고, considerate는 사람의 성향이나 태도가 '사려 깊은'이라는 뜻입니다. toward 뒤에 사람이 있고 주어가 nursing team(사람들)이므로 considerate(A)가 자연스럽습니다.",
                ),
                _quiz_item(
                    "d2q4",
                    "drill",
                    "효과 vs 효율 · 오답률 67%",
                    "The sales team's new strategy proved highly _______ in boosting customer retention, raising renewal rates by 15 percent.",
                    ["efficient", "effective", "efficiency", "effectively"],
                    1,
                    "원하는 '결과·성과'를 냄 → effective. 적은 낭비로 일을 해내면 efficient.",
                    "be highly effective in ~ing는 '~하는 데 매우 효과적이다'라는 굳어진 표현입니다. 재방문율이 15% 올랐다는 결과에 초점이 있으므로 effective(B)가 정답입니다. efficient는 '효율적인(적은 노력·낭비로 일을 해냄)', efficiency는 명사, effectively는 부사입니다.",
                ),
                _quiz_item(
                    "d2q5",
                    "drill",
                    "historic vs historical · 오답률 62%",
                    "The city council voted to preserve the _______ building, which has stood in the town square for more than two centuries.",
                    ["historic", "historical", "historian", "historically"],
                    0,
                    "역사적으로 '중요한' 건물·사건 → historic. 역사 기록·연구와 관련되면 historical.",
                    "2백 년 넘게 광장을 지켜온 보존 가치가 있는 건물이므로 '역사적으로 중요한'이라는 뜻의 historic(A)이 알맞습니다. historical은 '역사와 관련된, 역사 연구의(historical documents)'라는 뜻이고, historian은 '역사학자', historically는 '역사적으로'라는 부사입니다.",
                ),
                _quiz_item(
                    "d2q6",
                    "drill",
                    "economic vs economical · 오답률 65%",
                    "The central bank lowered interest rates in an effort to stimulate _______ growth.",
                    ["economy", "economic", "economical", "economically"],
                    1,
                    "'경제의 성장' → economic growth. '절약되는'은 economical.",
                    "명사 growth 앞에서 '경제의'라는 뜻을 전하는 형용사 자리이므로 economic(B)이 정답입니다. economy는 '경제' 명사, economically는 '경제적으로' 부사, economical은 '비용이 절약되는'이라는 뜻이라 '경제 성장'을 뜻할 수 없습니다. economic growth(경제 성장)는 통째로 외워 두세요.",
                ),
                _quiz_item(
                    "d2q7",
                    "drill",
                    "동사 vs 명사 · 오답률 63%",
                    "All contractors must _______ with the company's new safety guidelines before entering the construction site.",
                    ["comply", "compliant", "compliance", "complying"],
                    0,
                    "조동사 must 뒤 동사 원형 comply with = ~을 준수하다.",
                    "조동사 must 뒤에는 동사 원형이 와야 합니다. comply with는 '~을 준수하다'라는 동사 표현으로 comply(A)가 정답입니다. compliant는 형용사(be compliant with), compliance는 명사(in compliance with), complying은 현재분사라서 must 뒤에 바로 올 수 없습니다.",
                ),
                _quiz_item(
                    "d2q8",
                    "drill",
                    "상당한 vs 사려 깊은 · 오답률 64%",
                    "The renovation required a _______ amount of time and money, far more than the owner had originally expected.",
                    ["considerate", "considerable", "considering", "considered"],
                    1,
                    "양·정도가 '상당한' → considerable amount of. 사람 향한 배려는 considerate.",
                    "a considerable amount of는 '상당한 양의'라는 뜻으로 시간과 돈이 예상보다 훨씬 많이 들었다는 문맥에 맞습니다. considerate는 사람의 성향·태도가 '사려 깊은'이라는 뜻이라 사물·분량을 꾸미지 않습니다. considering은 '~을 고려하면'이라는 전치사, considered는 '고려된'이라는 뜻입니다. 따라서 considerable(B)가 정답입니다.",
                ),
                _quiz_item(
                    "d2q9",
                    "drill",
                    "historic vs historical · 오답률 60%",
                    "The museum's archives contain a rare collection of _______ documents from the early nineteenth century.",
                    ["historic", "historical", "historian", "historically"],
                    1,
                    "역사 연구·기록물과 관련된 자료 → historical. 역사적으로 중요한 사건·건물은 historic.",
                    "19세기 초의 기록물을 가리키므로 '역사와 관련된, 역사 연구용의'라는 뜻의 historical(B)이 알맞습니다. historic은 '역사적으로 중요한'이라는 뜻이라 historic documents라고 하면 '역사적으로 의미 있는 문서'라는 다른 뉘앙스가 됩니다. 박물관 기록보관소에 보관된 역사 자료라는 점에서 historical이 가장 자연스럽습니다.",
                ),
                _quiz_item(
                    "d2q10",
                    "drill",
                    "효율 vs 효과 · 오답률 58%",
                    "The new sorting machine is far more _______ than manual labor because it processes twice as many packages with fewer workers.",
                    ["efficient", "effective", "efficiency", "effectively"],
                    0,
                    "적은 인력·노력으로 두 배의 처리량 → more efficient.",
                    "more ___ than은 형용사 자리입니다. 적은 인력으로 더 많은 물량을 처리한다는 것은 낭비를 줄이고 효율이 높다는 뜻이므로 efficient(A)가 정답입니다. effective는 '원하는 결과를 내는'이라는 뜻이라 이 문맥의 '효율'과 구별됩니다. efficiency는 명사, effectively는 부사입니다.",
                ),
            ],
            "attachment": {
                "type": "note",
                "title": "Day 2 짝꿍 노트 · 품사·자리 함정 5쌍",
                "filename": "Day2_짝꿍노트.md",
                "content": _day2_note(),
                "size": len(_day2_note().encode("utf-8")),
            },
            "updated_at": SEED_UPDATED_AT,
        },
        "3": {
            "day": 3,
            "week": 1,
            "topic": "닮은꼴 어휘",
            "title": "닮은꼴 어휘 구별 5쌍",
            "summary": "respectful/respective/respectable, sensible/sensitive, affect/effect, expand/expend/expense, employ 가족 5쌍 — 뜻까지 갈라내는 3초컷 기준을 세웁니다.",
            "locked": False,
            "upcoming": False,
            "assignment_prompt": "닮은꼴 어휘 중 시험장에서 가장 자주 낚이는 쌍 1개와 구별 기준을 한 줄로 적어 보세요.",
            "note_md": _day3_note(),
            "quiz": [
                _quiz_item(
                    "d3q1",
                    "warmup",
                    "닮은꼴 3형제 · 오답률 74%",
                    "Each department head will present _______ sales figures at the morning briefing.",
                    ["respectful", "respective", "respectable", "respecting"],
                    1,
                    "복수명사 앞 '각자의' → respective.",
                    "respective는 '각자의, 각각의'로 뒤에 복수명사가 옵니다. respectful은 '존경하는·예의 바른', respectable은 '존경할 만한', respecting은 전치사 '~에 관하여'입니다. 각 부서장이 각자의 매출 수치를 발표한다는 문맥이므로 respective(B)가 정답입니다.",
                ),
                _quiz_item(
                    "d3q2",
                    "warmup",
                    "뜻 혼동 · 오답률 62%",
                    "It would be _______ to book the flights early, before the conference rates rise.",
                    ["sensible", "sensitive", "senseless", "sensory"],
                    0,
                    "'현명한 결정' → sensible. '민감한'은 sensitive.",
                    "sensible은 '현명한, 분별 있는', sensitive는 '민감한', senseless는 '무의미한·어리석은', sensory는 '감각의'입니다. 항공권을 미리 예약하는 것이 현명하다는 조언 문맥이므로 sensible(A)이 정답입니다.",
                ),
                _quiz_item(
                    "d3q3",
                    "warmup",
                    "명사 vs 동사 · 오답률 68%",
                    "The manager's decision had a direct _______ on the team's productivity.",
                    ["affect", "effect", "effective", "effectively"],
                    1,
                    "a/the + ___ + on → 명사 effect. have an effect on = 영향을 미치다.",
                    "affect는 동사 '~에 영향을 주다', effect는 명사 '결과·영향'입니다. a direct ___ on 구조에서 관사 a 뒤이므로 명사 effect(B)가 정답. 'have an effect on(~에 영향을 미치다)'로 통째로 기억하세요.",
                ),
                _quiz_item(
                    "d3q4",
                    "drill",
                    "respectful vs respectable · 오답률 65%",
                    "All staff members are expected to remain _______ toward customers, even when handling difficult complaints.",
                    ["respectful", "respective", "respectable", "respecting"],
                    0,
                    "사람을 향해 '예의·존경을 갖춘' → respectful (to/toward).",
                    "remain 뒤에 오는 형용사 자리이고, toward customers(고객을 향해)라는 방향 표현과 함께 '존경심·예의를 갖춘'이라는 뜻의 respectful(A)이 정답입니다. respective는 '각자의'(뒤에 복수명사), respectable은 '존경할 만한·괜찮은', respecting은 전치사 '~에 관하여'입니다.",
                ),
                _quiz_item(
                    "d3q5",
                    "drill",
                    "respectable vs respectful · 오답률 61%",
                    "The restaurant has built a _______ reputation over the years for its fresh ingredients and attentive service.",
                    ["respectful", "respective", "respectable", "respecting"],
                    2,
                    "'존경할 만한·괜찮은' 평판 → respectable. respectful은 '예의 바른'.",
                    "a respectable reputation은 '존경할 만한 평판'이라는 뜻으로 수년간 쌓아 온 레스토랑의 좋은 평판을 나타내기에 알맞습니다. respectful은 '존경하는·예의 바른'이라는 뜻으로 사람의 태도를 꾸미고, respective는 '각자의', respecting은 전치사입니다. 따라서 respectable(C)가 정답입니다.",
                ),
                _quiz_item(
                    "d3q6",
                    "drill",
                    "sensitive vs sensible · 오답률 63%",
                    "Employees should avoid discussing _______ topics such as politics or religion during business meals.",
                    ["sensible", "sensitive", "senseless", "sensory"],
                    1,
                    "'민감한 주제' → sensitive topics. '현명한'은 sensible.",
                    "정치나 종교처럼 다루기 조심스러운 '민감한' 주제라는 문맥이므로 sensitive(B)가 정답입니다. sensible은 '현명한, 분별 있는', senseless는 '무의미한·어리석은', sensory는 '감각의'라는 뜻입니다.",
                ),
                _quiz_item(
                    "d3q7",
                    "drill",
                    "affect vs effect · 오답률 60%",
                    "The sudden increase in fuel prices will undoubtedly _______ the company's transportation costs.",
                    ["affect", "effect", "effective", "effectively"],
                    0,
                    "조동사 will 뒤 동사 → affect(~에 영향을 주다). 명사 effect는 a/the effect on.",
                    "조동사 will과 부사 undoubtedly 뒤에는 동사 원형이 와야 합니다. affect는 '~에 영향을 주다'라는 타동사로 목적어 the company's transportation costs를 바로 받으므로 affect(A)가 정답입니다. effect는 명사 '결과·영향', effective는 형용사, effectively는 부사입니다.",
                ),
                _quiz_item(
                    "d3q8",
                    "drill",
                    "expend vs expand · 오답률 62%",
                    "The committee decided not to _______ additional funds on a project with such uncertain returns.",
                    ["expand", "expend", "expense", "expensive"],
                    1,
                    "돈·노력을 '쓰다(소비하다)' → expend. 규모를 '확장하다'는 expand.",
                    "to 뒤에 동사 원형이 오는 자리로, additional funds(추가 자금)를 '쓰다, 소비하다'라는 뜻의 expend(B)가 문맥에 맞습니다. expand는 '확장하다', expense는 명사 '비용', expensive는 형용사 '값비싼'입니다. '돈을 expend, 사업을 expand'로 묶어 기억하세요.",
                ),
                _quiz_item(
                    "d3q9",
                    "drill",
                    "expand vs expend · 오답률 58%",
                    "The retailer plans to _______ its operations into three Southeast Asian markets next year.",
                    ["expand", "expend", "expense", "expansion"],
                    0,
                    "사업·규모를 '확장하다' → expand. '돈을 쓰다'는 expend, 명사는 expansion/expense.",
                    "plans to 뒤에는 동사 원형이 와야 합니다. 사업 영역을 동남아 3개 시장으로 넓힌다는 문맥이므로 '확장하다'라는 뜻의 expand(A)가 정답입니다. expend는 '소비하다', expense와 expansion은 명사입니다.",
                ),
                _quiz_item(
                    "d3q10",
                    "drill",
                    "employee vs employer · 오답률 66%",
                    "Every new _______ is required to complete a confidentiality agreement before receiving access to client files.",
                    ["employee", "employer", "employment", "employ"],
                    0,
                    "고용되는 사람 '직원'은 employee(-ee), 고용하는 사람은 employer(-er).",
                    "비밀유지계약서를 작성하고 고객 파일에 접근하는 주체는 '직원'이므로 employee(A)가 정답입니다. employer는 '고용주', employment는 '고용·일자리'라는 명사, employ는 '고용하다'라는 동사입니다. -ee는 당하는 사람(직원), -er은 하는 사람(고용주)으로 구별하세요.",
                ),
            ],
            "attachment": {
                "type": "note",
                "title": "Day 3 짝꿍 노트 · 닮은꼴 어휘 구별 5쌍",
                "filename": "Day3_짝꿍노트.md",
                "content": _day3_note(),
                "size": len(_day3_note().encode("utf-8")),
            },
            "updated_at": SEED_UPDATED_AT,
        },
        # Day 4–14: full locked-preview content (seed_days.py)
        **_build_seed_days(SEED_UPDATED_AT),
    },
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


def _merge_seed_content_unlocked(store: dict) -> bool:
    """Backfill the full Day 4–14 curriculum into an existing v2 store.

    Stores created before the full curriculum shipped keep locked placeholder
    stubs for Day 4–14 (no quiz, no note). On first read each missing or
    empty stub day is topped up from SEED while:
      - days the admin already gave content (``quiz`` non-empty) are never touched;
      - a day cleared with DELETE /api/days/<n> (``cleared: True``) stays empty;
      - an existing day's lock state is preserved (a locked preview is never
        unlocked by this merge).
    Applicants, assignments and inquiries are never touched, and the store
    version stays 2.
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
        if isinstance(cur, dict) and cur.get("quiz"):
            continue  # admin-customised or already filled: keep as is
        if isinstance(cur, dict) and cur.get("cleared"):
            continue  # intentionally emptied via DELETE: leave empty
        merged_day = copy.deepcopy(seed_day)
        if isinstance(cur, dict):
            merged_day["locked"] = bool(cur.get("locked", seed_day.get("locked", True)))
        merged_day["day"] = n
        merged_day["week"] = 1 if n <= 7 else 2
        merged_day["upcoming"] = False
        days_raw[str(n)] = merged_day
        changed = True
    if store.get("program") != SEED["program"]:
        store["program"] = copy.deepcopy(SEED["program"])
        changed = True
    return changed


def _migrate_store_unlocked(store: dict) -> bool:
    """Upgrade an older seed store (v1: 3 questions/day) to the v2 curriculum.

    Admin-edited days are kept. Untouched v1 seed days are replaced with the v2
    seed, and locked v1 placeholder stubs pick up the new titles/descriptions.
    Applicants and assignments are never touched.
    """
    try:
        ver = int(store.get("version") or 1)
    except (TypeError, ValueError):
        ver = 1
    if ver >= int(SEED.get("version") or 1):
        return False
    store["program"] = copy.deepcopy(SEED["program"])
    days = store.setdefault("days", {})
    for n in range(1, TOTAL_DAYS + 1):
        seed_day = SEED["days"].get(str(n))
        if not seed_day:
            continue
        cur = days.get(str(n))
        if not isinstance(cur, dict) or not cur:
            days[str(n)] = copy.deepcopy(seed_day)
            continue
        if n <= 3:
            cur_quiz = cur.get("quiz") or []
            old_ids = {f"d{n}q1", f"d{n}q2", f"d{n}q3"}
            cur_ids = {q.get("id") for q in cur_quiz if isinstance(q, dict)}
            if len(cur_quiz) == 3 and cur_ids == old_ids:
                days[str(n)] = copy.deepcopy(seed_day)
            else:
                # Admin-customized day: keep its content, fill the new optional keys.
                cur.setdefault("assignment_prompt", "")
                att = cur.get("attachment")
                cur.setdefault("note_md", (att.get("content") or "") if isinstance(att, dict) and att.get("type") == "note" else "")
        else:
            # Old seed placeholders were locked stubs with no quiz; swap in the
            # full (locked) Day content shipped in the seed.
            if not (cur.get("quiz") or []):
                stub = copy.deepcopy(seed_day)
                stub["locked"] = True
                stub["upcoming"] = False
                days[str(n)] = stub
    store["version"] = int(SEED.get("version") or 2)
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
    """One day's public (or admin) view. Locked days hide quiz and attachment for students."""
    raw = raw or {}
    quiz = []
    for i, q in enumerate(raw.get("quiz") or []):
        if not isinstance(q, dict):
            continue
        section = q.get("section") if q.get("section") in ALLOWED_SECTIONS else ("warmup" if i < 3 else "drill")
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
            }
        )
    has_content = len(quiz) > 0
    locked = bool(raw.get("locked", not has_content))
    show = admin or (not locked)
    note_md = ""
    att = raw.get("attachment")
    if isinstance(att, dict) and att.get("type") == "note":
        note_md = att.get("content") or ""
    if not note_md:
        note_md = raw.get("note_md") or ""
    return {
        "day": n,
        "week": 1 if n <= 7 else 2,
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
        return _err(404, "not_found", "Day 번호는 1~14 사이입니다.")
    store = _read_store()
    raw = (store.get("days") or {}).get(str(day))
    return jsonify(day=_day_view(day, raw, admin=False))


@app.get("/api/days/<int:day>/attachment")
def api_day_attachment(day: int):
    if not (1 <= day <= TOTAL_DAYS):
        return _err(404, "not_found", "Day 번호는 1~14 사이입니다.")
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
        return _err(404, "not_found", "Day 번호는 1~14 사이입니다.")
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
        return _err(400, "invalid_day", "Day 번호는 1~14 사이여야 합니다.", {"day": "1~14 사이의 Day를 선택하세요."})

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
            section = "warmup" if i < 3 else "drill"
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
                att_title = _limit(att_in.get("title"), 80) or f"Day {n} 빨간펜 정리 노트"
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
        raw = {
            "day": n,
            "week": 1 if n <= 7 else 2,
            "topic": topic,
            "title": title,
            "summary": summary,
            "locked": locked,
            "upcoming": len(quiz_out) == 0,
            "assignment_prompt": assignment_prompt,
            "note_md": note_md,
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
        return _err(404, "not_found", "Day 번호는 1~14 사이입니다.")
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
        return _err(404, "not_found", "Day 번호는 1~14 사이입니다.")
    with _store_guard():
        store = _read_store_unlocked()
        days = store.setdefault("days", {})
        raw = days.get(str(day))
        if not raw or not (raw.get("quiz") or []):
            return _err(404, "not_found", f"Day {day}에 삭제할 자료가 없습니다.")
        stub = {
            "day": day,
            "week": 1 if day <= 7 else 2,
            "topic": "",
            "title": "",
            "summary": "",
            "locked": True,
            "upcoming": True,
            "cleared": True,
            "assignment_prompt": "",
            "note_md": "",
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
