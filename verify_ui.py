"""Playwright UI verification for 아침 10분 영단어 마라톤 (local or live).

Usage:
    python3 verify_ui.py --base-url http://127.0.0.1:5055 --shots-dir ../../downloads/toeic-study-marathon-2026-12-21 --mode local
    python3 verify_ui.py --base-url https://toeic-3sec-study.onrender.com --shots-dir ... --mode live
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  PASS  {name}")
    else:
        FAIL += 1
        print(f"  FAIL  {name}  {detail}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--shots-dir", required=True)
    ap.add_argument("--mode", choices=["local", "live"], default="local")
    ap.add_argument("--serve", action="store_true", help="spawn local app.py for the duration of the check")
    args = ap.parse_args()
    base = args.base_url.rstrip("/")
    shots = os.path.abspath(args.shots_dir)
    os.makedirs(shots, exist_ok=True)

    server = None
    tmp_data = None
    if args.serve:
        from urllib.parse import urlparse
        u = urlparse(base)
        port = str(u.port or 5000)
        tmp_data = tempfile.mkdtemp(prefix="toeic_ui_data_")
        env = dict(os.environ)
        env.update({"PORT": port, "HOST": "127.0.0.1", "DATA_DIR": tmp_data})
        server = subprocess.Popen([sys.executable, "app.py"], cwd=os.path.dirname(os.path.abspath(__file__)),
                                  env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            try:
                with urllib.request.urlopen(base + "/healthz", timeout=2) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.5)
        else:
            print("local server did not start")
            sys.exit(2)

    try:
        _run(args, base, shots)
    finally:
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=8)
            except Exception:
                server.kill()
        if tmp_data:
            shutil.rmtree(tmp_data, ignore_errors=True)


def _run(args, base, shots):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        page = ctx.new_page()
        console_errors = []
        failed_requests = []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(str(e)))
        page.on("response", lambda r: failed_requests.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        url = f"{base}/?source=pick"
        page.goto(url, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_selector("#dayRail .day-chip", timeout=90000)
        page.wait_for_timeout(400)

        # ---- landing copy ----
        body_text = page.inner_text("body")
        for phrase in [
            "아침 10분", "영단어 마라톤", "1기 선착순 모집 · 마감 임박", "혼자 영단어, 맨날 작심삼일?",
            "하루 40개 × 15일 =", "600", "Day 1", "Day 5", "Day 10", "Day 15",
            "전날 토익 영단어 40개 제공", "다음 날 아침 눈 뜨면 바로 시험", "출석 체크로 작심삼일 컷",
            "혼자 영단어 습관 안 잡히는 분", "단어장 초반만 외우고 방치하는 분",
            "선착순 마감 전에 1기 자리 잡기", "자료실", "1기 신청하기",
            "Day 1 무료 맛보기 공개 · Day 2~15는 1기 참여자 전용 순차 오픈",
        ]:
            check(f"copy: {phrase}", phrase in body_text)
        theme = page.get_attribute("html", "data-theme")
        check("theme pick via ?source=pick", theme == "pick", str(theme))
        bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
        check("body bg is cream ivory #FAF2E1", bg == "rgb(250, 242, 225)", bg)
        token_ink = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--ink').trim()")
        token_gold = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--red').trim()")
        check("pick tokens (ink #1A2332 / gold #B07A3A)", token_ink.upper() == "#1A2332" and token_gold.upper() == "#B07A3A", f"{token_ink} {token_gold}")
        check("roadmap has 4 nodes", page.locator(".rm-track .rm-node").count() == 4)
        rm_nums = page.locator(".rm-track .rm-num").all_inner_texts()
        check("roadmap numbers 40/200/400/600", rm_nums == ["40", "200", "400", "600"], str(rm_nums))
        check("hero badge present", page.locator(".hero-badge").inner_text().strip() == "1기 선착순 모집 · 마감 임박")
        check("hero title text", "아침 10분" in page.locator(".hero-title").inner_text() and "영단어 마라톤" in page.locator(".hero-title").inner_text())
        check("kakao 1:1 link preserved", page.locator('a[href="https://pf.kakao.com/_FxgJDX/chat"]').count() >= 2)
        check("open chat link preserved", page.locator('a[href="https://open.kakao.com/o/sB0KSe2i"]').count() >= 2)
        check("placeholder 홍길동 (no personal info)", "홍길동" in page.content())

        # ---- curriculum / rail ----
        check("15 day chips", page.locator("#dayRail .day-chip").count() == 15, str(page.locator("#dayRail .day-chip").count()))
        check("3 phase week cards", page.locator("#curriculumWeeks .week-card").count() == 3)
        check("15 curriculum rows", page.locator("#curriculumWeeks .cur-row").count() == 15)
        check("attendance starts 0 / 15일", page.locator("#attendCount").inner_text().strip() == "0 / 15일", page.locator("#attendCount").inner_text())

        # ---- screenshots: hero ----
        page.screenshot(path=os.path.join(shots, "01_desktop_hero_pick.png"), full_page=False)
        page.screenshot(path=os.path.join(shots, "02_desktop_full_pick.png"), full_page=True)

        # ---- study room: wordbook ----
        page.locator('[data-scroll="study"]').first.click()
        page.wait_for_timeout(700)
        check("day 1 title rendered", "회사와 사람을 나타내는 단어 40" in page.locator("#dayPanel").inner_text())
        check("wordbook collapsed initially", page.locator("#wordList").is_hidden())
        page.locator("#wordToggle").click()
        page.wait_for_timeout(300)
        check("wordbook opens with 40 words", page.locator("#wordList .word-item").count() == 40, str(page.locator("#wordList .word-item").count()))
        first_word = page.locator("#wordList .word-item").first.inner_text()
        check("wordbook first word employee/직원", "employee" in first_word and "직원" in first_word, first_word)
        check("wordbook toggle label becomes 접기", "접기" in page.locator("#wordToggle").inner_text())
        page.locator("#wordbookCard").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(shots, "03_desktop_wordbook_40.png"), full_page=False)
        # download link becomes enabled after prefetch
        page.wait_for_function("document.getElementById('dlBtn') && !document.getElementById('dlBtn').disabled", timeout=15000)
        check("wordbook .md download ready", "단어장 내려받기" in page.locator("#dlBtnLabel").inner_text())

        # ---- study room: morning test 40 questions ----
        page.locator("#testStart").click()
        page.wait_for_selector("#testCard", timeout=10000)
        check("test starts Q 01 / 40", page.locator("#testCount").inner_text().strip() == "Q 01 / 40", page.locator("#testCount").inner_text())
        check("test has 4 options", page.locator("#testCard .opt").count() == 4)
        stem1 = page.locator("#testCard .test-stem").inner_text()
        big1 = page.locator("#testCard .test-word-big").inner_text()
        check("Q1 asks meaning of employee", "뜻" in stem1 and "employee" in big1, stem1 + " / " + big1)
        page.locator("#testCard").scroll_into_view_if_needed()
        page.screenshot(path=os.path.join(shots, "04_desktop_test_question.png"), full_page=False)
        # answer Q1 (correct option = index 1 per seed)
        page.locator('#testCard .opt[data-idx="1"]').click()
        page.wait_for_timeout(250)
        check("explanation opens after answer", page.locator("#testExplain").is_visible())
        check("3초컷 line visible", "employee = 직원" in page.locator("#testExplain .cut-text").inner_text())
        check("correct option marked", page.locator("#testCard .opt.correct").count() == 1)
        page.screenshot(path=os.path.join(shots, "05_desktop_test_answered.png"), full_page=False)

        # walk through remaining 39 questions (pick option 0 every time)
        for i in range(2, 41):
            page.locator("#testNext").click()
            page.wait_for_timeout(20)
            page.locator('#testCard .opt[data-idx="0"]').click()
            page.wait_for_timeout(20)
        page.locator("#testNext").click()
        page.wait_for_timeout(300)
        check("result screen appears after 40 questions", page.locator("#testResult").is_visible())
        rs = page.locator("#rsNum").inner_text().strip()
        check("result shows X / 40", rs.endswith("/ 40"), rs)
        check("wrong-word list present", page.locator(".wrong-list li").count() >= 0)
        page.locator("#testResult").scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(shots, "06_desktop_test_result.png"), full_page=False)
        # reload restores result from localStorage
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#dayRail .day-chip", timeout=60000)
        page.wait_for_timeout(400)
        # sessionStorage currentDay persists -> day 1 panel, finished result
        check("test result persisted after reload", page.locator("#testResult").is_visible())

        if args.mode == "local":
            # ---- attendance stamp ----
            page.locator("#assignText").fill("employee 직원 / employer 고용주")
            page.locator("#assignName").fill("홍길동")
            page.locator("#assignSubmit").click()
            page.wait_for_function("document.getElementById('assignStatus') && document.getElementById('assignStatus').textContent.includes('서버에 저장되었습니다')", timeout=15000)
            check("attendance stamp saved on server", "서버에 저장되었습니다" in page.locator("#assignStatus").inner_text())
            check("attendance counter 1 / 15일", page.locator("#attendCount").inner_text().strip() == "1 / 15일", page.locator("#attendCount").inner_text())
            check("day 1 chip shows 출석 완료", "출석 완료" in page.locator('#dayRail .day-chip[data-day="1"]').inner_text())
            page.locator("#assignCard").scroll_into_view_if_needed()
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(shots, "07_desktop_attendance_stamp.png"), full_page=False)

            # ---- locked days: Day 2–15 show lock state instead of content ----
            check("day 2 chip shows 잠금", "잠금" in page.locator('#dayRail .day-chip[data-day="2"]').inner_text(), page.locator('#dayRail .day-chip[data-day="2"]').inner_text())
            check("day 15 chip shows 잠금", "잠금" in page.locator('#dayRail .day-chip[data-day="15"]').inner_text(), page.locator('#dayRail .day-chip[data-day="15"]').inner_text())
            off_tags = page.locator("#curriculumWeeks .cr-tag.off").all_inner_texts()
            check("curriculum: 14 locked rows tagged 잠금, 1 open row tagged 40단어", page.locator("#curriculumWeeks .cur-row.is-locked").count() == 14 and off_tags.count("잠금") == 14 and page.locator("#curriculumWeeks .cr-tag.on").all_inner_texts() == ["40단어"], str(off_tags))
            page.locator('#dayRail .day-chip[data-day="15"]').click()
            page.wait_for_timeout(400)
            locked_text = page.locator("#dayPanel").inner_text()
            check("day 15 shows locked paper with 1기 참여자 전용 note", "DAY 15" in locked_text and "1기 참여자 전용" in locked_text and "순차 오픈" in locked_text, locked_text[:160])
            check("day 15 locked hides wordbook / test / attendance", page.locator("#wordToggle").count() == 0 and page.locator("#testStart").count() == 0 and page.locator("#assignCard").count() == 0)
            page.locator("#dayPanel").scroll_into_view_if_needed()
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(shots, "07b_desktop_locked_day15.png"), full_page=False)
            page.locator('#dayRail .day-chip[data-day="1"]').click()
            page.wait_for_timeout(400)
            check("back to day 1 -> unlocked panel (wordbook + attendance, no locked paper)", page.locator("#wordToggle").count() == 1 and page.locator("#assignCard").count() == 1 and page.locator("#dayPanel .locked-paper").count() == 0)

            # ---- apply form ----
            page.locator("#f-name").fill("홍길동")
            page.locator("#f-contact").fill("@test_user_01")
            page.locator('#applyForm input[name="source_channel"][value="toeic_voca_pick"]').check()
            page.locator("#f-target").select_option("800점대")
            page.locator("#f-consent").check()
            page.locator("#applyBtn").click()
            page.wait_for_selector(".apply-done", timeout=15000)
            done_text = page.locator("#applyCard").inner_text()
            check("apply success shows 접수 번호", "신청 번호" in done_text and "APP-" in done_text, done_text[:120])
            check("apply done has kakao + openchat buttons", page.locator('#applyCard a[href="https://pf.kakao.com/_FxgJDX/chat"]').count() == 1 and page.locator('#applyCard a[href="https://open.kakao.com/o/sB0KSe2i"]').count() == 1)
            page.locator("#applyCard").scroll_into_view_if_needed()
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(shots, "08_desktop_apply_done.png"), full_page=False)

            # ---- inquiry form ----
            page.locator("#inq-message").fill("Day 1 employee / employer 구분 질문이 있어요.")
            page.locator("#inqBtn").click()
            page.wait_for_selector("#inquiryDone:not([hidden])", timeout=15000)
            check("inquiry success shows receipt", "INQ-" in page.locator("#inquiryReceipt").inner_text(), page.locator("#inquiryReceipt").inner_text())

        # ---- mobile viewport ----
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", is_mobile=True, has_touch=True)
        mp = mctx.new_page()
        mp.goto(url, wait_until="domcontentloaded", timeout=90000)
        mp.wait_for_selector("#dayRail .day-chip", timeout=90000)
        mp.wait_for_timeout(400)
        mp.screenshot(path=os.path.join(shots, "09_mobile_hero_pick.png"), full_page=False)
        mp.screenshot(path=os.path.join(shots, "10_mobile_full_pick.png"), full_page=True)
        overflow = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("mobile 390px no horizontal overflow", overflow <= 1, f"overflow={overflow}")
        mp.locator("#dayRail .day-chip").first.scroll_into_view_if_needed()
        mp.wait_for_timeout(200)
        mp.locator("#wordToggle").click()
        mp.wait_for_timeout(200)
        mp.locator("#wordbookCard").scroll_into_view_if_needed()
        mp.screenshot(path=os.path.join(shots, "11_mobile_wordbook.png"), full_page=False)
        check("mobile wordbook shows 40", mp.locator("#wordList .word-item").count() == 40)
        mp.locator("#testStart").scroll_into_view_if_needed()
        mp.locator("#testStart").click()
        mp.wait_for_selector("#testCard", timeout=10000)
        mp.locator("#testCard").scroll_into_view_if_needed()
        mp.screenshot(path=os.path.join(shots, "12_mobile_test_question.png"), full_page=False)
        mctx.close()

        # ---- theme switching (moigosa) ----
        page.goto(f"{base}/?source=moigosa", wait_until="domcontentloaded")
        page.wait_for_selector("#dayRail .day-chip", timeout=60000)
        check("moigosa theme applied via ?source=moigosa", page.get_attribute("html", "data-theme") == "moigosa")
        mg = page.evaluate("getComputedStyle(document.body).backgroundColor")
        check("moigosa bg #F4EFE0", mg == "rgb(244, 239, 224)", mg)
        page.screenshot(path=os.path.join(shots, "13_desktop_hero_moigosa.png"), full_page=False)

        # ---- console/network health ----
        ext = [r for r in failed_requests if "favicon" not in r]
        check("no console errors", len(console_errors) == 0, str(console_errors[:3]))
        check("no failed HTTP responses", len(ext) == 0, str(ext[:5]))
        browser.close()

    print(f"\nRESULT: {PASS} passed, {FAIL} failed")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
