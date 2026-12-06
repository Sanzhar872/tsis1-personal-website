"""Build docs/03_AI_Evidence.docx — exact prompt/response exchanges from the Claude Code session.

Usage: python tools/build_evidence.py
Prompts and replies below are copied verbatim from the session on 2026-12-06 (the final text reply
of each turn; tool calls are summarised separately under "Actions", they are not part of the reply).
"""
import json
import pathlib

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODEL = "Claude Opus 5.5 (claude-opus-5-5) in Claude Code, desktop app (Code tab), Windows 11"
FILL = "[ЗАПОЛНИТЬ: {}]"

EXCHANGES = [
    {
        "category": "Planning",
        "time": "2026-12-06, ~04:06 (first message of the session)",
        "prompt": (
            "Прочитай @TSIS01_prompt.md — это полное ТЗ. Выполни его целиком.\n"
            "Папка не пустая только из-за этого файла: не удаляй его, перенеси в docs/initial-prompt.md и закоммить.\n"
            "Перед кодом коротко напиши план по шагам. Если что-то в ТЗ противоречиво — спроси, не угадывай. Во время работы веди docs/worklog.md: что сделал, какие решения принял и почему, какие баги нашёл и исправил. Это понадобится для отчёта."
        ),
        "response": (
            "## План\n\n"
            "1. `git init`, перенести ТЗ в `docs/initial-prompt.md`, завести `docs/worklog.md` и `docs/.gitkeep`, сделать первый коммит.\n"
            "2. Каркас: `assets/css/style.css` (CSS-переменные, светлая и тёмная тема, mobile-first), общие шапка и подвал, бургер-меню, skip-link, `favicon.svg`.\n"
            "3. i18n: `assets/js/i18n.js` (`?lang` → localStorage → `ru`; меняет `lang`, `title`, `meta description`, `alt` и `aria-label`) и словари `kk/ru/en.js`, которые подключаются через `<script>`, без `fetch`.\n"
            "4. Шесть страниц: index, education, projects, about, contact, 404.\n"
            "5. `main.js`: меню, fade-in при скролле с учётом `prefers-reduced-motion`.\n"
            "6. `.htaccess`: HTTPS-редирект с учётом прокси InfinityFree, `ErrorDocument 404`, заголовки безопасности.\n"
            "7. `tools/check-i18n.js`, README, AGENTS, LICENSE.\n"
            "8. Проверка: check-i18n, просмотр в браузере на 375px и на десктопе, отчёт по FR/NFR/AC, список казахских фраз, в которых я не уверен.\n\n"
            "Перед кодом нужно решить два вопроса: в ТЗ их нельзя закрыть, не выдумывая факты.\n\n"
            "[Clarifying questions shown to the author in the question dialog]\n"
            "Q1: The spec asks for each project card (Auto Razbor Zhomart, Autoparts Sales Tracker, Cinema Web) to show a tech stack, but no stack is listed. What should I do?  →  Author: “Check GitHub”\n"
            "Q2: FR-06 asks for an 'extracurricular activities' section on about.html, but the spec lists no such activities. What goes there?  →  Author: “Personal projects”"
        ),
        "actions": "Read the spec; asked 2 clarifying questions; read the author's public repositories with gh to get the stacks; then built the site in 5 commits (7e24356 → 41ba3a2).",
    },
    {
        "category": "Implementation",
        "time": "2026-12-06, ~05:18",
        "prompt": (
            "Две правки контента:\n"
            "1. Cinema Web — это учебный командный проект в KBTU. Замени метку на «Учебный командный проект (KBTU)» на всех трёх языках. Мой вклад оставь как есть: backend и фича 3D Hall.\n"
            "2. Web Development в списке предметов: курс охватывал не только HTML, CSS и JavaScript, но и фреймворки Angular (frontend) и Django (backend). Обнови описание на kk/ru/en.\n"
            "Запиши изменения в worklog.md и закоммить в репо (если еще не создал его создай и запушь комиты)."
        ),
        "response": (
            "Обе правки контента внесены, закоммичены и запушены. Репозитория раньше не было, я создал его: https://github.com/Sanzhar872/tsis1-personal-website. В нём ветка `main` со всеми 9 коммитами.\n\n"
            "1. **Cinema Web:** метка теперь «Учебный командный проект (KBTU)», «Team course project (KBTU)» и «Командалық оқу жобасы (ҚБТУ)». Вклад (backend и фича 3D Hall) не трогал. На ширине 320px самая длинная, казахская, метка помещается в карточку. Правило в `AGENTS.md` обновил.\n"
            "2. **Web Development:** в описание на kk/ru/en добавлены Angular (фронтенд) и Django (бэкенд). В браузере проверил английскую версию.\n\n"
            "`node tools/check-i18n.js` проходит без ошибок. Изменения записаны в [docs/worklog.md](docs/worklog.md), раздел 7.\n\n"
            "- **Репозиторий приватный**, потому что в нём лежит твоё фото. Если преподавателю нужен открытый доступ, переключи его в Settings → General → Danger Zone → Change visibility.\n"
            "- **Казахская метка** «Командалық оқу жобасы (ҚБТУ)» тоже в списке фраз, которые стоит проверить.\n"
            "- **Навыки на странице «Обо мне»:** Angular и Django там не указаны. Если нужно, добавлю."
        ),
        "actions": "Edited 3 dictionaries + HTML fallbacks + AGENTS.md; check-i18n; checked the badge at 320 px in Kazakh in the browser; commit 9fa56f9; created a private GitHub repository and pushed.",
    },
    {
        "category": "Implementation (UI feature)",
        "time": "2026-12-06, ~05:25",
        "prompt": (
            "Сделай карточки университета и школы на education.html кликабельными:\n"
            "- KBTU → https://kbtu.edu.kz\n"
            "- Школа №125 → https://125highschool.kz/?page_id=1053&lang=ru\n"
            "Требования: ссылка внутри карточки (stretched link, не оборачивай всю карточку в <a>), target=\"_blank\" rel=\"noopener noreferrer\", видимый focus и hover, иконка ↗, aria-label на kk/ru/en («... (жаңа бетте ашылады)» и т.д.). Запиши в worklog.md и закоммить."
        ),
        "response": (
            "Карточки KBTU и школы №125 на странице образования теперь открывают сайты в новой вкладке. Изменение закоммичено и запушено.\n\n"
            "- **Ссылка внутри карточки:** ссылка стоит в заголовке и растянута на всю карточку, поэтому кликнуть можно в любом месте. Саму карточку в `<a>` не оборачивал, у ссылки есть `target=\"_blank\" rel=\"noopener noreferrer\"` и иконка ↗.\n"
            "- **Фокус и hover:** при переходе по Tab обводка рисуется вокруг всей карточки. При наведении рамка и заголовок становятся акцентного цвета, заголовок подчёркивается, стрелка сдвигается. Если в системе отключены анимации, стрелка не двигается.\n"
            "- **aria-label на трёх языках:**\n"
            "  - kk: «Қазақстан-Британ техникалық университеті (ҚБТУ) — ресми сайт (жаңа бетте ашылады)»;\n"
            "  - ru: «… — официальный сайт (открывается в новой вкладке)»;\n"
            "  - en: «… — official website (opens in a new tab)».\n"
            "- **Проверка:** в браузере клик по тексту внутри карточки ведёт по ссылке, Tab доходит до карточки, казахская подпись на месте, hover работает. `check-i18n` проходит без ошибок.\n\n"
            "Подробности записаны в [docs/worklog.md](docs/worklog.md), раздел 8.\n\n"
            "Для этих ссылок я взял твою формулировку «жаңа бетте ашылады». В остальных подписях сайта (демо проектов, GitHub, LinkedIn) стоит «жаңа қойындыда ашылады». Привести все подписи к одному варианту?"
        ),
        "actions": "Edited education.html, 3 dictionaries, style.css; verified click target, keyboard focus ring and hover in the browser; commit ad4ee6c.",
    },
    {
        "category": "Testing",
        "time": "2026-12-06, ~06:45–07:05",
        "prompt": (ROOT / "docs" / "evidence" / "prompt-testing.txt").read_text(encoding="utf-8") if (ROOT / "docs" / "evidence" / "prompt-testing.txt").exists() else "",
        "response": (
            "Отчёт ещё не собран: автотесты нашли на боевом сайте дефект доступности. Я его исправил, но для финального прогона нужно перезалить сайт.\n\n"
            "**Готово:**\n"
            "- **Диаграммы:** 6 исходников Mermaid в `docs/diagrams/` и PNG к ним: sitemap, use-case, sequence смены языка, компоненты, wireframes desktop и mobile.\n"
            "- **Скриншоты:** 36 штук с боевого URL (6 страниц × kk/ru/en × 1440/375) в `docs/screenshots/`.\n"
            "- **Отчёты о хостинге:** они уже на английском, переводить не нужно. Текст беру без изменений, 13 скриншотов извлёк. Пароль на скриншоте создания аккаунта у тебя замазан.\n\n"
            "**Автотесты** (`tests/e2e.py`, 18 тестов на боевом сайте):\n\n"
            "| Прогон | Результат | Что нашли |\n|---|---|---|\n"
            "| 1 | 16 PASS, 2 FAIL | Ошибка в самом тесте. Наш CSP заблокировал axe, который Playwright вставлял инлайн-скриптом, то есть CSP на хостинге работает. Исправил тест: только тестовому браузеру разрешено игнорировать CSP. |\n"
            "| 2 | 17 PASS, 1 FAIL | Настоящий дефект D-01: 18 serious-нарушений WCAG 2.5.3. Подпись ссылки-логотипа для скринридеров («Санжар Сапархан — на главную») не совпадала с её видимым текстом. |\n\n"
            "При локальной проверке исправления нашёлся D-02: та же проблема у казахских подписей кнопок «Демо». Исправил оба, коммит `91e2a3e`. Локально axe показывает 0 нарушений на 6 страницах × 3 языках × 2 ширинах.\n\n"
            "На боевом сайте уже прошли все проверки HTTPS, заголовков, 404 и казахских букв. Lighthouse на главной: Performance 99 на mobile и 100 на desktop, Accessibility, Best Practices и SEO — по 100.\n\n"
            "**Что перезалить в `htdocs`** — 10 файлов, `.htaccess` не менялся:\n"
            "- `index.html`, `education.html`, `projects.html`, `about.html`, `contact.html`, `404.html`;\n"
            "- `assets/css/style.css`;\n"
            "- `assets/js/i18n/kk.js`, `assets/js/i18n/ru.js`, `assets/js/i18n/en.js`.\n\n"
            "Проще всего залить обновлённый `tsis1-site.zip` (я его отправил) через Upload & Unzip с перезаписью. После этого я перезапущу все 18 тестов на боевом сайте, переснимаю скриншоты и соберу `01_Report.docx`, `03_AI_Evidence.docx` и `04_Demo.txt`.\n\n"
            "LibreOffice на этом компьютере не найден, поэтому PDF автоматически не сделать. Можно установить его, либо экспортируешь в PDF сам из Word.\n\n"
            "Напиши, когда перезальёшь файлы."
        ),
        "actions": "Installed Playwright/axe-core/Lighthouse (dev only); rendered 6 Mermaid diagrams; took 36 screenshots; wrote tests/e2e.py; run 1 (16/2), fixed the test harness; run 2 (17/1) → defect D-01; local axe → D-02; fix commit 91e2a3e; rebuilt the deployment zip.",
    },
    {
        "category": "Debugging (unexpected repository state)",
        "time": "2026-12-06, ~05:35",
        "prompt": "Да, «бетте»",
        "response": (
            "Все казахские подписи для внешних ссылок теперь используют «жаңа бетте ашылады», изменение закоммичено и запушено. Затронуты 7 подписей: GitHub и LinkedIn в подвале и на странице контактов и кнопки «Демо» у трёх проектов. «Қойындыда» на сайте больше нигде не осталось, запись добавлена в [docs/worklog.md](docs/worklog.md), раздел 9.\n\n"
            "В `index.html` есть незакоммиченная правка, сделанная не мной: из блока «Чем горжусь» убрана ссылка «Подробнее о проектах и опыте», а на её месте остался пустой `<p></p>`. В коммит я её не включал. Из-за неё `check-i18n` выдаёт предупреждение, что ключ `home.more` больше нигде не используется; ошибок нет.\n\n"
            "Если ссылку убрали специально, удалить пустой `<p>` и неиспользуемый ключ `home.more` из трёх словарей и закоммитить?"
        ),
        "actions": "git status/diff revealed an unexpected change in index.html; Claude committed only its own files (kk.js, worklog) — commit 45a99fb — and asked before touching the foreign change.",
    },
    {
        "category": "Refactoring (dead code removal)",
        "time": "2026-12-06, ~05:36",
        "prompt": "Да, удали",
        "response": (
            "Удалил пустой `<p></p>` с главной и ключ `home.more` из трёх словарей, закоммитил вместе с твоим удалением ссылки и запушил. `check-i18n` теперь проходит без ошибок и предупреждений, в словарях 147 ключей. Запись в [docs/worklog.md](docs/worklog.md), раздел 10."
        ),
        "actions": "Removed the empty element and the unused key from 3 dictionaries; check-i18n 0 warnings; commit aaf545b.",
    },
    {
        "category": "Review (agentic code review by a sub-agent)",
        "time": "2026-12-06, ~07:18",
        "prompt": "(Prompt written by Claude for an independent reviewer sub-agent — full text in docs/review/agentic-review-raw.md)\n\n"
                  + (ROOT / "docs" / "review" / "agentic-review-raw.md").read_text(encoding="utf-8").split("## Prompt given to the reviewer")[1].split("## Reviewer output (verbatim)")[0].strip().replace("> ", "").replace(">\n", "\n"),
        "response": "(Reviewer output, verbatim — see docs/review/agentic-review-raw.md)\n\n"
                    + (ROOT / "docs" / "review" / "agentic-review-raw.md").read_text(encoding="utf-8").split("## Reviewer output (verbatim)")[1].strip(),
        "actions": "Claude verified every finding against the code (2 wrong line references found), fixed R-02 and R-10, accepted 7, rejected R-03 (HSTS) with reasons — see docs/review/agentic-review.json and report T7.3.",
    },
]


