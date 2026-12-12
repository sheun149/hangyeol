"""한결 라이브(GitHub Pages) 검증 — 390×844 @2x, 실제 URL에서 전 흐름.

몸 부위 선택 → 단어 3개(4개째 차단·직접 쓰기) → 한 줄 저장 → 홈·기록 반영 →
새로고침 유지 → 오프라인 새로고침 → 콘솔 에러 0 → 가로 넘침 0.
"""
import os, json
from playwright.sync_api import sync_playwright

URL = "https://sheun149.github.io/hangyeol/"
OUT = "/workspace/downloads/hangyeol-live"
os.makedirs(OUT, exist_ok=True)

PASS, FAIL = [], []
def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f"  ({detail})" if detail else ""))

def layout(page):
    return page.evaluate("""() => {
      const s = document.querySelector('.screen.active');
      const all = [...s.querySelectorAll('*')];
      const r = el => el.getBoundingClientRect();
      const inScroller = el => el.closest && el.closest('.cats') !== null;
      const wide = all.filter(el => r(el).width>0 && !inScroller(el) && (r(el).right>390.6 || r(el).left<-0.6))
        .map(el => (el.className.baseVal !== undefined ? 'svg:'+el.className.baseVal : el.className) || el.tagName);
      const below = all.filter(el => r(el).height>0 && r(el).width>0 && r(el).bottom>844.6)
        .map(el => (el.className.baseVal !== undefined ? 'svg:'+el.className.baseVal : el.className) || el.tagName);
      return {screen:s.id, docScrollW:document.documentElement.scrollWidth,
              pageScrollH:s.scrollHeight,
              wide:[...new Set(wide)].slice(0,6), below:[...new Set(below)].slice(0,6)};
    }""")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2,
                        locale="ko-KR", reduced_motion="reduce")
    page = ctx.new_page()
    errs, reqfail = [], []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("requestfailed", lambda r: reqfail.append(f"{r.url} {r.failure}"))

    resp = page.goto(URL, wait_until="networkidle")
    check("라이브 응답 200", resp.status == 200, str(resp.status))
    check("HTTPS 보안 컨텍스트", page.evaluate("window.isSecureContext") is True)
    check("제목", page.title() == "한결 — 정서 세분화 30초", page.title())
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(600)

    # ── 첫 사용자 0부터 ────────────────────────────
    check("첫 실행: 저장소 비어 있음", page.evaluate("JSON.parse(localStorage.getItem('hangyeol-v1')).sessions.length") == 0)
    check("첫 실행: 오늘 0/2", page.inner_text("#st-today").replace("\n","") == "0/2")
    check("첫 실행: 연속 0일", page.inner_text("#st-streak").replace("\n","") == "0일")
    check("첫 실행: 어휘 폭 0개", page.inner_text("#home-breadth").replace("\n","") == "0개")
    L = layout(page)
    check("홈: 가로 넘침 0", L["docScrollW"] == 390 and not L["wide"], str(L["wide"]))
    check("홈: 세로 844 이내", L["pageScrollH"] <= 844 and not L["below"], str(L["below"]))
    page.screenshot(path=f"{OUT}/01-home-first.png")

    # ── 1단계: 몸 ─────────────────────────────────
    page.click("#go-body"); page.wait_for_timeout(400)
    page.click('.part[data-part="sh"]'); page.click('.part[data-part="chest"]'); page.wait_for_timeout(300)
    check("몸: 반응 부위 문구", page.inner_text("#body-summary") == "어깨 · 가슴에서 반응이 왔어요", page.inner_text("#body-summary"))
    L = layout(page)
    check("몸: 가로 넘침 0", not L["wide"], str(L["wide"]))
    check("몸: 세로 844 이내", L["pageScrollH"] <= 844 and not L["below"], str(L["below"]))
    page.screenshot(path=f"{OUT}/02-body.png")

    # ── 2단계: 세 단어 ────────────────────────────
    page.click("#body-next"); page.wait_for_timeout(350)
    page.click('.wchip[data-w="답답함"]'); page.click('.wchip[data-w="찜찜함"]'); page.wait_for_timeout(200)
    check("단어: 2/3 · 다음 비활성", "2/3" in page.inner_text("#tray-hint") and page.get_attribute("#words-next","disabled") is not None)
    page.click("#btn-write"); page.wait_for_timeout(150)
    page.fill("#write-field", "뻘쭘함"); page.click("#write-add"); page.wait_for_timeout(300)
    picked = page.eval_on_selector_all(".slot.filled .w","e=>e.map(x=>x.textContent)")
    check("단어: 직접 쓰기 포함 3개", picked == ["답답함","찜찜함","뻘쭘함"], str(picked))
    page.click('.wchip[data-w="거북함"]'); page.wait_for_timeout(200)
    check("단어: 4번째 차단", page.eval_on_selector_all(".slot.filled .w","e=>e.length") == 3)
    check("단어: 차단 안내", "세 개까지만" in page.inner_text("#tray-hint"))
    check("단어: 3개면 다음 활성", page.get_attribute("#words-next","disabled") is None)
    L = layout(page)
    check("단어: 가로 넘침 0", not L["wide"], str(L["wide"]))
    check("단어: 세로 844 이내", L["pageScrollH"] <= 844 and not L["below"], str(L["below"]))
    page.screenshot(path=f"{OUT}/03-words.png")
    page.wait_for_timeout(1500)

    # ── 3단계: 한 줄 저장 ─────────────────────────
    page.click("#words-next"); page.wait_for_timeout(350)
    check("한 줄: 세 단어 전달", page.eval_on_selector_all("#note-words b","e=>e.map(x=>x.textContent)") == ["답답함","찜찜함","뻘쭘함"])
    page.fill("#note-input", "회의에서 할 말을 못 했다")
    page.screenshot(path=f"{OUT}/04-note.png")
    page.click("#note-save"); page.wait_for_timeout(700)
    check("저장: 완료 화면", page.inner_text("#saved-title") == "오늘 1/2 완료", page.inner_text("#saved-title"))
    page.screenshot(path=f"{OUT}/05-saved.png")

    # ── 기록 반영 ─────────────────────────────────
    page.click(".saved-actions [data-go='log']"); page.wait_for_timeout(500)
    tl = page.inner_text("#log-tl")
    check("기록: 타임라인에 새 기록", "답답함" in tl and "회의에서 할 말을 못 했다" in tl)
    check("기록: 어휘 폭 3개", page.inner_text("#log-breadth").replace("\n","") == "3개")
    check("기록: 이번 주 1회", page.inner_text("#log-count") == "이번 주 1회")
    L = layout(page)
    check("기록: 가로 넘침 0", not L["wide"], str(L["wide"]))
    page.screenshot(path=f"{OUT}/06-log.png")

    page.click(".tab-item[data-go='home']"); page.wait_for_timeout(400)
    check("홈: 1/2 반영", page.inner_text("#st-today").replace("\n","") == "1/2")
    check("홈: 어휘 폭 3개", page.inner_text("#home-breadth").replace("\n","") == "3개")
    check("홈: 자주 쓴 단어", page.eval_on_selector_all("#home-words .mini-chip","e=>e.length") == 3)
    page.screenshot(path=f"{OUT}/07-home-after.png")

    # ── 새로고침 유지 ─────────────────────────────
    page.reload(wait_until="networkidle"); page.wait_for_timeout(600)
    check("새로고침: 1/2 유지", page.inner_text("#st-today").replace("\n","") == "1/2")
    check("새로고침: 어휘 폭 유지", page.inner_text("#home-breadth").replace("\n","") == "3개")
    check("새로고침: 기록 1건 유지", page.evaluate("JSON.parse(localStorage.getItem('hangyeol-v1')).sessions.length") == 1)

    # ── PWA 확인 ──────────────────────────────────
    man = json.loads(page.evaluate("fetch('manifest.json').then(r=>r.text())"))
    check("PWA: 이름/standalone/테마", man["name"]=="한결" and man["display"]=="standalone" and man["theme_color"]=="#FBF6EE")
    check("PWA: 아이콘 192/512/maskable", {i["sizes"] for i in man["icons"]} >= {"192x192","512x512"} and any(i.get("purpose")=="maskable" for i in man["icons"]))
    codes = page.evaluate("""async () => {
      const files=['manifest.json','sw.js','icons/icon-192.png','icons/icon-512.png','icons/icon-maskable-512.png','icons/apple-touch-icon-180.png','PretendardVariable.woff2'];
      const out={}; for (const f of files){ const r=await fetch(f); out[f]=r.status; } return out;
    }""")
    check("자산: 모두 200", all(v==200 for v in codes.values()), str(codes))
    check("PWA: 서비스 워커 활성", page.evaluate("navigator.serviceWorker.ready.then(r=>!!r.active)") is True)
    check("PWA: 페이지가 SW 제어", page.evaluate("navigator.serviceWorker.controller !== null") is True)

    # ── 오프라인 새로고침 ─────────────────────────
    online_fails = list(reqfail)
    check("실패 요청 0 (온라인 구간)", not online_fails, str(online_fails[:4]))
    ctx.set_offline(True)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(900)
    check("오프라인: 앱이 열림", page.is_visible("#s-home"), page.evaluate("document.querySelector('.screen.active').id"))
    check("오프라인: 기록 유지", page.inner_text("#st-today").replace("\n","") == "1/2")
    check("오프라인: 폰트 로컬 적용", page.evaluate("getComputedStyle(document.body).fontFamily.includes('Pretendard')") is True)
    page.screenshot(path=f"{OUT}/08-offline.png")
    ctx.set_offline(False)
    page.reload(wait_until="networkidle"); page.wait_for_timeout(400)

    # ── 초기화 2단계(실데이터) ────────────────────
    page.click("#tab-log"); page.wait_for_timeout(300)
    page.click("#reset-open"); page.wait_for_timeout(300)
    check("초기화: 1단계", "1 / 2" in page.inner_text("#reset-eyebrow") and page.is_visible("#reset-modal"))
    page.screenshot(path=f"{OUT}/09-reset.png")
    page.click("#reset-confirm"); page.wait_for_timeout(300)
    check("초기화: 2단계", "2 / 2" in page.inner_text("#reset-eyebrow"))
    page.click("#reset-confirm"); page.wait_for_timeout(600)
    check("초기화: 0으로", page.inner_text("#st-today").replace("\n","") == "0/2" and page.evaluate("JSON.parse(localStorage.getItem('hangyeol-v1')).sessions.length") == 0)
    page.screenshot(path=f"{OUT}/10-after-reset.png")

    check("콘솔 에러 0", not errs, str(errs[:4]))
    print("오프라인 전환 시 중단된 요청(정상):", len(reqfail) - len(online_fails))
    print(f"\n{len(PASS)} passed / {len(FAIL)} failed")
    if FAIL: print("FAILED:", FAIL)
    b.close()
