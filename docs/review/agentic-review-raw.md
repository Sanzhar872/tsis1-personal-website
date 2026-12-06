# Agentic code review — raw output of the reviewer sub-agent

- Date: 2026-12-06
- Reviewer: Claude sub-agent (general-purpose, fresh context, read-only), launched from Claude Code (Claude Opus 5.5)
- Decisions taken on these findings: see `agentic-review.json` and report section T7.3.

## Prompt given to the reviewer

> You are an independent code reviewer. Review the static personal website in C:\Users\SANJAR\Desktop\uni\se\tsis1 (plain HTML/CSS/vanilla JS, deployed on InfinityFree Apache). Do NOT modify any files — read only.
>
> Read: docs/initial-prompt.md (the spec, in Russian: FR-01..FR-10, NFR-01..NFR-07, AC-01..AC-08), AGENTS.md, all 6 *.html files, .htaccess, assets/css/style.css, assets/js/main.js, assets/js/i18n.js, assets/js/i18n/{kk,ru,en}.js, tools/check-i18n.js, tests/e2e.py.
>
> Review four areas: (1) requirements conformance vs the spec, (2) security (.htaccess headers/CSP/redirect, XSS surface in i18n.js, external links, secrets, data leakage), (3) accessibility (WCAG 2.1 AA: semantics, names, focus, keyboard, contrast, reduced motion, lang attributes), (4) maintainability (duplication, conventions, testability, docs).
>
> For each finding give: ID (R-01...), area, severity (high/medium/low/info), exact file:line evidence (quote the line), what is wrong and why, and a concrete suggested fix. Only report things you verified by reading the code — no speculation; if something is fine, do not invent a problem. Aim for 6–12 findings, most important first. Be concise: max ~900 words total. Return the findings as a markdown table plus 1–2 sentence notes where needed.

## Reviewer output (verbatim)

## Code review of tsis1 (read-only; no files were changed)

`node tools/check-i18n.js` passes with 0 errors and 0 warnings. I found no high-severity problems. The header and footer are currently identical on the five main pages, and each of the six pages has exactly one `<h1>`.

