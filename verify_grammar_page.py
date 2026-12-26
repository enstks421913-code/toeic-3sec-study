#!/usr/bin/env python3
"""Playwright QA for the @toeic.grammar.pick /grammar sales page (111쪽 · 17,900원).

Usage:
    LD_LIBRARY_PATH=/workspace/.local/chromelibs/usr/lib/x86_64-linux-gnu \
      python3 verify_grammar_page.py --base-url http://127.0.0.1:5088 --shots-dir ../../downloads/toeic-grammar-17900-local --serve
    python3 verify_grammar_page.py --base-url https://toeic-3sec-study.onrender.com --shots-dir ../../downloads/toeic-grammar-17900-live --mode live
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

PASS = 0
FAIL = 0
MOBILE_UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  PASS  {name}")
    else:
        FAIL += 1
        print(f"  FAIL  {name}  {detail}")


REQUIRED = [
    "17,900원", "111쪽", "14-DAY", "3초컷 문법 바이블",
    "3초컷 공식 42", "실전 112문항", "빨간펜 해설 112",
    "800점 필수", "850점 도약", "900점 킬러",
    "3초컷 치트시트", "14일 학습 트래커",
]
FORBIDDEN = ["19,900", "12,900", "51쪽", "함정 노트", "LC/RC 3초컷 실전 바이블입니다"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--shots-dir", required=True)
    ap.add_argument("--mode", choices=["local", "live"], default="local")
    ap.add_argument("--serve", action="store_true")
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
        tmp_data = tempfile.mkdtemp(prefix="toeic_grammar_ui_")
        env = dict(os.environ)
        env.update({"PORT": port, "HOST": "127.0.0.1", "DATA_DIR": tmp_data})
        env.pop("RENDER", None)
        server = subprocess.Popen(
            [sys.executable, "app.py"], cwd=os.path.dirname(os.path.abspath(__file__)),
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        for _ in range(60):
            try:
                with urllib.request.urlopen(base + "/healthz", timeout=2) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.3)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for name, vp, is_mobile in [
                ("desktop", {"width": 1440, "height": 1000}, False),
                ("mobile", {"width": 390, "height": 844}, True),
            ]:
                ctx = browser.new_context(
                    viewport=vp, device_scale_factor=2,
                    user_agent=(MOBILE_UA if is_mobile else None),
                    is_mobile=is_mobile, has_touch=is_mobile,
                )
                page = ctx.new_page()
                fails = []
                page.on("requestfailed", lambda r: fails.append(r.url))
                bad = []
                page.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
                resp = page.goto(base + "/grammar", wait_until="networkidle", timeout=60000)
                page.wait_for_timeout(800)
                check(f"{name}: GET /grammar -> 200", resp is not None and resp.status == 200, str(resp.status if resp else None))
                # scroll through to trigger lazy loading
                h = page.evaluate("document.body.scrollHeight")
                y = 0
                while y < h:
                    page.evaluate(f"window.scrollTo(0,{y})")
                    page.wait_for_timeout(110)
                    y += 700
                    h = page.evaluate("document.body.scrollHeight")
                page.evaluate("window.scrollTo(0,0)")
                page.wait_for_timeout(500)

                info = page.evaluate(r"""() => {
                  const txt = document.body.innerText;
                  const imgs = Array.from(document.querySelectorAll('img')).filter(i => (i.getAttribute('src') || '') !== '').map(i => ({
                    src: i.getAttribute('src') || '', alt: i.alt || '', nw: i.naturalWidth, nh: i.naturalHeight,
                    complete: i.complete,
                  }));
                  const links = Array.from(document.querySelectorAll('a')).map(a => ({t:(a.innerText||'').replace(/\s+/g,' ').trim().slice(0,60), href:a.href, target:a.target, rel:a.rel}));
                  const ids = Array.from(document.querySelectorAll('[id]')).map(e => e.id);
                  const anchors = Array.from(document.querySelectorAll('a[href^="#"]')).map(a => a.getAttribute('href'));
                  const overflowX = document.documentElement.scrollWidth - window.innerWidth;
                  return {txt, imgs, links, ids, anchors, overflowX,
                          title: document.title, desc: (document.querySelector('meta[name=description]')||{}).content,
                          h: document.body.scrollHeight};
                }""")
                check(f"{name}: title has 토익 파트 5 800·900 3초컷 문법 바이블", "토익 파트 5 800·900 3초컷 문법 바이블" in info["title"], info["title"])
                check(f"{name}: meta description has 111쪽 · 17,900원", "111쪽" in (info["desc"] or "") and "17,900원" in (info["desc"] or ""), info["desc"] or "")
                for kw in REQUIRED:
                    check(f"{name}: copy has “{kw}”", kw in info["txt"])
                for kw in FORBIDDEN:
                    check(f"{name}: no stale “{kw}”", kw not in info["txt"] and kw not in json.dumps(info["desc"], ensure_ascii=False))
                imgs_ok = all(i["complete"] and i["nw"] > 0 for i in info["imgs"])
                check(f"{name}: all {len(info['imgs'])} images loaded (naturalWidth>0)", imgs_ok and len(info["imgs"]) == 7,
                      str([(i["src"], i["nw"]) for i in info["imgs"] if i["nw"] == 0]))
                check(f"{name}: preview images 909x1287", all(i["nw"] == 909 and i["nh"] == 1287 for i in info["imgs"]),
                      str([(i["src"], i["nw"], i["nh"]) for i in info["imgs"]]))
                check(f"{name}: no failed requests", not fails, str(fails))
                check(f"{name}: no HTTP >= 400 responses", not bad, str(bad))
                check(f"{name}: no horizontal overflow", info["overflowX"] <= 0, str(info["overflowX"]))
                hrefs = [l["href"] for l in info["links"]]
                kakao = [l for l in info["links"] if l["href"] == "https://pf.kakao.com/_FxgJDX/chat"]
                pay = [l for l in info["links"] if "groble.im" in l["href"]]
                check(f"{name}: 3 Groble pay links -> /products/kvKMFx with target=_blank rel=noopener",
                      len(pay) == 3 and all(l["href"] == "https://www.groble.im/products/kvKMFx" and l["target"] == "_blank" and "noopener" in (l["rel"] or "") for l in pay),
                      str(pay))
                check(f"{name}: kakao 1:1 links present (>=4) with target=_blank rel=noopener",
                      len(kakao) >= 4 and all(l["target"] == "_blank" and "noopener" in (l["rel"] or "") for l in kakao),
                      str(len(kakao)))
                check(f"{name}: cross links /quiz?source=grammar & /?source=grammar & /real",
                      any(h.endswith("/quiz?source=grammar") for h in hrefs) and any(h.endswith("/?source=grammar") for h in hrefs) and any(h.endswith("/real") for h in hrefs), str(hrefs))
                check(f"{name}: in-page anchors all resolve", all(a.lstrip("#") in info["ids"] for a in info["anchors"]), str([a for a in info["anchors"] if a.lstrip("#") not in info["ids"]]))

                # Lightbox: open first preview, then close with Escape
                page.locator(".prev-btn").first.click()
                page.wait_for_timeout(300)
                lb_open = page.evaluate("document.getElementById('lightbox').classList.contains('open') && document.querySelector('#lightbox img').naturalWidth > 0")
                check(f"{name}: preview lightbox opens with image", bool(lb_open))
                page.keyboard.press("Escape")
                page.wait_for_timeout(200)
                lb_closed = page.evaluate("!document.getElementById('lightbox').classList.contains('open')")
                check(f"{name}: lightbox closes on Escape", bool(lb_closed))

                # FAQ details open
                page.locator(".faq details summary", has_text="제 점수대").click()
                page.wait_for_timeout(200)
                faq_open = page.evaluate("Array.from(document.querySelectorAll('.faq details')).some(d => d.open && d.innerText.includes('배지 1(42문항)'))")
                check(f"{name}: score-track FAQ expands with 42문항 copy", bool(faq_open))

                page.evaluate("window.scrollTo(0,0)")
                page.wait_for_timeout(300)
                page.screenshot(path=os.path.join(shots, f"{name}_01_hero.png"))
                page.screenshot(path=os.path.join(shots, f"{name}_00_full.png"), full_page=True)
                # section shots
                for sec_id in ("intro", "track", "formula", "toc", "preview", "buy"):
                    el = page.locator(f"#{sec_id}")
                    el.scroll_into_view_if_needed()
                    page.wait_for_timeout(250)
                    el.screenshot(path=os.path.join(shots, f"{name}_sec_{sec_id}.png"))
                summary = {
                    "name": name, "height": info["h"], "imgs": len(info["imgs"]),
                    "kakao_links": len(kakao), "anchors": info["anchors"], "overflowX": info["overflowX"],
                    "failed": fails, "bad": bad,
                }
                with open(os.path.join(shots, f"{name}_summary.json"), "w", encoding="utf-8") as fh:
                    json.dump(summary, fh, ensure_ascii=False, indent=1)
                print("SUMMARY", json.dumps(summary, ensure_ascii=False))
                ctx.close()
            browser.close()
    finally:
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=8)
            except Exception:
                server.kill()

    print(f"\nRESULT: {PASS} passed, {FAIL} failed")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
