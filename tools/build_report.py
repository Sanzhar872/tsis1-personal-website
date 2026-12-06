"""Build docs/01_Report.docx — TSIS #01 final report (English).

Usage:  python tools/build_report.py
Needs:  pip install python-docx
Reads:  tests/results/e2e-results-run3-final.json (+ run1/run2), docs/review/agentic-review.json,
        docs/diagrams/*.png, docs/screenshots/*.jpg, docs/hosting/img/*, docs/initial-prompt.md
Facts only: anything not verified is marked [ЗАПОЛНИТЬ: ...] for the author.
"""
import json
import pathlib
import re
import struct
import subprocess

from docx import Document
from docx.enum.section import WD_ORIENT  # noqa: F401  (kept for future landscape pages)
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
RES = ROOT / "tests" / "results"
URL = "https://sanzhar-saparkhan.infinityfree.io"
REPO = "https://github.com/Sanzhar872/tsis1-personal-website"
FILL = "[ЗАПОЛНИТЬ: {}]"

final = json.loads((RES / "e2e-results-final.json").read_text(encoding="utf-8"))
run3 = json.loads((RES / "e2e-results-run3-final.json").read_text(encoding="utf-8"))
run4 = json.loads((RES / "e2e-results-run4.json").read_text(encoding="utf-8"))
run5 = json.loads((RES / "e2e-results-run5.json").read_text(encoding="utf-8"))
run1 = json.loads((RES / "e2e-results-run1.json").read_text(encoding="utf-8"))
run2 = json.loads((RES / "e2e-results-run2.json").read_text(encoding="utf-8"))
review = json.loads((DOCS / "review" / "agentic-review.json").read_text(encoding="utf-8"))
T = {r["id"]: r for r in final["results"]}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.strip()


TAG = "v1.1"
TAG_COMMIT = git("rev-list", "-n", "1", TAG) or FILL.format("tag v1.0 commit")
TAG_SHORT = TAG_COMMIT[:7]
SITE_COMMIT = git("log", "-1", "--format=%h", TAG, "--", "*.html", ".htaccess", "assets")  # last commit that changed deployed files
HOSTING_USER_RE = r"if0_\d+"  # hosting username pattern: removed from the report at the author's request

doc = Document()

# ---------------------------------------------------------------- styles
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
for s in ("Heading 1", "Heading 2", "Heading 3"):
    doc.styles[s].font.color.rgb = RGBColor(0x15, 0x4A, 0x9F)
for sec in doc.sections:
    sec.left_margin = sec.right_margin = Cm(2)
    sec.top_margin = sec.bottom_margin = Cm(1.8)

fig_no = [0]
tab_no = [0]


def H(text, level=1):
    return doc.add_heading(text, level)


def P(text="", bold=False, italic=False, size=None, align=None, style=None):
    p = doc.add_paragraph(style=style)
    _runs(p, text, bold, italic, size)
    if align:
        p.alignment = align
    return p


def _runs(p, text, bold=False, italic=False, size=None):
    """Simple **bold** support inside a string."""
    parts = text.split("**")
    for i, part in enumerate(parts):
        if not part:
            continue
        r = p.add_run(part)
        r.bold = bold or (i % 2 == 1)
        r.italic = italic
        if size:
            r.font.size = Pt(size)
        if "[ЗАПОЛНИТЬ" in part:
            r.font.highlight_color = 7  # yellow


def B(items, style="List Bullet"):
    for it in items:
        p = doc.add_paragraph(style=style)
        _runs(p, it)


def code(text, size=8):
    for line in text.splitlines() or [""]:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        r = p.add_run(line if line else " ")
        r.font.name = "Consolas"
        r.font.size = Pt(size)


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), hex_fill)
    tcPr.append(sh)


def table(header, rows, widths=None, caption=None, size=9):
    if caption:
        tab_no[0] += 1
        cp = P(f"Table {tab_no[0]}. {caption}", bold=True, size=9)
        cp.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        _runs(c.paragraphs[0], h, bold=True, size=size)
        shade(c, "DCE6F5")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            txt = str(v)
            _runs(cells[i].paragraphs[0], txt, size=size)
            if txt in ("PASS",):
                shade(cells[i], "D8F0DC")
            elif txt in ("FAIL",):
                shade(cells[i], "F8D7DA")
            elif "[ЗАПОЛНИТЬ" in txt:
                shade(cells[i], "FFF3C4")
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def img_size(path):
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    i = 2
    while i < len(data):
        m = data[i + 1]
        ln = struct.unpack(">H", data[i + 2:i + 4])[0]
        if m in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        i += 2 + ln
    return 1, 1


def fit(path, max_w_cm, max_h_cm):
    w, h = img_size(path)
    if (h / w) * max_w_cm > max_h_cm:
        return dict(height=Cm(max_h_cm))
    return dict(width=Cm(max_w_cm))


def figure(path, caption, max_w=16.5, max_h=21):
    path = pathlib.Path(path)
    fig_no[0] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), **fit(path, max_w, max_h))
    p.paragraph_format.keep_with_next = True
    c = P(f"Figure {fig_no[0]}. {caption}", italic=True, size=9, align=WD_ALIGN_PARAGRAPH.CENTER)
    return c


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ================================================================== TITLE
for _ in range(5):
    doc.add_paragraph()
