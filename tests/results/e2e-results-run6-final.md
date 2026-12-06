# E2E results — https://sanzhar-saparkhan.infinityfree.io

Run: 2026-12-06T08:36:23 → 2026-12-06T08:38:21  
Summary: {'PASS': 19, 'FAIL': 0, 'SKIPPED': 0}

| ID | Requirement | Test | Result |
|---|---|---|---|
| T01 | AC-01 / FR-01 | Name, university and one-line intro visible without scrolling (1440 and 375 px) | **PASS** |
| T02 | AC-02 / FR-08 | KZ switches lang, title and every translated node; user stays on the same page (6 pages) | **PASS** |
| T03 | AC-03 / FR-08 | EN choice survives navigation to another page and reload (localStorage) | **PASS** |
| T04 | FR-08 | ?lang=kk is applied and stored; an unsupported ?lang is ignored | **PASS** |
| T05 | AC-04 / FR-02 / FR-03 | Education: KBTU, major, school, 5 courses with descriptions, no grades | **PASS** |
| T06 | AC-05 / FR-04 | Each 'Demo' opens the project in a new tab over HTTPS; Cinema Web marked as team project | **PASS** |
| T07 | AC-06 / FR-09 / NFR-01 | 375 px: burger shows all 5 items, Escape closes; no horizontal scroll on any page (375 and 320 px) | **PASS** |
| T08 | AC-07 / FR-07 / NFR-04 | Contact: GitHub + LinkedIn + privacy statement; no phone, e-mail or address | **PASS** |
| T09 | AC-08 / NFR-02 | First Tab = visible skip link -> main; every focusable element shows a focus ring | **PASS** |
| T10 | FR-10 / NFR-05 | Unknown URLs (flat and nested) return HTTP 404 with the styled custom page | **PASS** |
| T11 | NFR-05 | http:// request ends on https:// | **PASS** |
| T12 | NFR-05 | Security headers present on the live site (nosniff, X-Frame-Options, Referrer-Policy, CSP) | **PASS** |
| T13 | NFR / UTF-8 | Kazakh letters render correctly on the hosting (UTF-8, no mojibake) | **PASS** |
| T14 | NFR-05 / FR-09 | All external links use target=_blank + rel=noopener noreferrer; no broken internal links | **PASS** |
| T15 | NFR-02 | axe-core (WCAG 2.1 A/AA + best practices): 0 violations on 6 pages x 3 languages | **PASS** |
| T16 | NFR-02 | Dark theme (prefers-color-scheme: dark): no WCAG AA colour-contrast violations | **PASS** |
| T17 | NFR-03 / NFR-04 | Home page < 500 KB, no third-party requests, only 'lang' in localStorage, no site cookies | **PASS** |
| T18 | NFR-03 / NFR-02 | Lighthouse on the live home page: all four categories >= 90 (mobile and desktop) | **PASS** |
| T19 | NFR-05 / NFR-04 | Repository/dev files are denied (403) even if uploaded by mistake; site assets stay public | **PASS** |