| ID | Area | Sev | Evidence | Problem and why | Suggested fix |
|---|---|---|---|---|---|
| R-01 | Requirements (FR-04) | medium | `projects.html:100-105`: the Cinema Web `<dl class="facts">` has only `proj.label.role`. `docs/worklog.md:15`: "строка «Стек» … **не выводится**" | Spec §4 says each card shows name, role, stack and demo link. Card 3 has no stack. The worklog records this as an open item for the author to check. | Get the real stack from the author or the teammate's repo. Add `proj.p3.stack` to all 3 dictionaries and a `<div><dt>Стек</dt><dd class="stack">` row. |
| R-02 | Maintainability / testability | medium | `AGENTS.md` Verification names only `node tools/check-i18n.js`. README has no mention of `tests/`. `tests/e2e.py:30` `BASE = … else "https://sanzhar-saparkhan.infinityfree.io"` | The 18-test acceptance suite (Playwright, optional axe and Lighthouse) is not documented anywhere, so other people and agents won't run it. By default it only targets the live site. T10–T12 (404, redirect, headers) need Apache and `.htaccess`, so a local run fails them. | Add the run command, its dependencies and the `base_url` argument to README and AGENTS.md. Say which tests need the live host. |
| R-03 | Security | low | `.htaccess:252-257` has an HTTP→HTTPS 301, but there is no `Strict-Transport-Security` in the headers block at `.htaccess:260-267` | The redirect alone leaves every first plain-HTTP request open to downgrade or SSL-strip. HSTS is the standard complement. (NFR-05 does not require it.) | `Header always set Strict-Transport-Security "max-age=31536000"`. Leave out `includeSubDomains`/`preload` because this is a shared InfinityFree subdomain. |
| R-04 | Security / docs accuracy | low | `.htaccess:272` `RewriteRule ^(tools\|docs)(/\|$) - [F,L]`, `:273` `^(README\|AGENTS)\.md$`. `README.md:68`: "если они всё же попадут на сервер, `.htaccess` закрывает к ним доступ" | `tests/`, `.claude/` (`launch.json`), `*.zip` and `.gitignore` are not blocked. If someone uploads the whole repo by FTP, they would be served. The deploy zip excludes them, so the risk is low, but the README overstates the protection. | Extend the rules to `^(tools\|docs\|tests\|\.claude)(/\|$)` and `\.(md\|py\|zip)$`, or narrow the README claim. |
| R-05 | Requirements / privacy | low | `index.html:91` (all 6 pages): `<span data-i18n="footer.note">Без cookies и аналитики.</span>`. `contact.html:79`: "Хостинг InfinityFree может устанавливать собственную техническую cookie". `tests/e2e.py:449` allows `__test` | The footer makes an absolute claim that the privacy statement and the tests contradict. Visitors do receive a cookie. | Rephrase `footer.note` in all 3 dictionaries, e.g. "Сайт не ставит cookies и не использует аналитику." |
| R-06 | Accessibility (1.3.1 / 2.4.6) | low | `contact.html:55` `<section class="section reveal">`, with no heading and no `aria-labelledby` | The page's main content (the profile links) has no heading. Screen-reader heading navigation jumps from the h1 straight to "Заявление о приватности". Every other section on the site has a labelled h2. | Add `<h2 id="profiles-title" class="section-title" data-i18n="contact.profiles.title">` and `aria-labelledby="profiles-title"`. |
| R-07 | Accessibility | low | `education.html:55` `aria-labelledby="uni-title"` points to the `<span id="uni-title">` inside the card link (`:60`). The section's own `<h2>` at `:56` has no id. Same pattern at `:83/:87` for the school. | The region gets the institution name instead of its visible heading ("Университет"/"Школа"), which is inconsistent with the other pages. | Give each h2 an id and point `aria-labelledby` at it. |
| R-08 | Maintainability | low | `AGENTS.md:34` "Shared header and footer are copied into every page; when you change one, change all six." | Six copies are kept in sync by hand. Nothing would catch drift, e.g. a missing `data-i18n-attr` on one page. | Add a check to `tools/check-i18n.js` (or a sibling script) that compares the header and footer blocks across pages. Ignore `aria-current` and the `/` prefix used by 404.html. |
| R-09 | Maintainability | info | `style.css:142-152` `.visually-hidden` is not used in any HTML or JS. `:272-282` re-implements it for `.brand-name`. `:519-533` `.avatar` keeps `display:grid`, a gradient, `font-size` and `letter-spacing` from the removed `<div>` placeholder. | This is dead or duplicated CSS. | Apply `.visually-hidden` through the media query (or delete it), and drop the placeholder props from `.avatar`. |
| R-10 | Testability | info | `tools/check-i18n.js:28` `const JS_ONLY_KEYS = new Set(["common.menuClose"]);` | The JS-only key list is hard-coded and never checked against `main.js` (`:21` uses `common.menuClose` and `common.menuOpen`). If someone renames the key in `main.js`, the button silently loses its label and the checker stays green. | Scan `assets/js/*.js` for `t("…")` and `"common.…"` literals instead of hard-coding the list. |

**Notes:**
- **i18n.js and XSS:** I checked for XSS in i18n.js and found nothing to report. Dictionary values only go through `textContent` (`i18n.js:73`) and `setAttribute` (`:90`). `?lang` is whitelisted (`:52`), and `decorateLinks` only inserts the whitelisted `current`.
- **Headers, CSP and links:** The CSP has no `'unsafe-inline'`, there are no inline handlers or styles, and every external link has `target="_blank" rel="noopener noreferrer"` plus a "new tab" `aria-label` that starts with the visible text (WCAG 2.5.3).
- **Focus, motion and contrast:** Focus rings (`:focus-visible`, including the card `::after` ring), the skip link, Escape returning focus to the burger, and the reduced-motion handling in both CSS and JS are correct. The token contrast values I checked pass AA in both themes.
- **Photo vs. spec:** Spec §4 says not to add a photo yet, but `index.html:51` uses `Sanzhik.jpg`. `docs/worklog.md:54` records this as the author's own change, so I did not count it as a violation.

Files reviewed (all in `C:\Users\SANJAR\Desktop\uni\se\tsis1\`): `.htaccess`, `index.html`, `education.html`, `projects.html`, `about.html`, `contact.html`, `404.html`, `assets\css\style.css`, `assets\js\main.js`, `assets\js\i18n.js`, `assets\js\i18n\{kk,ru,en}.js`, `tools\check-i18n.js`, `tests\e2e.py`, `AGENTS.md`, `docs\initial-prompt.md`.