P("Software Engineering — TSIS #01", bold=True, size=24, align=WD_ALIGN_PARAGRAPH.CENTER)
P("Personal Website: Requirements, Design, AI-Assisted Implementation, Testing and Deployment",
  size=13, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
P("Student: Sanzhar Saparkhan", size=13, align=WD_ALIGN_PARAGRAPH.CENTER)
P("Kazakh-British Technical University (KBTU)", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
P("School of Information Technology and Engineering — Information Systems", size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
P("Instructor: Zhomart U. Aldamuratov", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
P("AI platform: Claude Code (Claude Opus 5.5, model ID claude-opus-5-5), desktop app", size=11,
  align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
P(f"Live site: {URL}", size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
P(f"Repository: {REPO} (tag {TAG}, commit {TAG_SHORT})", size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
P("Almaty, December 2026", size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
page_break()

# ================================================================== CONTENTS
H("Contents", 1)
for line in [
    "T1. Requirements and planning",
    "T2. Content, privacy and risk",
    "T3. Design and architecture",
    "T4. Implementation with Claude Code",
    "T5. Multilingual support",
    "T6. Testing, defects and security",
    "T7. AI workflow, context engineering and agentic review",
    "T8. Deployment",
    "Reflection",
    "Appendix A. Screenshots of the live site (6 pages × 3 languages × 2 widths)",
    "Appendix B. First prompt (docs/initial-prompt.md)",
]:
    P(line)
P("Placeholders that must be completed by the author are highlighted in yellow and start with [ЗАПОЛНИТЬ.",
  italic=True, size=9)
page_break()

# ================================================================== T1
H("T1. Requirements and planning", 1)
H("1.1 Audience and goals", 2)
table(["Audience", "What they need", "Goal of the site"], [
    ["Recruiters / employers", "Understand in ~10 s who the author is; see real, working projects",
     "Present name, university, one-line intro and live demos on the first screen"],
    ["Teacher (course assessment)", "Education, courses, requirements traceability",
     "Education page with KBTU, major, school and 5 courses (no grades)"],
    ["Kazakh-, Russian- and English-speaking visitors", "Read everything in their language",
     "Full kk / ru / en versions with a persistent switcher"],
    ["Mobile and keyboard users", "Usable layout from 320 px, keyboard navigation",
     "Mobile-first layout, burger menu, skip link, visible focus"],
], widths=[4, 6, 7], caption="Target audience and goals")
H("1.2 Scope, constraints and exclusions", 2)
B([
    "**In scope:** a static 6-page personal website (Home, Education, Projects & experience, About, Contact with privacy statement, 404) in Kazakh, Russian and English.",
    "**Constraints:** free InfinityFree hosting (Apache + PHP, no Node.js, no build step, upload via File Manager); plain HTML5 + CSS3 + vanilla JS; no frameworks, npm or CDNs; must also open from file:// (therefore no fetch() for translations); no authentication, database or forms.",
    "**Privacy constraints:** no phone, address, student ID, grades, documents or business finances.",
    "**Exclusions:** no contact form, no blog, no analytics or cookies set by the site, no awards section (the author has none to list — replaced by “What I’m proud of”), no grades.",
])
H("1.3 Risks (planning stage)", 2)
table(["Risk", "Likelihood", "Impact", "Mitigation"], [
    ["AI invents biography facts", "Medium", "High", "Strict fact list in the prompt; clarifying questions; AGENTS.md rule “do not invent facts”"],
    ["Inaccurate Kazakh translation", "Medium", "Medium", "List of uncertain phrases for the author; checked by the author (native Kazakh speaker): translations are accurate"],
    ["Free hosting limitations (bot check, DNS, header support)", "High", "Medium", "Test on the live site with a real browser (Playwright); hosts-file workaround documented in T8"],
    ["Oversharing personal data", "Low", "High", "Public/private/omitted table (T2), automated test T08"],
    ["Accessibility regressions", "Medium", "Medium", "axe-core + Lighthouse in the E2E suite (T15, T16, T18)"],
], widths=[4.5, 2, 2, 8.5], caption="Risk register")

H("1.4 Functional requirements", 2)
table(["ID", "Requirement", "Status"], [
    ["FR-01", "Home page with introduction and language switcher", "Done — T01, T02"],
    ["FR-02", "Education page: KBTU, major, school", "Done — T05"],
    ["FR-03", "List of completed courses with descriptions", "Done — T05"],
    ["FR-04", "Projects page with cards and demo links", "Done — T06"],
    ["FR-05", "Work experience block (auto parts yard)", "Done — projects.html, screenshot Appendix A"],
    ["FR-06", "Interests, languages and extracurricular activities page", "Done — about.html"],
    ["FR-07", "Contact page with professional links and privacy statement", "Done — T08"],
    ["FR-08", "kk / ru / en switching on every page, choice saved", "Done — T02, T03, T04"],
    ["FR-09", "Navigation between all pages + mobile menu", "Done — T07, T14"],
    ["FR-10", "404 page", "Done — T10"],
], widths=[1.6, 10, 5.4], caption="Functional requirements")
H("1.5 Non-functional requirements", 2)
table(["ID", "Requirement", "Status / evidence"], [
    ["NFR-01", "Responsive 320–1920 px, mobile-first", "Done — T07 (375 and 320 px, 6 pages), screenshots 1440/375"],
    ["NFR-02", "Accessibility: semantics, one h1, alt, visible focus, skip link, WCAG AA contrast, keyboard", "Done — T09, T15 (axe 0 violations), T16 (dark theme), Lighthouse Accessibility 100"],
    ["NFR-03", "Performance: < 500 KB, Lighthouse Performance ≥ 90", f"Done — T17 ({T['T17']['evidence']['home_page_bytes_uncompressed']:,} B), T18 (mobile {T['T18']['evidence']['mobile']['performance']}, desktop {T['T18']['evidence']['desktop']['performance']})"],
    ["NFR-04", "Privacy: no identifiers, grades, business finances", "Done — T08, T17; T2 table"],
    ["NFR-05", "Security: no secrets, no inline handlers, HTTPS redirect, ErrorDocument 404, headers", "Done — T10, T11, T12, T14"],
    ["NFR-06", "Maintainability: i18n dictionaries, CSS variables, structure, English comments", "Done — tools/check-i18n.js (146 keys, 0 errors), AGENTS.md"],
    ["NFR-07", "Latest Chrome, Firefox, Safari, Edge", "Automated tests: Chromium. Manual check by the author: Safari (mobile) and Edge — everything works. Firefox: not checked"],
], widths=[1.6, 7.4, 8], caption="Non-functional requirements")
H("1.6 User stories and acceptance criteria", 2)
table(["US", "User story", "Acceptance criterion"], [
    ["US-01", "As a recruiter I want to understand who this is in 10 s", "AC-01: name, university and one sentence visible without scrolling"],
    ["US-02", "As a Kazakh-speaking visitor I want to read the site in Kazakh", "AC-02: KZ switches all text, title and lang; same page"],
    ["US-03", "As a visitor I want the language to persist", "AC-03: EN stays after navigation or reload"],
    ["US-04", "As a teacher I want to see education and courses", "AC-04: KBTU, major, school, 5 courses with descriptions, no grades"],
    ["US-05", "As an employer I want to see projects live", "AC-05: Demo opens the project in a new tab over HTTPS"],
    ["US-06", "As a mobile user I want to use the site on a phone", "AC-06: at 375 px menu items reachable, no horizontal scroll"],
    ["US-07", "As a visitor I want to contact the author without extra personal data", "AC-07: GitHub, LinkedIn, privacy statement; no phone or address"],
    ["US-08", "As a keyboard user I want to use the site without a mouse", "AC-08: focus always visible; skip link leads to main content"],
], widths=[1.6, 7.4, 8], caption="User stories and acceptance criteria")
H("1.7 Prioritised backlog and iterations", 2)
P("There were **no checkpoints with the instructor** during this project. The two iterations below are based on the "
  "author’s own self-review and the corrections recorded in docs/worklog.md and the git history.")
table(["#", "Backlog item", "Priority (MoSCoW)", "Iteration", "Commit(s)"], [
    ["1", "Base layout, navigation, mobile menu, skip link", "Must", "1", "b9a02d6"],
    ["2", "i18n engine + kk/ru/en dictionaries + check-i18n tool", "Must", "1", "011cd76"],
    ["3", "Education, Projects, About, Contact pages", "Must", "1", "3727781"],
    ["4", "404 page, .htaccess (HTTPS, headers, ErrorDocument)", "Must", "1", "db775ef"],
    ["5", "README, AGENTS.md, LICENSE, worklog", "Should", "1", "41ba3a2"],
    ["6", "Real profile photo instead of initials placeholder", "Should", "2", "297a402"],
    ["7", "Content corrections (Cinema Web label, Web Development course, skills)", "Must", "2", "9fa56f9, 9882682"],
    ["8", "Clickable university/school cards (stretched link)", "Could", "2", "ad4ee6c"],
    ["9", "Consistent Kazakh wording; remove redundant home link", "Could", "2", "45a99fb, aaf545b"],
    ["10", "Deployment to InfinityFree", "Must", "2", "(manual, see T8)"],
    ["11", "E2E tests, screenshots, accessibility fixes found by axe", "Must", "2", "91e2a3e, 0e47d78 (tag v1.0)"],
    ["12", "Agentic-review fixes R-01, R-04…R-09 (cookie wording, headings, deny rules, CSS, layout check, Cinema Web stack)", "Should", "2", "bfff8ab, " + SITE_COMMIT],
], widths=[0.7, 7, 2.6, 1.7, 5], caption="Prioritised backlog")
B([
    "**Iteration 1 (06.12.2026, 04:06–04:23)** — build the whole site from the specification; self-check in a browser (language switching, 375/320 px, menu, skip link, dark theme, check-i18n). Self-review found 4 issues before the first browser run (subject names not translated, Tab order in the mobile header, language-button names, no-js menu flash) — see T4.",
    "**Iteration 2 (06.12.2026, 05:07–07:16)** — author’s review of the content in the chat (photo, Cinema Web label, Web Development description, skills, clickable cards, Kazakh wording, removed link), deployment by the author, automated testing on the live site, two accessibility defects fixed and re-deployed (v1.0, 18/18 PASS), agentic code review and its fixes re-deployed as v1.1 (final run {}).".format(f"{final['summary']['PASS']}/{len(final['results'])} PASS"),
])
page_break()

# ================================================================== T2
H("T2. Content, privacy and risk", 1)
H("2.1 Content inventory", 2)
table(["Content item", "Page", "kk", "ru", "en", "Source"], [
    ["Name, KBTU, major, city", "index, education", "✓", "✓", "✓", "Specification (docs/initial-prompt.md)"],
    ["One-sentence intro", "index", "✓", "✓", "✓", "Written by Claude from spec facts; approved by author"],
    ["“What I’m proud of” (sales estimate, 3D Hall)", "index", "✓", "✓", "✓", "Specification"],
    ["Plans (business, master’s in Europe)", "index", "✓", "✓", "✓", "Specification"],
    ["University card + link kbtu.edu.kz", "education", "✓", "✓", "✓", "Spec + author in chat (URL)"],
    ["School No. 125 card + link", "education", "✓", "✓", "✓", "Spec + author in chat (URL)"],
    ["5 course names + one-line descriptions", "education", "✓", "✓", "✓", "Names: spec; descriptions: generic, written by Claude; Web Development corrected by author (Angular, Django)"],
    ["3 project cards (role, stack, demo)", "projects", "✓", "✓", "✓", "Spec; stack from the author’s public GitHub repos (author’s decision) and, for Cinema Web, from the team repository supplied by the author; Cinema Web label from the author"],
    ["Work experience (auto parts yard)", "projects", "✓", "✓", "✓", "Specification (growth worded as estimate, shipment mentioned)"],
    ["Interests, languages", "about", "✓", "✓", "✓", "Specification"],
    ["Skills", "about", "✓", "✓", "✓", "Derived from GitHub repos + Angular/Django added by author"],
    ["Extracurricular activities", "about", "✓", "✓", "✓", "Author’s decision: personal projects + online sales work"],
    ["GitHub, LinkedIn", "contact, footer", "✓", "✓", "✓", "Specification"],
    ["Privacy statement (5 points)", "contact", "✓", "✓", "✓", "Spec + hosting cookie disclosure added by Claude"],
    ["Profile photo", "index", "alt ✓", "alt ✓", "alt ✓", "Author’s own photo (assets/img/Sanzhik.jpg)"],
], widths=[4.2, 2.2, 0.8, 0.8, 0.8, 8.2], caption="Content inventory (146 translation keys per language)", size=8.5)
H("2.2 Public / private / omitted", 2)
table(["Information", "Decision", "Reason"], [
    ["Name, university, major, city", "Public", "Core identity for recruiters and the teacher"],
    ["Photo", "Public", "Author’s decision (added in iteration 2)"],
    ["GitHub, LinkedIn", "Public", "Only professional contact channels"],
    ["Projects and demo links", "Public", "Purpose of the portfolio"],
    ["Sales growth of the business", "Public as an approximate estimate", "No exact numbers; new shipment of parts mentioned"],
    ["Phone, home address, e-mail", "Omitted", "Spec: not published (verified by test T08)"],
    ["Student ID, grades, documents", "Omitted", "Spec: not published (T05 checks for grade-like text)"],
    ["Revenue / financial data of the business", "Omitted", "Spec: not published"],
    ["Hosting account password", "Private", "Redacted in the author’s screenshots; never in the repository"],
    ["Hosting account username", "Removed", "Author’s decision: removed from the report text and redacted in the screenshot"],
], widths=[5, 4, 8], caption="Public, private and omitted information")
H("2.3 Risk assessment", 2)
table(["Risk", "Assessment and mitigation"], [
    ["Oversharing", "Only professional channels; no phone/address/e-mail (automated check). The photo and full name are public by the author’s choice. The repository is public — it contains the photo, the worklog and the original prompt; no secrets (checked)."],
    ["Copyright", "All code written for this project (MIT). Photo belongs to the author. No third-party images, icons or fonts (system fonts, CSS/SVG icons). Course names are factual titles. Screenshots of InfinityFree panels are used for documentation."],
    ["False or inflated claims", "Sales growth is explicitly an estimate (“по моей оценке”, “~50–80%”) and mentions the new shipment. Course descriptions were compared with the syllabi by the author (a brief check): the text covers the syllabus content. Stack and skills come from the author’s public repositories and the team repository of Cinema Web."],
    ["Bias of generated text", "Self-presentation text was drafted by an AI and may sound more promotional or more fluent than the author’s own voice; Kazakh text may contain unnatural phrasing (list in T5). The author reviewed and corrected content in iteration 2."],
    ["Account security", "InfinityFree login via the author’s GitHub (OAuth) performed by the author himself; Claude never typed credentials. Hosting password generated by InfinityFree and redacted in screenshots. hosts-file change is local, temporary and documented. No API keys or tokens in the repo."],
], widths=[3.5, 13.5], caption="Risk assessment")
H("2.4 Contact method", 2)
P("Visitors contact the author through GitHub and LinkedIn only. There is no contact form: it would require a server-side "
  "mail script, spam protection and personal-data handling, which contradicts the “no forms, no data collection” constraint.")
page_break()

# ================================================================== T3
H("T3. Design and architecture", 1)
H("3.1 Sitemap", 2)
figure(DOCS / "diagrams/01-sitemap.png", "Sitemap (docs/diagrams/01-sitemap.mmd)")
H("3.2 Wireframes", 2)
figure(DOCS / "diagrams/05-wireframe-desktop.png", "Wireframe — home page, desktop (docs/diagrams/05-wireframe-desktop.mmd)", max_w=13)
figure(DOCS / "diagrams/06-wireframe-mobile.png", "Wireframe — home page, mobile 375 px (docs/diagrams/06-wireframe-mobile.mmd)", max_w=8, max_h=15)
H("3.3 UML", 2)
figure(DOCS / "diagrams/02-use-case.png", "Use-case view (actors and AC-01…AC-08)", max_w=11, max_h=19)
figure(DOCS / "diagrams/03-sequence-language-switch.png", "Sequence diagram — language switch")
figure(DOCS / "diagrams/04-components.png", "Component diagram", max_w=11, max_h=21)
H("3.4 Architecture", 2)
B([
    "Static multi-page site: six HTML files served by Apache on InfinityFree. No server code, no database, no build step.",
    "Shared header and footer are copied into every page (no templating). Consistency is enforced by tools/check-i18n.js, which validates every data-i18n key used in HTML.",
    "assets/css/style.css — all colours, spacing and fonts are CSS custom properties in :root; dark theme via prefers-color-scheme; animations disabled by prefers-reduced-motion.",
    "assets/js/main.js — burger menu (aria-expanded, Escape, focus return) and IntersectionObserver scroll reveal; loaded synchronously in <head> so the no-js → js class swap happens before first paint.",
    "assets/js/i18n.js + assets/js/i18n/{kk,ru,en}.js — language engine and dictionaries (146 keys each).",
    ".htaccess — HTTPS redirect (proxy-aware), ErrorDocument 404, security headers incl. strict CSP, caching, compression, deny rules for repository/dev files.",
])
H("3.5 Language switching mechanism", 2)
B([
    "Every translatable element carries data-i18n=\"key\" (text, set via textContent — never innerHTML) or data-i18n-attr=\"attr:key;…\" (aria-label, title, alt, meta content). The Russian text inside the HTML is the no-JS fallback.",
    "Initial language: ?lang= → localStorage['lang'] → default ru. A valid ?lang is stored; an unsupported value is ignored (test T04).",
    "On switch: <html lang>, <title>, meta description, all texts and attributes, aria-pressed of KZ/RU/EN are updated; an i18n:change event lets main.js re-label the burger.",
    "If localStorage is blocked, the language is carried through ?lang= in internal links. All storage access is wrapped in try/catch.",
])
H("3.6 Data storage", 2)
P("The only stored data is localStorage['lang'] (kk/ru/en) in the visitor’s browser. No cookies are set by the site "
  "(InfinityFree’s bot check sets its own __test cookie — disclosed in the privacy statement; verified by test T17).")
H("3.7 Design decisions and trade-offs", 2)
table(["Decision", "Alternatives", "Trade-off / why"], [
    ["Dictionaries as JS files registering window.I18N", "JSON + fetch(); separate HTML per language",
     "Works from file:// and without a server; instant switch without reload. Cost: all three dictionaries (~40 KB) load on every page."],
    ["Duplicate header/footer in 6 pages", "PHP include / SSI; a static-site generator",
     "No build step and works locally from disk. Cost: duplication — mitigated by check-i18n validating keys/fallbacks and an AGENTS.md rule."],
    ["Strict CSP (script-src 'self', style-src 'self', no unsafe-inline)", "Allow inline scripts/styles",
     "Strong XSS protection; forced all JS/CSS into files. Side-effect: the axe test harness needed bypass_csp (T15)."],
    ["404 with root-absolute paths (/assets/…)", "Relative paths like other pages",
     "Works at any URL depth (verified /a/b/c/… in T10). Cost: 404.html has no styles when opened from file://."],
    ["Stretched link for university/school cards", "Wrap the whole card in <a>",
     "Short accessible link name and valid semantics. Cost: text inside the card cannot be selected with the mouse."],
], widths=[4.5, 4, 8.5], caption="Design decisions")
H("3.8 Licences", 2)
table(["Item", "Licence"], [
    ["Project code", "MIT (LICENSE)"],
    ["Fonts", "System fonts of the visitor’s OS — not distributed by the site"],
    ["Icons / favicon", "Drawn in CSS/SVG for this project (MIT)"],
    ["Photo", "Author’s own photo, all rights reserved"],
    ["Dev-only tools (not deployed)", "Playwright (Apache-2.0), axe-core (MPL-2.0), Lighthouse (Apache-2.0), Mermaid (MIT), python-docx (MIT)"],
], widths=[5, 12], caption="Licences")
page_break()

# ================================================================== T4
H("T4. Implementation with Claude Code", 1)
H("4.1 First prompt", 2)
P("The full first prompt is reproduced in Appendix B (docs/initial-prompt.md). It was given to Claude Code together with "
  "this instruction from the author:")
code("Прочитай @TSIS01_prompt.md — это полное ТЗ. Выполни его целиком.\n"
     "Папка не пустая только из-за этого файла: не удаляй его, перенеси в docs/initial-prompt.md и закоммить.\n"
     "Перед кодом коротко напиши план по шагам. Если что-то в ТЗ противоречиво — спроси, не угадывай. Во время работы веди\n"
     "docs/worklog.md: что сделал, какие решения принял и почему, какие баги нашёл и исправил. Это понадобится для отчёта.", 8)
H("4.2 First working output", 2)
B([
    "Claude wrote an 8-step plan and asked two clarifying questions instead of guessing: (1) the spec required a tech stack on project cards but gave none — the author chose “check GitHub”; (2) FR-06 required extracurricular activities that the spec did not list — the author chose “personal projects”.",
    "Claude read the author’s public repositories with the gh CLI and took the stacks from package.json / requirements.txt / README. Cinema Web had no repository in the account, so its stack line was omitted rather than invented.",
    "Five commits (7e24356 → 41ba3a2) produced the complete site, check-i18n tool, README, AGENTS.md and LICENSE. First check-i18n run: 3 dictionaries, 146 keys, 6 HTML files — 0 errors, 0 warnings. Browser check (local server): language switch, persistence, 375/320 px, menu, skip link, dark theme — no console errors.",
])
H("4.3 Repository structure", 2)
code("""/
├── index.html, education.html, projects.html, about.html, contact.html, 404.html
├── .htaccess                 HTTPS redirect, ErrorDocument 404, security headers, CSP
├── assets/css/style.css      CSS variables, light/dark, mobile-first
├── assets/js/main.js         burger menu, scroll reveal
├── assets/js/i18n.js         language engine
├── assets/js/i18n/kk.js ru.js en.js   dictionaries (146 keys each)
├── assets/img/               favicon.svg, Sanzhik.jpg
├── tools/check-i18n.js       dictionary + HTML key validator (Node, no deps)
├── tools/build_report.py     builds this report
├── tests/e2e.py              19 acceptance tests on the live site (Playwright)
├── tests/screenshots.py      36 screenshots of the live site
├── tests/results/            JSON/MD results of every run, Lighthouse reports
├── docs/initial-prompt.md, worklog.md, diagrams/, screenshots/, hosting/, review/
├── README.md, AGENTS.md, LICENSE (MIT)
└── .gitattributes, .gitignore, .claude/launch.json""", 8)
H("4.4 What was removed or corrected in the generated code", 2)
table(["#", "Problem in generated code", "How it was found", "Fix", "Commit"], [
    ["1", "Course names left in English in ru.js — did not change with language", "Claude self-review", "Translated in every dictionary", "011cd76 (before first commit)"],
    ["2", "Burger after language buttons in DOM — wrong Tab order on mobile", "Claude self-review", "DOM order brand → burger → nav → languages, visual order via flex order", "b9a02d6"],
    ["3", "Language buttons: aria-label differed from visible “KZ/RU/EN” (WCAG 2.5.3)", "Claude self-review", "Visible text is the name; explanation in translated title", "b9a02d6"],
    ["4", "Possible no-js menu flash with deferred main.js", "Claude self-review", "main.js loaded synchronously in <head>", "b9a02d6"],
    ["5", "Initials avatar placeholder; key common.avatar", "Author added a photo", "<img> with width/height, fetchpriority, translated alt; key renamed common.photoAlt", "297a402"],
    ["6", "Empty <p> and unused key home.more after the author removed a link", "check-i18n warning", "Removed from HTML and 3 dictionaries", "aaf545b"],
    ["7", "D-01: brand link aria-label ≠ visible text (18 axe violations)", "E2E run 2 on live site (axe)", "aria-label and key removed; name visually hidden (not display:none) on < 380 px", "91e2a3e"],
    ["8", "D-02: Kazakh Demo labels did not contain the word “демо”", "Local axe run after fix 7", "“<Project> — демо (жаңа бетте ашылады)”", "91e2a3e"],
], widths=[0.6, 5, 3, 5.4, 3], caption="Corrections to generated code", size=8.5)
page_break()

# ================================================================== T5
H("T5. Multilingual support", 1)
B([
    "Three complete languages: Kazakh (kk), Russian (ru, default) and English (en). Switcher KZ / RU / EN in the header of every page, including 404.",
    "<html lang> is updated on every switch (verified for all pages in T02); Kazakh text is therefore announced with the correct language by screen readers.",
    "Encoding: <meta charset=\"utf-8\"> in every page, AddDefaultCharset UTF-8 and AddCharset in .htaccess; the live response is text/html; charset=utf-8 (T12).",
    f"Kazakh letters on the hosting (T13): document.characterSet = {T['T13']['evidence']['characterSet']}; letters used in the texts — "
    f"{T['T13']['evidence']['kazakh_letters_in_source']} — all render on the live site, no replacement characters. "
    f"The letter {T['T13']['evidence']['not_used_in_texts']} does not occur in any text, so it could not be tested.",
    "Key parity: tools/check-i18n.js verifies that the three dictionaries have identical key sets, no empty values, every key used in HTML exists, and the Russian HTML fallback equals ru.js (146 keys, 0 errors, 0 warnings).",
    "Translations of course names, labels and aria-labels are part of the dictionaries — nothing is hard-coded except brand names (GitHub, LinkedIn, project names).",
])
H("5.1 Verification of translations", 2)
P("English and Kazakh were written by Claude. Kazakh phrases flagged by Claude as uncertain and handed to the author for checking:")
B([
    "“ҚБТУ” instead of “KBTU”; “Қазақстан-Британ техникалық университеті”",
    "“Ақпараттық технологиялар және инженерия мектебі (SITE)” (official translation of the school name)",
    "Field labels “Түскен жылы”, “Бейіні”, “Дайындық”; “№125 жеке мектеп”",
    "“Деректер қоры” vs “Дерекқорлар”; “IP-адрестеу”, “маршруттау”, “үлестірімдер”, “Сипаттамалық статистика”",
    "“Немен мақтанамын”; “қосалқы бөлшектердің жаңа партиясының келуіне де байланысты”",
    "“Командалық оқу жобасы (ҚБТУ)”; “Instagram мен TikTok-та жарнамалау”; “Менімен кәсіби профильдер арқылы байланысқан ыңғайлы”",
])
P("Changes made after the author’s review: all new-tab labels unified to “жаңа бетте ашылады” (author’s choice), "
  "Demo labels rewritten to “<Project> — демо (жаңа бетте ашылады)” (accessibility fix D-02).")
P("Result of the native-speaker check: the author, a native Kazakh speaker, reviewed all Kazakh texts and confirmed that the translation is accurate and natural; no further changes were needed.")
page_break()

# ================================================================== T6
H("T6. Testing, defects and security", 1)
H("6.1 Traceability: acceptance criteria → tests → result", 2)
trace = [
    ("AC-01", "T01"), ("AC-02", "T02"), ("AC-03", "T03, T04"), ("AC-04", "T05"), ("AC-05", "T06"),
    ("AC-06", "T07"), ("AC-07", "T08"), ("AC-08", "T09"),
    ("FR-10", "T10"), ("NFR-01", "T07"), ("NFR-02", "T09, T15, T16, T18"), ("NFR-03", "T17, T18"),
    ("NFR-04", "T08, T17, T19"), ("NFR-05", "T10, T11, T12, T14, T19"), ("UTF-8 / kk", "T13"),
]
rows = []
for req, tests in trace:
    ids = [t.strip() for t in tests.split(",")]
    status = "PASS" if all(T[i]["status"] == "PASS" for i in ids) else "FAIL"
    rows.append([req, tests, "; ".join(T[i]["title"] for i in ids), status])
table(["Requirement", "Test(s)", "What is checked", "Result"], rows, widths=[2, 2.2, 11, 1.8],
      caption=f"Traceability (final run {final['started']} on {final['base_url']})", size=8.5)

H("6.2 Automated tests (tests/e2e.py)", 2)
P(f"{len(final['results'])} end-to-end tests run with Playwright (Chromium) against the deployed site, plus axe-core and Lighthouse. "
  "The InfinityFree JavaScript bot check (?i=1) blocks curl, so headers, redirect and 404 are measured in a real browser. "
  "Every result and its evidence is written to tests/results/*.json — nothing is hard-coded.")


def short(ev):
    if isinstance(ev, str):
        return ev[:300]
    s = json.dumps(ev, ensure_ascii=False)
    return s[:300] + ("…" if len(s) > 300 else "")


table(["ID", "Req.", "Test", "Result", "Evidence (abridged)"],
      [[r["id"], r["ref"], r["title"], r["status"], short(r["evidence"])] for r in final["results"]],
      widths=[1, 2, 5, 1.4, 7.6], caption="Final automated test run (run 6, v1.1)", size=7.5)
H("6.3 Test runs history", 2)
table(["Run", "Time", "PASS", "FAIL", "What happened"], [
    ["1", run1["started"], run1["summary"]["PASS"], run1["summary"]["FAIL"],
     "T15/T16 failed with an infrastructure error: the site’s CSP (script-src 'self') blocked the inline axe-core script injected by Playwright. Proves the CSP works on the hosting. Fix TH-01: bypass_csp=True for the test browser only."],
    ["2", run2["started"], run2["summary"]["PASS"], run2["summary"]["FAIL"],
     "T15 failed: 18 × axe label-content-name-mismatch (serious) on .brand → defect D-01. While fixing, a local axe run found D-02. Fixed in 91e2a3e; author re-uploaded 10 files."],
    ["3 (v1.0)", run3["started"], run3["summary"]["PASS"], run3["summary"]["FAIL"],
     "All 18 tests pass on the live site. T09 extended (TH-02) to walk the full Tab order from the top of the page (16 focusable elements). Tag v1.0."],
    ["4 (v1.1)", run4["started"], run4["summary"]["PASS"], run4["summary"]["FAIL"],
     "After re-upload of the review fixes: new test T19 failed with ECONNRESET on /.git/config. Investigation: Apache returns 403, but InfinityFree replaces it with 302 → errors.infinityfree.net/errors/403/ and its proxy resets /.git/ requests. No file was served — the test’s assumption was wrong (TH-03)."],
    ["5", run5["started"], run5["summary"]["PASS"], run5["summary"]["FAIL"],
     "After TH-03 and the Cinema Web stack (R-01): 19/19 PASS, but the T18 evidence showed Lighthouse SEO 92 (was 100) → defect D-03, a regression from R-04: blocking *.txt turned /robots.txt into the hosting 403 page. T18 only checked Performance, so it still passed; T18 was tightened to require ≥ 90 in all four categories."],
    ["6 (final, v1.1)", final["started"], final["summary"]["PASS"], final["summary"]["FAIL"],
     "After D-03 was fixed and .htaccess re-uploaded: all tests pass, Lighthouse back to 100 SEO."],
], widths=[1.5, 3.2, 1.2, 1.2, 9.9], caption="Test runs", size=8.5)
lh = T["T18"]["evidence"]
table(["Lighthouse (live home page)", "Performance", "Accessibility", "Best practices", "SEO", "LCP", "CLS"], [
    ["Mobile", lh["mobile"]["performance"], lh["mobile"]["accessibility"], lh["mobile"]["best-practices"], lh["mobile"]["seo"], f"{lh['mobile']['LCP_ms']} ms", lh["mobile"]["CLS"]],
    ["Desktop", lh["desktop"]["performance"], lh["desktop"]["accessibility"], lh["desktop"]["best-practices"], lh["desktop"]["seo"], f"{lh['desktop']['LCP_ms']} ms", lh["desktop"]["CLS"]],
], caption="Lighthouse scores (tests/results/lighthouse-home-*.json)", size=9)

H("6.4 Manual exploratory testing by the developer", 2)
P("The author reviewed the site manually during the session and reported findings in the chat. The table lists "
  "exactly those messages (original Russian wording) and what was done.")
table(["Remark in chat (author)", "Defect / finding", "Fix", "Commit"], [
    ["“добавил фотку свою в img”", "Home page showed an initials placeholder instead of a photo", "Photo inserted (<img>, round crop, translated alt), weight checked", "297a402"],
    ["“Cinema Web — это учебный командный проект в KBTU. Замени метку…”", "Content defect: label “Командный проект” was incomplete", "Badge “Учебный командный проект (KBTU)” in kk/ru/en; AGENTS.md rule updated", "9fa56f9"],
    ["“Web Development … охватывал … Angular (frontend) и Django (backend)”", "Content defect: course description incomplete", "Description updated in kk/ru/en", "9fa56f9"],
    ["“добавь Angular и Django в навыки”", "Skills list incomplete", "Added to front-end and back-end skills", "9882682"],
    ["“Сделай карточки университета и школы … кликабельными”", "Usability: no links to the institutions", "Stretched links, focus ring around whole card, translated aria-labels; verified in browser", "ad4ee6c"],
    ["“Да, «бетте»” (answer to Claude’s question)", "Inconsistent Kazakh wording “қойындыда” vs “бетте”", "All 7 labels unified to “жаңа бетте”", "45a99fb"],
    ["Author removed the “Подробнее о проектах и опыте” link in index.html; “Да, удали”", "Leftover empty <p> and unused key home.more (check-i18n warning)", "Removed from HTML and dictionaries", "aaf545b"],
    ["Author’s manual check on Safari (mobile) and Edge", "No defects — everything works", "—", "—"],
    ["“T2.2 лучше убрать” (hosting username in the report)", "Privacy: hosting account username shown in the author’s report", "Removed from the report text; username redacted in the screenshot", "v1.1 docs"],
    ["Hosting report: http gave 502, DNS returned an old IP (docs/hosting)", "Hosting/DNS problem, not a site defect", "hosts-file entry on the author’s PC (temporary); HTTPS works; T11 now shows http → 301 → https", "— (see T8)"],
], widths=[4.6, 4, 5.6, 2.8], caption="Manual exploratory testing by the developer", size=8.5)

H("6.5 User testing with another person", 2)
table(["Tester", "Device / browser", "Network", "Date"], [
    ["Tester 1 (friend, non-technical user / KBTU student)", "iPhone 13, Safari", "Mobile data", "06.12.2026"],
], widths=[6, 4, 3, 4], caption="Tester profile (data provided by the author)", size=8.5)
P("Scenario: the tester received only the URL and completed five tasks on the phone without help:")
B([
    "Task 1. Switch the site to Kazakh.",
    "Task 2. Find where the author went to school.",
    "Task 3. Open the demo of any project.",
    "Task 4. Find how to contact the author.",
    "Task 5. Use the site on mobile, open the menu.",
], style="List Number")
table(["Task", "Result", "Remark", "Fix"], [
    ["1. Switch the site to Kazakh", "Completed without help", "None", "—"],
    ["2. Find where the author went to school", "Completed", "None", "—"],
    ["3. Open the demo of any project", "Completed, opened in new tab", "None", "—"],
    ["4. Find how to contact the author", "Completed", "None", "—"],
    ["5. Use the site on mobile, open the menu", "Completed", "None", "—"],
], widths=[6, 5, 3, 3], caption="User testing with another person", size=8.5)
P("**Result:** 5/5 tasks completed without assistance; no defects reported.")
P("Coverage note: the session covered AC-02, AC-04 (school), AC-05, AC-06 and AC-07 on a real phone (Safari, mobile data). "
  "Keyboard navigation (AC-08) was not part of this session; it is covered by automated test T09.", italic=True, size=9)

H("6.6 Defects and fixes", 2)
table(["ID", "Type", "Description", "Found by", "Fix / commit", "Re-test"], [
    ["D-01", "Accessibility (WCAG 2.5.3)", "Brand link aria-label “Санжар Сапархан — на главную” ≠ visible “SS Санжар Сапархан” — 18 serious axe violations (6 pages × 3 languages)", "E2E run 2 (T15)", "aria-label removed, name kept accessible on narrow screens — 91e2a3e", "T15 PASS (run 3)"],
    ["D-02", "Accessibility (WCAG 2.5.3)", "Kazakh Demo button labels “… демосын …” did not contain the visible word “Демо”", "Local axe run after D-01", "Labels rewritten — 91e2a3e", "T15 PASS (run 3)"],
    ["TH-01", "Test harness", "axe could not be injected: blocked by the site’s CSP", "E2E run 1", "bypass_csp in test browser only", "T15/T16 executed"],
    ["TH-02", "Test harness (coverage)", "Focus test only covered elements after <main> (6 of 16)", "Claude reviewing evidence of run 3", "Walk full Tab order from page top", "T09 PASS, 16 elements"],
    ["D-03", "Regression (SEO)", "R-04 fix blocked *.txt, so /robots.txt returned the hosting 403 page; Lighthouse SEO 100 → 92 (robots-txt audit)", "Review of run-5 evidence", "txt removed from the deny list; T18 checks all categories — 609ccec", "T18 PASS (run 6)"],
    ["TH-03", "Test harness (hosting behaviour)", "T19 expected a plain 403; InfinityFree answers 302 → its own 403 page and resets /.git/ connections", "E2E run 4", "Test accepts 403, 302 to /errors/403 and proxy reset; raw responses recorded", "T19 PASS (run 5)"],
    ["R-01…R-09", "Review findings", "Agentic review (T7.3): cookie wording, headings, deny rules, CSS, layout drift, Cinema Web stack", "Sub-agent review", "bfff8ab, " + SITE_COMMIT, "Run 5"],
    ["B-1…B-4", "Self-review", "See Table in T4.4 (#1–#4)", "Claude self-review", "Fixed before first commit", "Browser check"],
], widths=[1.3, 2.4, 5.4, 2.4, 3.5, 2], caption="Defects", size=8)

H("6.7 Security", 2)
sec = T["T12"]["evidence"]
B([
    f"HTTPS: http://…/about.html → bot check → 301 → https://… (T11: {' → '.join(T['T11']['evidence']['document_responses'])}).",
    f"Security headers on the live site (T12): X-Content-Type-Options: {sec['x-content-type-options']}; X-Frame-Options: {sec['x-frame-options']}; Referrer-Policy: {sec['referrer-policy']}; Content-Security-Policy: {sec['content-security-policy']}.",
    "No inline JavaScript or event handlers (onclick) and no style attributes — required by the CSP and confirmed in practice by TH-01.",
    "i18n uses textContent / setAttribute only (no innerHTML) — dictionary text cannot inject markup.",
    "All external links: target=_blank + rel=noopener noreferrer (T14). No third-party requests, no site cookies, localStorage only 'lang' (T17).",
    ".htaccess denies dot-files (.git*, .claude), tools/, docs/, tests/ and md/py/zip/mmd/json/docx/pdf files if they are uploaded by mistake (T19: the hosting answers with its own 403 page or resets /.git/ connections); .txt stays allowed so that /robots.txt is a normal 404 (D-03); Options -Indexes.",
    "No secrets in the repository; the hosting password was never handled by Claude and is redacted in screenshots.",
    "The hosts-file change (T8) is the same mechanism used by pharming malware; here it is legitimate, local to the author’s PC, verified via independent DNS 1.1.1.1 and temporary.",
])
page_break()

# ================================================================== T7
H("T7. AI workflow, context engineering and agentic review", 1)
H("7.1 Workflow", 2)
B([
    "Tool: Claude Code desktop app (Code tab) with Claude Opus 5.5 (claude-opus-5-5), Windows 11. One continuous session on 06.12.2026.",
    "Claude used: file tools and shell (git, gh, node, python), the built-in browser pane for visual checks, Playwright for live-site tests, a background sub-agent for the independent code review, python-docx for this report.",
    "Human-in-the-loop decisions: stack source and extracurricular content (clarifying questions), repository visibility (created private, made public by the author), Kazakh wording, link removal, deployment (performed by the author — CAPTCHA and account steps cannot be done by the AI).",
    "Safety boundaries observed: Claude did not type passwords, did not solve the CAPTCHA, did not upload to the hosting itself, and did not commit an unexpected change made by someone else without asking (index.html, see T6.4).",
])
H("7.2 Context engineering", 2)
B([
    "**Specification as a file** (docs/initial-prompt.md): explicit fact list, “do not invent”, FR/NFR/AC, repository structure.",
    "**AGENTS.md**: rules for any AI agent (forbidden actions, conventions, verification command, acceptance criteria) — persistent context beyond one chat.",
    "**docs/worklog.md**: running log of decisions, bugs and checks, used as memory and as a source for this report.",
    "**Guardrail tools**: tools/check-i18n.js (fast deterministic check after every content change) and tests/e2e.py (acceptance tests on the live site).",
    "**Clarifying questions** when the spec was incomplete instead of guessing; facts pulled from primary sources (the author’s GitHub repositories).",
    "**Independent reviewer**: a fresh sub-agent with only the repository and the spec as context, so it did not inherit the implementer’s assumptions.",
])
H("7.3 Agentic code review", 2)
P(review["intro"])
table(["ID", "Area", "Severity", "Finding (evidence)", "Decision", "Reason / action"],
      [[f["id"], f["area"], f["severity"], f["finding"], f["decision"], f["reason"]] for f in review["findings"]],
      widths=[1, 1.8, 1.4, 6.2, 1.8, 4.8], caption="Agentic review findings and decisions", size=7.5)
P(review["summary"])
page_break()

# ================================================================== T8
H("T8. Deployment", 1)
table(["Item", "Value"], [
    ["Live URL", URL],
    ["Hosting", "InfinityFree free plan (Apache, shared SSL for *.infinityfree.io)"],
    ["Repository", REPO],
    ["Final release", f"git tag {TAG} → commit {TAG_COMMIT}"],
    ["Deployed site code", f"commit {SITE_COMMIT} (site files identical in {TAG})"],
    ["Launch date", "06.12.2026 (first upload); re-uploaded the same day after D-01/D-02 (v1.0) and after the review fixes (v1.1)"],
    ["Deployment method", "zip with *.html, .htaccess, assets/ → File Manager → Upload & Unzip into htdocs (by the author)"],
], widths=[4, 13], caption="Deployment summary")
P("The two subsections below are the author’s own deployment reports (docs/hosting/), reproduced without changes "
  "(they were already written in English) with all their screenshots — except that, at the author’s request, the hosting "
  "account username was removed from the text and redacted in the screenshot.")


def embed_author_report(path, img_prefix):
    import docx as _docx
    src = _docx.Document(str(path))
    n = 0
    for child in src.element.body.iterchildren():
        tag = child.tag.split("}")[1]
        if tag == "p":
            p = _docx.text.paragraph.Paragraph(child, src)
            blips = child.findall(".//{http://schemas.openxmlformats.org/drawingml/2006/main}blip")
            if blips:
                for _ in blips:
                    n += 1
                    f = next(DOCS.joinpath("hosting/img").glob(f"{img_prefix}-{n:02d}.*"))
                    figure(f, f"Author’s screenshot ({path.name}, image {n})", max_w=15, max_h=12)
                continue
            text = re.sub(HOSTING_USER_RE, "[removed]", p.text).strip()
            if not text:
                continue
            sname = p.style.name
            if sname == "Title" or (sname == "Heading 1" and text.startswith("Report")):
                H(text, 2)
            elif sname.startswith("Heading"):
                H(text, 3)
            elif text.startswith(("nslookup", "ipconfig", "Test-NetConnection", "curl.exe", "Resolve-DnsName",
                                  "Add-Content", "Get-Content")):
                code(text, 8.5)
            else:
                for line in text.split("\n"):
                    if line.strip() and not line.strip().startswith("Hosting username"):
                        P(line.strip())
        elif tag == "tbl":
            tb = _docx.table.Table(child, src)
            data = [[c.text.strip() for c in r.cells] for r in tb.rows]
            table(data[0], data[1:], caption="From the author’s report", size=8.5)


embed_author_report(DOCS / "hosting/Report InfinityFree hosting (EN).docx", "hosting")
embed_author_report(DOCS / "hosting/Report DNS troubleshooting (EN).docx", "dns")

H("Hosting limitations", 2)
B([
    "JavaScript bot check (aes.js → __test cookie → ?i=1): plain HTTP clients such as curl receive the check page, not the site; search engines and link previews may also see it.",
    "New subdomains can take up to 72 hours to propagate; ISP DNS caching (here 199.59.243.225, TTL 84 565 s) can make the site unreachable for some visitors for about a day.",
    "A 502 Bad Gateway was observed once over plain http during propagation (author’s report); in the final tests http correctly ends on https (T11).",
    "Shared SSL for *.infinityfree.io — no custom certificate needed or possible on the free subdomain.",
    "Free plan: advertising in the control panel (not on the site), limited support, no SLA.",
])
P("Screenshots of the live site at 1440 px and 375 px in all three languages are in Appendix A.")

H("Submission note", 2)
P("On 06.12.2026 at 9:14 the submission e-mail “Software Engineering - TSIS #01 - Saparkhan Sanzhar”, sent from the "
  "author’s KBTU Outlook account, was returned undelivered (Figure below).")
table(["Item", "Value"], [
    ["Date / time", "06.12.2026, 9:14 (Sunday)"],
    ["Subject", "Software Engineering - TSIS #01 - Saparkhan Sanzhar"],
    ["Error", "550 5.7.236 — “Your message can't be sent because your tenant has exceeded its daily limit for sending "
              "email to external recipients from your tenant's onmicrosoft.com domains”"],
    ["Generated by", "Microsoft 365 (outlook.com) server of the sender’s tenant kbtuedu.onmicrosoft.com"],
    ["Cause", "The university’s Microsoft 365 tenant reached its daily quota for e-mail to external addresses. "
              "The rejection happened on the sender’s mail server; it is not related to the content or attachments of the message."],
    ["Remedy", "Send the message again after the daily limit resets, or from another mail account."],
], widths=[3.5, 13.5], caption="Undelivered submission e-mail", size=8.5)
figure(DOCS / "submission/ndr-2026-12-06.png", "Non-delivery report from Microsoft Outlook, 06.12.2026, 9:14", max_w=14, max_h=14)
page_break()

# ================================================================== Reflection
H("Reflection", 1)
for para in (DOCS / "reflection.md").read_text(encoding="utf-8").split("\n\n"):
    if para.strip():
        P(para.strip())
P("— Sanzhar Saparkhan (author’s own text, docs/reflection.md)", italic=True, size=9)
page_break()

# ================================================================== Appendix A
H("Appendix A. Screenshots of the live site", 1)
P(f"Captured with tests/screenshots.py from {URL} after the final deployment (full-page, light theme, "
  "reduced motion so that all sections are visible). Files: docs/screenshots/<page>-<lang>-<width>.jpg.")
names = {"index": "Home", "education": "Education", "projects": "Projects & experience", "about": "About",
         "contact": "Contact", "404": "404 (unknown URL /this-page-does-not-exist)"}
for page, title in names.items():
    H(title, 2)
    for width, (mw, mh) in ((1440, (5.4, 9)), (375, (4.2, 21))):
        t = doc.add_table(rows=2, cols=3)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, lang in enumerate(("kk", "ru", "en")):
            f = DOCS / "screenshots" / f"{page}-{lang}-{width}.jpg"
            cell = t.rows[0].cells[i]
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            cell.paragraphs[0].add_run().add_picture(str(f), **fit(f, mw, mh))
            cap = t.rows[1].cells[i].paragraphs[0]
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            fig_no[0] += 1
            r = cap.add_run(f"Figure {fig_no[0]}. {title} — {lang.upper()}, {width} px")
            r.italic = True
            r.font.size = Pt(8)
        doc.add_paragraph()

# ================================================================== Appendix B
page_break()
H("Appendix B. First prompt (docs/initial-prompt.md)", 1)
code((DOCS / "initial-prompt.md").read_text(encoding="utf-8"), 7.5)

out = DOCS / "01_Report.docx"
doc.save(out)
print("saved", out, "figures:", fig_no[0], "tables:", tab_no[0])
