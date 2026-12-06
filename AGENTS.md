# AGENTS.md — instructions for AI coding agents

This repository is the personal website of **Sanzhar Saparkhan** (KBTU student), built for the course assignment TSIS #01 (Software Engineering). The full original brief is in [`docs/initial-prompt.md`](docs/initial-prompt.md); the decision log is in [`docs/worklog.md`](docs/worklog.md).

## Scope

- Static multi-page site: `index`, `education`, `projects`, `about`, `contact`, `404`.
- Three languages: Kazakh (`kk`), Russian (`ru`, default), English (`en`).
- Hosting: InfinityFree (Apache + PHP, **no Node.js on the server, no build step**). The site must also work when `index.html` is opened directly from disk.

## Hard rules — never do this

1. **Do not invent facts** about the author: biography, grades, awards, employers, dates, numbers, skills or stack. Use only `docs/initial-prompt.md`, the decisions in `docs/worklog.md`, or what the author tells you. If something is missing, ask.
2. **Do not publish personal data:** phone number, home address, student ID, grades, documents, email, or the business's revenue or other financial data. Professional profiles (GitHub, LinkedIn) are the only contacts.
3. **The sales growth figure (≈50–80% since June 2026)** must always be worded as the author's *approximate estimate*, and must mention that part of the growth came from a new shipment of parts.
4. **Cinema Web** must always be labelled as a team course project at KBTU (badge `proj.badge.team`). The author's contribution: backend and the 3D Hall feature.
5. **No dependencies:** no frameworks, npm packages, bundlers, CDNs, web fonts, analytics or trackers. No `fetch()` for translations.
6. **No inline JavaScript or CSS:** no `onclick=`, no `<script>` bodies, no `style=` attributes. The CSP in `.htaccess` (`script-src 'self'; style-src 'self'`) would block them.
7. **No secrets** in the repository.

## Code conventions

- HTML5, semantic tags (`header`, `nav`, `main`, `section`, `article`, `footer`), exactly **one `<h1>` per page**.
- Every user-visible string is in `assets/js/i18n/{kk,ru,en}.js`, and the three dictionaries have the **same key set**.
  - Text: `data-i18n="key"`. The element contains only plain Russian fallback text, identical to `ru.js`.
  - Attributes: `data-i18n-attr="aria-label:key;title:key2"`, also used for `<meta name="description">` (`content:`).
  - Key naming: `section.subsection.name` (e.g. `proj.p2.desc`).
- Colours, spacing and fonts come only from CSS custom properties in `:root` of `assets/css/style.css`. Keep WCAG AA contrast in both themes.
- Mobile-first CSS; the menu breakpoint is `768px`. Everything must work at 320 px with no horizontal scroll.
- Animations only add to the page (the `.reveal` class) and must respect `prefers-reduced-motion`.
- External links: `target="_blank" rel="noopener noreferrer"` plus an `aria-label` saying the link opens in a new tab.
- Code comments in English. Commits are small and use Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`).
- `404.html` uses root-absolute paths (`/assets/...`). All other pages use relative paths.
- Shared header and footer are copied into every page; when you change one, change all six.

## Verification

Run before every commit:

```bash
node tools/check-i18n.js
```

It must print `i18n check passed` with **0 errors** (warnings should also be fixed).

After every deployment, run the acceptance suite against the live site (see README, “Автотесты”):

```bash
AXE_JS=... LIGHTHOUSE=... python tests/e2e.py https://sanzhar-saparkhan.infinityfree.io
```

All 19 tests must be PASS. T10–T12 need the real Apache host, so they fail on a local static server. Never mark a failing or skipped test as passed: record the defect, fix it, re-deploy and re-run. Then check manually in a browser: switch languages on each page, use the 375 px mobile menu, navigate with Tab, and try both light and dark themes.

## Acceptance criteria

### Functional requirements
- **FR-01** Home page with an introduction and a language switcher.
- **FR-02** Education page: KBTU, major, school.
- **FR-03** List of completed courses with descriptions.
- **FR-04** Projects page with cards and links to demos.
- **FR-05** Work experience block (auto parts yard).
- **FR-06** Page with interests, languages and extracurricular activities.
- **FR-07** Contact page with professional links and a privacy statement.
- **FR-08** kk/ru/en switching on every page, with the choice saved.
- **FR-09** Navigation between all pages plus a mobile menu.
- **FR-10** 404 page.

### Non-functional requirements
- **NFR-01** Responsive from 320 px to 1920 px, mobile-first.
- **NFR-02** Accessibility: semantic tags, one h1, alt texts, visible focus, skip link, WCAG AA contrast, keyboard navigation.
- **NFR-03** Performance: no heavy libraries, page weight < 500 KB, Lighthouse Performance ≥ 90.
- **NFR-04** Privacy: no personal identifiers, grades or business finances.
- **NFR-05** Security: no secrets, no inline `onclick`, `.htaccess` with HTTP→HTTPS redirect, `ErrorDocument 404`, headers X-Content-Type-Options, Referrer-Policy, X-Frame-Options.
- **NFR-06** Maintainability: content separated from markup (i18n dictionaries), CSS variables, clear folder structure, English comments.
- **NFR-07** Compatibility: latest Chrome, Firefox, Safari, Edge.

### User stories / acceptance criteria
- **AC-01** Given I opened the home page, When it has loaded, Then I see the name, the university and one sentence about the author without scrolling.
- **AC-02** Given I am on any page, When I press "KZ", Then all text, the title and `lang` switch to Kazakh and I stay on the same page.
- **AC-03** Given I chose EN, When I go to another page or reload, Then the site stays in English.
- **AC-04** Given I opened education.html, When I read the page, Then I see KBTU, the major, the school and 5 courses with descriptions, without grades.
- **AC-05** Given I am on projects.html, When I press "Demo", Then the project opens in a new tab over HTTPS.
- **AC-06** Given a 375 px wide screen, When I open the menu, Then all items are reachable and there is no horizontal scroll.
- **AC-07** Given I am on contact.html, When I look at the contacts, Then I see GitHub, LinkedIn and the privacy statement, but no phone or address.
- **AC-08** Given I press Tab, When I move through the page, Then focus is always visible and the skip link leads to the main content.
