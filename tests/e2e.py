"""End-to-end acceptance tests against the DEPLOYED site.

Usage:
    pip install playwright && python -m playwright install chromium
    python tests/e2e.py [base_url]

Writes tests/results/e2e-results.json and tests/results/e2e-results.md.
Every test records PASS/FAIL plus the evidence it measured; nothing is hard-coded.

Why Playwright and not curl: InfinityFree answers the first request with a
JavaScript bot check (aes.js -> cookie __test -> redirect to ?i=1). curl gets the
check page; a real browser passes it, so headers, redirects and 404 are tested here.

Optional tools (paths via env vars, skipped tests are recorded as SKIPPED, never PASS):
    AXE_JS      path to axe-core/axe.min.js
    LIGHTHOUSE  path to the lighthouse CLI
"""
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import traceback

from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://sanzhar-saparkhan.infinityfree.io").rstrip("/")
HOST = re.sub(r"^https?://", "", BASE)
ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "tests" / "results"
PAGES = ["index.html", "education.html", "projects.html", "about.html", "contact.html"]
LANGS = ["kk", "ru", "en"]
KAZAKH_LETTERS = "әғқңөұүһі"

results = []


def record(tid, ref, title, func):
    """Run one test and store PASS / FAIL / SKIPPED with evidence."""
    print(f"[{tid}] {title} ... ", end="", flush=True)
    try:
        evidence = func()
        status = "PASS"
        if isinstance(evidence, tuple) and evidence[0] == "SKIPPED":
            status, evidence = "SKIPPED", evidence[1]
    except AssertionError as e:
        status, evidence = "FAIL", str(e)
    except Exception as e:  # infrastructure error is also a failure, with traceback
        status, evidence = "FAIL", "ERROR: " + "".join(traceback.format_exception_only(type(e), e)).strip()
    print(status)
    results.append({"id": tid, "ref": ref, "title": title, "status": status, "evidence": evidence})