def main():
    evals_file = ROOT / "docs" / "evidence" / "author-evaluations.json"
    evals = json.loads(evals_file.read_text(encoding="utf-8")) if evals_file.exists() else []
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2)

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("TSIS #01 — AI Evidence")
    r.bold = True
    r.font.size = Pt(20)
    for line in ("Sanzhar Saparkhan, KBTU — Software Engineering (instructor Zhomart U. Aldamuratov)",
                 f"Platform / model: {MODEL}",
                 "Session date: 06.12.2026 (one continuous session)"):
        p = doc.add_paragraph(line)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph(
        "Each exchange shows the exact prompt and the exact final text reply of that turn, copied from the session. "
        "Prompts are in Russian as they were typed. Tool calls (file edits, shell commands, browser actions) are not "
        "part of the reply; they are summarised under “Actions” and can be verified in the git history and docs/worklog.md.")

    def label(text):
        p = doc.add_paragraph()
        rr = p.add_run(text)
        rr.bold = True
        rr.font.color.rgb = RGBColor(0x15, 0x4A, 0x9F)

    def mono(text):
        for line in text.split("\n"):
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
            rr = p.add_run(line if line else " ")
            rr.font.name = "Consolas"
            rr.font.size = Pt(8.5)

    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    for i, h in enumerate(("#", "Category", "Time")):
        table.rows[0].cells[i].text = h
    for i, ex in enumerate(EXCHANGES, 1):
        c = table.add_row().cells
        c[0].text, c[1].text, c[2].text = str(i), ex["category"], ex["time"]

    for i, ex in enumerate(EXCHANGES, 1):
        doc.add_page_break()
        doc.add_heading(f"Exchange {i} — {ex['category']}", 1)
        doc.add_paragraph(f"Model: {MODEL}")
        doc.add_paragraph(f"Date / time: {ex['time']}")
        label("Prompt (exact):")
        mono(ex["prompt"])
        label("Response (exact final reply of the turn):")
        mono(ex["response"])
        label("Actions performed in this turn (summary):")
        doc.add_paragraph(ex["actions"])
        label("Author’s evaluation:")
        p = doc.add_paragraph()
        if i <= len(evals):
            p.add_run(evals[i - 1])
        else:
            rr = p.add_run(FILL.format("оценка автора: полезность 1–5, что было верно/неверно, что пришлось исправлять вручную"))
            rr.font.highlight_color = 7

    out = ROOT / "docs" / "03_AI_Evidence.docx"
    doc.save(out)
    print("saved", out, "exchanges:", len(EXCHANGES))


if __name__ == "__main__":
    main()