def goto(page, path, lang=None):
    url = f"{BASE}/{path.lstrip('/')}"
    if lang:
        url += ("&" if "?" in url else "?") + f"lang={lang}"
    resp = page.goto(url, wait_until="networkidle")
    return resp


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    started = datetime.datetime.now().isoformat(timespec="seconds")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        chromium_path = p.chromium.executable_path

        def new_ctx(width=1440, height=900, **kw):
            ctx = browser.new_context(viewport={"width": width, "height": height},
                                      reduced_motion="reduce", **kw)
            pg = ctx.new_page()
            pg.goto(BASE + "/", wait_until="networkidle")      # pass bot check once
            pg.evaluate("localStorage.clear()")
            return ctx, pg

        # ------------------------------------------------------------------ AC-01
        def t01():
            ev = {}
            for w, h in ((1440, 900), (375, 812)):
                ctx, pg = new_ctx(w, h)
                goto(pg, "index.html")
                info = pg.evaluate("""() => {
                    const r = s => document.querySelector(s).getBoundingClientRect();
                    return { h1: document.querySelector('h1').textContent.trim(),
                             lead: document.querySelector('.lead').textContent.trim(),
                             introBottom: Math.round(r('.hero-intro').bottom),
                             h1Top: Math.round(r('h1').top), vh: innerHeight, scrollY: scrollY }; }""")
                ctx.close()
                assert info["h1"] == "Санжар Сапархан", f"{w}px: h1 = {info['h1']!r}"
                assert "KBTU" in info["lead"], f"{w}px: university not in lead: {info['lead']!r}"
                assert info["scrollY"] == 0 and info["introBottom"] <= info["vh"], \
                    f"{w}px: intro bottom {info['introBottom']} > viewport {info['vh']}"
                ev[f"{w}x{h}"] = info
            return ev
        record("T01", "AC-01 / FR-01", "Name, university and one-line intro visible without scrolling (1440 and 375 px)", t01)

        # ------------------------------------------------------------------ AC-02
        def t02():
            ctx, pg = new_ctx()
            checked = {}
            for page_name in PAGES + ["missing-page-for-404"]:
                goto(pg, page_name)
                before_path = pg.evaluate("location.pathname")
                pg.click("button[data-lang='kk']")
                res = pg.evaluate("""() => {
                    const d = window.I18N.kk; const bad = [];
                    document.querySelectorAll('[data-i18n]').forEach(el => {
                        const k = el.dataset.i18n;
                        if (el.textContent !== d[k]) bad.push(k); });
                    document.querySelectorAll('[data-i18n-attr]').forEach(el => {
                        el.dataset.i18nAttr.split(';').forEach(pair => {
                            const [a, k] = pair.split(':');
                            if (el.getAttribute(a) !== d[k]) bad.push(a + ':' + k); }); });
                    return { lang: document.documentElement.lang, title: document.title,
                             titleOk: document.title === d[document.querySelector('title').dataset.i18n],
                             nodes: document.querySelectorAll('[data-i18n],[data-i18n-attr]').length,
                             path: location.pathname, bad }; }""")
                assert res["lang"] == "kk", f"{page_name}: lang={res['lang']}"
                assert res["titleOk"], f"{page_name}: title not Kazakh: {res['title']}"
                assert not res["bad"], f"{page_name}: untranslated keys {res['bad']}"
                assert res["path"] == before_path, f"{page_name}: page changed {before_path} -> {res['path']}"
                checked[page_name] = {"translated_nodes": res["nodes"], "title": res["title"]}
            ctx.close()
            return checked
        record("T02", "AC-02 / FR-08", "KZ switches lang, title and every translated node; user stays on the same page (6 pages)", t02)

        # ------------------------------------------------------------------ AC-03
        def t03():
            ctx, pg = new_ctx()
            goto(pg, "index.html")
            pg.click("button[data-lang='en']")
            pg.click("nav a[href='education.html']")
            pg.wait_for_load_state("networkidle")
            after_nav = pg.evaluate("[document.documentElement.lang, document.querySelector('h1').textContent]")
            pg.reload(wait_until="networkidle")
            after_reload = pg.evaluate("[document.documentElement.lang, document.querySelector('h1').textContent, localStorage.getItem('lang')]")
            ctx.close()
            assert after_nav[0] == "en", f"after navigation lang={after_nav}"
            assert after_reload[0] == "en" and after_reload[2] == "en", f"after reload {after_reload}"
            return {"after_navigation": after_nav, "after_reload": after_reload}
        record("T03", "AC-03 / FR-08", "EN choice survives navigation to another page and reload (localStorage)", t03)

        def t04():
            ctx, pg = new_ctx()
            goto(pg, "about.html", lang="kk")
            first = pg.evaluate("[document.documentElement.lang, localStorage.getItem('lang')]")
            goto(pg, "contact.html")                      # no ?lang this time
            second = pg.evaluate("document.documentElement.lang")
            goto(pg, "contact.html", lang="xx")           # unsupported value is ignored
            third = pg.evaluate("document.documentElement.lang")
            ctx.close()
            assert first == ["kk", "kk"], f"?lang=kk not applied/stored: {first}"
            assert second == "kk", f"stored kk not used: {second}"
            assert third == "kk", f"?lang=xx should be ignored, got {third}"
            return {"?lang=kk": first, "next page": second, "?lang=xx": third}
        record("T04", "FR-08", "?lang=kk is applied and stored; an unsupported ?lang is ignored", t04)

        # ------------------------------------------------------------------ AC-04
        def t04b():
            ctx, pg = new_ctx()
            goto(pg, "education.html")
            info = pg.evaluate("""() => ({
                text: document.querySelector('main').innerText,
                subjects: [...document.querySelectorAll('.subject-list li')].map(li => ({
                    title: li.querySelector('h3').textContent.trim(),
                    desc: li.querySelector('p').textContent.trim() })) })""")
            ctx.close()
            t = info["text"]
            for needle in ("KBTU", "Информационные системы", "Частная школа №125"):
                assert needle in t, f"missing {needle!r}"
            assert len(info["subjects"]) == 5, f"{len(info['subjects'])} subjects"
            assert all(s["desc"] for s in info["subjects"]), "empty description"
            grades = re.findall(r"\b(GPA|оценк\w*|балл\w*|grade\w*)\b|\b[A-F][+-]?\s*\(\d", t, re.I)
            assert not grades, f"grade-like text found: {grades}"
            return {"subjects": [s["title"] for s in info["subjects"]], "grade_terms_found": 0}
        record("T05", "AC-04 / FR-02 / FR-03", "Education: KBTU, major, school, 5 courses with descriptions, no grades", t04b)

        # ------------------------------------------------------------------ AC-05
        def t05():
            ctx, pg = new_ctx()
            goto(pg, "projects.html")
            links = pg.evaluate("""() => [...document.querySelectorAll('main a.btn')].map(a => ({
                href: a.href, target: a.target, rel: a.rel, label: a.getAttribute('aria-label') }))""")
            assert len(links) == 3, f"{len(links)} demo links"
            opened = []
            for i, l in enumerate(links):
                assert l["target"] == "_blank" and "noopener" in l["rel"] and "noreferrer" in l["rel"], f"bad link attrs {l}"
                with ctx.expect_page() as pop:
                    pg.locator("main a.btn").nth(i).click()
                popup = pop.value
                popup.wait_for_load_state("domcontentloaded")
                resp_ok = popup.url.startswith("https://")
                opened.append({"href": l["href"], "opened_url": popup.url, "title": popup.title()})
                popup.close()
                assert resp_ok, f"demo not on https: {popup.url}"
            team = pg.locator(".badge-team").inner_text()
            ctx.close()
            assert team == "Учебный командный проект (KBTU)", f"team badge {team!r}"
            return {"opened": opened, "team_badge": team}
        record("T06", "AC-05 / FR-04", "Each 'Demo' opens the project in a new tab over HTTPS; Cinema Web marked as team project", t05)

        # ------------------------------------------------------------------ AC-06
        def t06():
            ev = {}
            ctx, pg = new_ctx(375, 812, is_mobile=True, has_touch=True)
            for page_name in PAGES + ["404.html"]:
                goto(pg, page_name)
                sw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                assert sw[0] <= sw[1], f"{page_name}: horizontal scroll {sw}"
                ev[page_name] = f"scrollWidth {sw[0]} <= clientWidth {sw[1]}"
            goto(pg, "index.html")
            assert not pg.locator("#site-nav").is_visible(), "menu visible before opening"
            pg.click(".nav-toggle")
            visible = [pg.locator("#site-nav a").nth(i).is_visible() for i in range(5)]
            expanded = pg.get_attribute(".nav-toggle", "aria-expanded")
            pg.keyboard.press("Escape")
            closed = pg.get_attribute(".nav-toggle", "aria-expanded")
            focus = pg.evaluate("document.activeElement.className")
            # 320 px edge case
            pg.set_viewport_size({"width": 320, "height": 640})
            sw320 = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            ctx.close()
            assert all(visible) and expanded == "true", f"menu items visible={visible}, expanded={expanded}"
            assert closed == "false" and focus == "nav-toggle", f"Escape: expanded={closed}, focus={focus}"
            assert sw320[0] <= sw320[1], f"320px horizontal scroll {sw320}"
            ev.update({"menu_items_visible": visible, "escape_closes_and_returns_focus": True, "320px": sw320})
            return ev
        record("T07", "AC-06 / FR-09 / NFR-01", "375 px: burger shows all 5 items, Escape closes; no horizontal scroll on any page (375 and 320 px)", t06)

        # ------------------------------------------------------------------ AC-07
        def t07():
            ctx, pg = new_ctx()
            goto(pg, "contact.html")
            info = pg.evaluate("""() => ({
                links: [...document.querySelectorAll('main a[href^="http"]')].map(a => a.href),
                privacy: !!document.getElementById('privacy'),
                privacyItems: document.querySelectorAll('#privacy li').length,
                telMail: document.querySelectorAll('a[href^="tel:"],a[href^="mailto:"]').length,
                html: document.documentElement.outerHTML })""")
            ctx.close()
            assert any("github.com/Sanzhar872" in l for l in info["links"]), "no GitHub link"
            assert any("linkedin.com" in l for l in info["links"]), "no LinkedIn link"
            assert info["privacy"] and info["privacyItems"] >= 4, "privacy statement missing"
            assert info["telMail"] == 0, "tel:/mailto: link present"
            phone = re.findall(r"(\+7|8)[\s(-]*\d{3}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}", info["html"])
            assert not phone, f"phone-like number found {phone}"
            return {"links": info["links"], "privacy_items": info["privacyItems"], "phone_or_email": 0}
        record("T08", "AC-07 / FR-07 / NFR-04", "Contact: GitHub + LinkedIn + privacy statement; no phone, e-mail or address", t07)

        # ------------------------------------------------------------------ AC-08
        def t08():
            ctx, pg = new_ctx()
            goto(pg, "projects.html")
            pg.keyboard.press("Tab")
            skip = pg.evaluate("""() => { const a = document.activeElement, r = a.getBoundingClientRect(),
                cs = getComputedStyle(a); return { cls: a.className, top: r.top, outline: cs.outlineStyle,
                bg: cs.backgroundColor }; }""")
            pg.keyboard.press("Enter")
            after = pg.evaluate("document.activeElement.id")
            # Walk the WHOLE tab order from the top of a fresh page (header included)
            # and check that every focused element shows a focus indicator.
            goto(pg, "projects.html")
            missing, count = [], 0
            for _ in range(60):
                pg.keyboard.press("Tab")
                st = pg.evaluate("""() => { const a = document.activeElement;
                    if (a === document.body) return null;
                    const cs = getComputedStyle(a), after = getComputedStyle(a, '::after');
                    const ring = cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0;
                    const ringAfter = after.outlineStyle !== 'none' && parseFloat(after.outlineWidth) > 0;
                    return { tag: a.tagName, text: (a.textContent || '').trim().slice(0, 30), ok: ring || ringAfter }; }""")
                if st is None:
                    break
                count += 1
                if not st["ok"]:
                    missing.append(st)
            ctx.close()
            assert skip["cls"] == "skip-link" and skip["top"] >= 0, f"first Tab: {skip}"
            assert after == "main", f"skip link moved focus to {after!r}"
            assert not missing, f"no visible focus on {missing}"
            return {"first_tab": skip, "focus_after_enter": after, "focusable_checked": count, "without_focus_ring": 0}
        record("T09", "AC-08 / NFR-02", "First Tab = visible skip link -> main; every focusable element shows a focus ring", t08)

        # ------------------------------------------------------------------ FR-10 / 404
        def t09():
            ctx, pg = new_ctx()
            ev = {}
            for path in ("no-such-page", "a/b/c/deep-missing.html"):
                resp = goto(pg, path)
                info = pg.evaluate("""() => ({ h1: document.querySelector('h1')?.textContent,
                    styled: getComputedStyle(document.querySelector('.not-found-code') || document.body).color,
                    home: document.querySelector('main a')?.getAttribute('href') })""")
                ev[path] = {"status": resp.status, **info}
                assert resp.status == 404, f"/{path}: HTTP {resp.status}"
                assert info["h1"] == "Страница не найдена", f"/{path}: h1 {info['h1']!r}"
                assert info["styled"] not in ("rgb(0, 0, 0)",), f"/{path}: stylesheet not applied"
                assert info["home"] == "/index.html", f"/{path}: home link {info['home']}"
            ctx.close()
            return ev
        record("T10", "FR-10 / NFR-05", "Unknown URLs (flat and nested) return HTTP 404 with the styled custom page", t09)

        # ------------------------------------------------------------------ NFR-05 HTTPS
        def t10():
            ctx = browser.new_context()
            pg = ctx.new_page()
            chain = []
            pg.on("response", lambda r: chain.append(f"{r.status} {r.url}") if r.request.resource_type == "document" else None)
            try:
                pg.goto(f"http://{HOST}/about.html", wait_until="networkidle", timeout=45000)
                final = pg.url
            except Exception as e:
                final = f"ERROR {type(e).__name__}: {str(e).splitlines()[0]}"
            ctx.close()
            assert final.startswith("https://"), f"http:// did not end on https://. final={final}; chain={chain}"
            return {"final_url": final, "document_responses": chain}
        record("T11", "NFR-05", "http:// request ends on https://", t10)

        # ------------------------------------------------------------------ NFR-05 headers
        def t11():
            ctx, pg = new_ctx()
            resp = goto(pg, "index.html")
            h = resp.all_headers()
            ctx.close()
            want = {
                "x-content-type-options": "nosniff",
                "x-frame-options": "DENY",
                "referrer-policy": "strict-origin-when-cross-origin",
                "content-security-policy": "default-src 'self'",
            }
            got = {k: h.get(k) for k in want}
            got["content-type"] = h.get("content-type")
            missing = [k for k, v in want.items() if not (h.get(k) and v.lower() in h.get(k).lower())]
            assert not missing, f"missing/incorrect headers: {missing}; received: {got}"
            return got
        record("T12", "NFR-05", "Security headers present on the live site (nosniff, X-Frame-Options, Referrer-Policy, CSP)", t11)

        # ------------------------------------------------------------------ UTF-8 / Kazakh
        def t12():
            ctx, pg = new_ctx()
            text, charset = "", None
            for page_name in PAGES:
                goto(pg, page_name, lang="kk")
                text += pg.evaluate("document.body.innerText")
                charset = pg.evaluate("document.characterSet")
            dict_text = pg.evaluate("Object.values(window.I18N.kk).join(' ')")
            ctx.close()
            src_letters = sorted({c for c in (ROOT / 'assets/js/i18n/kk.js').read_text(encoding='utf-8').lower() if c in KAZAKH_LETTERS})
            live_letters = sorted({c for c in dict_text.lower() if c in KAZAKH_LETTERS})
            rendered = sorted({c for c in text.lower() if c in KAZAKH_LETTERS})
            assert charset == "UTF-8", f"characterSet {charset}"
            assert "�" not in text and "Ã" not in text, "mojibake / replacement characters in rendered text"
            assert live_letters == src_letters, f"letters differ: source {src_letters}, live {live_letters}"
            assert set(rendered) == set(src_letters), f"rendered {rendered} vs source {src_letters}"
            return {"characterSet": charset, "kazakh_letters_in_source": "".join(src_letters),
                    "rendered_on_live_site": "".join(rendered),
                    "not_used_in_texts": "".join(sorted(set(KAZAKH_LETTERS) - set(src_letters)))}
        record("T13", "NFR / UTF-8", "Kazakh letters render correctly on the hosting (UTF-8, no mojibake)", t12)

        # ------------------------------------------------------------------ links
        def t13():
            ctx, pg = new_ctx()
            ext_bad, internal = [], set()
            for page_name in PAGES + ["404.html"]:
                goto(pg, page_name)
                data = pg.evaluate("""() => [...document.querySelectorAll('a[href]')].map(a => ({
                    href: a.getAttribute('href'), abs: a.href, target: a.target, rel: a.rel }))""")
                for a in data:
                    if a["abs"].startswith("http") and HOST not in a["abs"]:
                        if a["target"] != "_blank" or "noopener" not in a["rel"] or "noreferrer" not in a["rel"]:
                            ext_bad.append((page_name, a["href"]))
                    elif HOST in a["abs"]:
                        internal.add(a["abs"].split("#")[0])
            broken = {}
            for url in sorted(internal):
                r = pg.request.get(url)
                if r.status != 200:
                    broken[url] = r.status
            ctx.close()
            assert not ext_bad, f"external links without target/rel: {ext_bad}"
            assert not broken, f"broken internal links: {broken}"
            return {"internal_links_checked": len(internal), "broken": 0, "external_links_ok": True}
        record("T14", "NFR-05 / FR-09", "All external links use target=_blank + rel=noopener noreferrer; no broken internal links", t13)

        # ------------------------------------------------------------------ axe
        def t14():
            axe = os.environ.get("AXE_JS")
            if not axe or not pathlib.Path(axe).exists():
                return ("SKIPPED", "AXE_JS not set")
            # bypass_csp: our CSP (script-src 'self') correctly blocks the injected axe script;
            # the test browser is allowed to ignore it, the site's CSP is unchanged.
            ctx, pg = new_ctx(bypass_csp=True)
            summary, all_viol = {}, []
            for page_name in PAGES + ["404.html"]:
                for lang in LANGS:
                    goto(pg, page_name, lang=lang)
                    pg.add_script_tag(path=axe)
                    res = pg.evaluate("""async () => { const r = await axe.run(document,
                        { runOnly: { type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','best-practice'] } });
                        return r.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length,
                                                         target: v.nodes.slice(0,3).map(n => n.target.join(' ')) })); }""")
                    summary[f"{page_name}?lang={lang}"] = len(res)
                    all_viol += [dict(v, page=f"{page_name}?lang={lang}") for v in res]
            ctx.close()
            assert not all_viol, f"{len(all_viol)} violations: {all_viol}"
            return {"pages_x_languages": len(summary), "violations": 0}
        record("T15", "NFR-02", "axe-core (WCAG 2.1 A/AA + best practices): 0 violations on 6 pages x 3 languages", t14)

        # ------------------------------------------------------------------ dark theme contrast via axe
        def t15():
            axe = os.environ.get("AXE_JS")
            if not axe or not pathlib.Path(axe).exists():
                return ("SKIPPED", "AXE_JS not set")
            ctx, pg = new_ctx(color_scheme="dark", bypass_csp=True)
            viol = {}
            for page_name in PAGES:
                goto(pg, page_name)
                pg.add_script_tag(path=axe)
                res = pg.evaluate("""async () => (await axe.run(document, { runOnly: ['color-contrast'] }))
                                     .violations.map(v => v.nodes.map(n => n.target.join(' '))).flat()""")
                if res:
                    viol[page_name] = res
            ctx.close()
            assert not viol, f"dark theme contrast violations: {viol}"
            return {"pages": len(PAGES), "contrast_violations": 0}
        record("T16", "NFR-02", "Dark theme (prefers-color-scheme: dark): no WCAG AA colour-contrast violations", t15)

        # ------------------------------------------------------------------ weight / privacy
        def t16():
            ctx = browser.new_context()
            pg = ctx.new_page()
            pg.goto(BASE + "/", wait_until="networkidle")
            sizes = {}
            pg.on("response", lambda r: sizes.__setitem__(r.url, len(r.body())) if r.ok and r.request.method == "GET" else None)
            pg.goto(BASE + "/projects.html", wait_until="networkidle")
            pg.goto(BASE + "/index.html", wait_until="networkidle")
            ls_keys = pg.evaluate("Object.keys(localStorage)")
            pg.click("button[data-lang='en']")
            ls_after = pg.evaluate("Object.keys(localStorage)")
            cookies = [c["name"] for c in ctx.cookies()]
            third_party = sorted({re.sub(r'^https?://([^/]+).*', r'\1', u) for u in sizes if HOST not in u})
            ctx.close()
            index_total = sum(v for u, v in sizes.items() if HOST in u and "projects" not in u)
            assert index_total < 500 * 1024, f"home page weight {index_total} bytes"
            assert not third_party, f"third-party requests: {third_party}"
            assert set(ls_after) <= {"lang"}, f"localStorage keys {ls_after}"
            assert set(cookies) <= {"__test"}, f"cookies {cookies}"
            return {"home_page_bytes_uncompressed": index_total, "third_party_requests": 0,
                    "localStorage_keys": ls_after, "cookies": cookies,
                    "note": "__test is set by the InfinityFree bot check, not by the site (disclosed in privacy statement)"}
        record("T17", "NFR-03 / NFR-04", "Home page < 500 KB, no third-party requests, only 'lang' in localStorage, no site cookies", t16)

        # ------------------------------------------------------------------ Lighthouse
        def t17():
            lh = os.environ.get("LIGHTHOUSE")
            if not lh:
                return ("SKIPPED", "LIGHTHOUSE not set")
            out = RESULTS / "lighthouse-home.json"
            ev = {}
            for preset, fname in (("mobile", "lighthouse-home-mobile.json"), ("desktop", "lighthouse-home-desktop.json")):
                out = RESULTS / fname
                cmd = [lh, f"{BASE}/index.html", "--quiet", "--output=json", f"--output-path={out}",
                       f"--chrome-path={chromium_path}", "--chrome-flags=--headless=new",
                       "--only-categories=performance,accessibility,best-practices,seo"]
                if preset == "desktop":
                    cmd.append("--preset=desktop")
                proc = subprocess.run(cmd, capture_output=True, text=True, shell=os.name == "nt", timeout=300)
                assert out.exists(), f"lighthouse {preset} failed: {proc.stderr[-500:]}"
                rep = json.loads(out.read_text(encoding="utf-8"))
                scores = {k: round(v["score"] * 100) if v["score"] is not None else None
                          for k, v in rep["categories"].items()}
                ev[preset] = {"final_url": rep.get("finalDisplayedUrl") or rep.get("finalUrl"), **scores,
                              "LCP_ms": round(rep["audits"]["largest-contentful-paint"]["numericValue"]),
                              "CLS": round(rep["audits"]["cumulative-layout-shift"]["numericValue"], 3)}
            for preset, s in ev.items():
                for cat in ("performance", "accessibility", "best-practices", "seo"):
                    assert s[cat] is not None and s[cat] >= 90, f"{preset} {cat} {s[cat]} < 90: {ev}"
            return ev
        record("T18", "NFR-03 / NFR-02", "Lighthouse on the live home page: all four categories >= 90 (mobile and desktop)", t17)

        # ------------------------------------------------------------------ NFR-05 deny rules
        def t19():
            ctx, pg = new_ctx()
            probes = ["README.md", "AGENTS.md", "tools/check-i18n.js", "tests/e2e.py", "docs/worklog.md",
                      ".gitignore", ".git/config", ".claude/launch.json", "tsis1-site.zip"]
            # InfinityFree does not pass Apache's 403 through: it answers 302 -> its own
            # errors.infinityfree.net/errors/403/ page, and its proxy resets connections for
            # /.git/ paths before they reach Apache. All three mean "file not served".
            got, leaked = {}, {}
            for path in probes:
                try:
                    r = pg.request.get(f"{BASE}/{path}", max_redirects=0)
                    loc = r.headers.get("location", "")
                    if r.status == 403:
                        got[path] = "403"
                    elif r.status in (301, 302) and "/errors/403" in loc:
                        got[path] = f"{r.status} -> {loc}"
                    else:
                        leaked[path] = f"{r.status} {loc}".strip()
                except Exception as e:
                    msg = str(e).splitlines()[0]
                    if "ECONNRESET" in msg or "socket hang up" in msg:
                        got[path] = "connection reset by hosting proxy"
                    else:
                        raise
            public = {path: pg.request.get(f"{BASE}/{path}").status for path in ("assets/css/style.css", "assets/js/i18n/kk.js")}
            ctx.close()
            assert not leaked, f"served instead of denied: {leaked}"
            assert all(v == 200 for v in public.values()), f"public assets blocked: {public}"
            return {"denied": got, "public_200": public}
        record("T19", "NFR-05 / NFR-04", "Repository/dev files are denied (403) even if uploaded by mistake; site assets stay public", t19)

        browser.close()

    finished = datetime.datetime.now().isoformat(timespec="seconds")
    summary = {s: sum(r["status"] == s for r in results) for s in ("PASS", "FAIL", "SKIPPED")}
    payload = {"base_url": BASE, "started": started, "finished": finished, "summary": summary, "results": results}
    (RESULTS / "e2e-results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [f"# E2E results — {BASE}", "", f"Run: {started} → {finished}  ", f"Summary: {summary}", "",
             "| ID | Requirement | Test | Result |", "|---|---|---|---|"]
    lines += [f"| {r['id']} | {r['ref']} | {r['title']} | **{r['status']}** |" for r in results]
    (RESULTS / "e2e-results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nSummary:", summary)
    sys.exit(1 if summary["FAIL"] else 0)


if __name__ == "__main__":
    main()
