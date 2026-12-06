#!/usr/bin/env node
/*
 * check-i18n.js — validates the kk / ru / en dictionaries.
 *
 * Usage:  node tools/check-i18n.js
 *
 * Errors (exit code 1):
 *   - a dictionary fails to load or is missing
 *   - key sets differ between dictionaries
 *   - empty / non-string values
 *   - a key used in HTML (data-i18n / data-i18n-attr) or site JS is missing from dictionaries
 *   - skip link, header or footer differ between pages (shared layout drift)
 * Warnings (exit code 0):
 *   - Russian fallback text in HTML differs from ru.js
 *   - dictionary keys never used in HTML (may be used from JS)
 *
 * No dependencies: only Node's built-in fs, path and vm modules.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.resolve(__dirname, "..");
const DICT_DIR = path.join(ROOT, "assets", "js", "i18n");
const LANGS = ["kk", "ru", "en"];
const JS_DIR = path.join(ROOT, "assets", "js");

let errors = 0;
let warnings = 0;
const error = (msg) => { errors++; console.error("  ERROR  " + msg); };
const warn = (msg) => { warnings++; console.warn("  WARN   " + msg); };

/* ---------- Load dictionaries in a sandbox ---------- */
function loadDictionaries() {
  const sandbox = { window: {} };
  vm.createContext(sandbox);
  const dicts = {};
  for (const lang of LANGS) {
    const file = path.join(DICT_DIR, lang + ".js");
    if (!fs.existsSync(file)) {
      error(`missing dictionary file ${path.relative(ROOT, file)}`);
      continue;
    }
    try {
      vm.runInContext(fs.readFileSync(file, "utf8"), sandbox, { filename: file });
    } catch (e) {
      error(`${lang}.js failed to load: ${e.message}`);
      continue;
    }
    const dict = sandbox.window.I18N && sandbox.window.I18N[lang];
    if (!dict || typeof dict !== "object") {
      error(`${lang}.js does not define window.I18N.${lang}`);
      continue;
    }
    dicts[lang] = dict;
  }
  return dicts;
}

/* ---------- Compare keys and values ---------- */
function checkDictionaries(dicts) {
  const all = new Set();
  for (const lang of Object.keys(dicts)) Object.keys(dicts[lang]).forEach((k) => all.add(k));

  for (const lang of Object.keys(dicts)) {
    const keys = new Set(Object.keys(dicts[lang]));
    for (const key of all) {
      if (!keys.has(key)) error(`${lang}: missing key "${key}"`);
    }
    for (const [key, value] of Object.entries(dicts[lang])) {
      if (typeof value !== "string") error(`${lang}: "${key}" is not a string`);
      else if (value.trim() === "") error(`${lang}: "${key}" is empty`);
    }
  }
  return all;
}

/* ---------- Scan HTML for used keys ---------- */
function decodeEntities(s) {
  return s
    .replace(/&nbsp;/g, " ")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&amp;/g, "&");
}

const norm = (s) => s.replace(/\s+/g, " ").trim();

function checkHtml(dicts, allKeys) {
  const used = new Set();
  const htmlFiles = fs.readdirSync(ROOT).filter((f) => f.endsWith(".html"));
  const ru = dicts.ru || {};

  for (const file of htmlFiles) {
    const html = fs.readFileSync(path.join(ROOT, file), "utf8");

    // data-i18n="key" ... >fallback</tag>
    const textRe = /<([a-z][a-z0-9]*)\b[^>]*?\sdata-i18n="([^"]+)"[^>]*>([\s\S]*?)<\/\1>/gi;
    let m;
    while ((m = textRe.exec(html))) {
      const key = m[2];
      used.add(key);
      if (!allKeys.has(key)) {
        error(`${file}: data-i18n key "${key}" not found in dictionaries`);
        continue;
      }
      const fallback = norm(decodeEntities(m[3]));
      if (/<[a-z]/i.test(fallback)) {
        error(`${file}: element with data-i18n="${key}" contains markup (would be overwritten)`);
      } else if (ru[key] !== undefined && fallback !== norm(ru[key])) {
        warn(`${file}: fallback for "${key}" differs from ru.js\n           html: ${fallback}\n           ru  : ${norm(ru[key])}`);
      }
    }

    // data-i18n-attr="attr:key;attr:key"
    const attrRe = /data-i18n-attr="([^"]+)"/g;
    while ((m = attrRe.exec(html))) {
      for (const pair of m[1].split(";")) {
        const [attr, key] = pair.split(":").map((s) => (s || "").trim());
        if (!attr || !key) {
          error(`${file}: malformed data-i18n-attr "${m[1]}"`);
          continue;
        }
        used.add(key);
        if (!allKeys.has(key)) error(`${file}: data-i18n-attr key "${key}" not found in dictionaries`);
      }
    }
  }

  // Keys referenced from site JavaScript (e.g. main.js burger labels) are found by
  // scanning string literals that look like dictionary keys — no hard-coded list.
  const jsFiles = fs.readdirSync(JS_DIR).filter((f) => f.endsWith(".js")).map((f) => path.join(JS_DIR, f));
  for (const file of jsFiles) {
    const src = fs.readFileSync(file, "utf8");
    const lit = /["']([a-z][A-Za-z0-9]*(?:\.[A-Za-z0-9]+)+)["']/g;
    let m;
    while ((m = lit.exec(src))) {
      if (allKeys.has(m[1])) used.add(m[1]);
      else if (/^(common|nav|footer|meta|home|edu|proj|exp|about|contact|privacy|notFound)\./.test(m[1]))
        error(`${path.relative(ROOT, file)}: key "${m[1]}" not found in dictionaries`);
    }
  }

  for (const key of allKeys) {
    if (!used.has(key)) warn(`key "${key}" is not used in any HTML or JS file`);
  }
  return htmlFiles.length;
}

/* ---------- Shared layout: header and footer must be identical on every page ---------- */
function extractBlock(html, startTag, endTag) {
  const start = html.indexOf(startTag);
  if (start === -1) return null;
  const end = html.indexOf(endTag, start);
  return end === -1 ? null : html.slice(start, end + endTag.length);
}

function normalizeLayout(block) {
  return block
    .replace(/ aria-current="page"/g, "")   // differs per page by design
    .replace(/(href|src)="\//g, '$1="')     // 404.html uses root-absolute paths
    .replace(/\s+/g, " ")
    .trim();
}

function checkLayout() {
  const pages = fs.readdirSync(ROOT).filter((f) => f.endsWith(".html"));
  const blocks = [
    ["skip link", '<a class="skip-link"', "</a>"],
    ["header", '<header class="site-header">', "</header>"],
    ["footer", '<footer class="site-footer">', "</footer>"],
  ];
  const reference = "index.html";
  const refHtml = fs.readFileSync(path.join(ROOT, reference), "utf8");
  for (const [name, start, end] of blocks) {
    const ref = extractBlock(refHtml, start, end);
    if (!ref) { error(`${reference}: ${name} not found`); continue; }
    for (const page of pages) {
      if (page === reference) continue;
      const html = fs.readFileSync(path.join(ROOT, page), "utf8");
      const block = extractBlock(html, start, end);
      if (!block) error(`${page}: ${name} not found`);
      else if (normalizeLayout(block) !== normalizeLayout(ref))
        error(`${page}: ${name} differs from ${reference} (shared layout must be identical on all pages)`);
    }
  }
  // exactly one aria-current="page" per page header (404 has none)
  for (const page of pages) {
    const html = fs.readFileSync(path.join(ROOT, page), "utf8");
    const header = extractBlock(html, '<header class="site-header">', "</header>") || "";
    const current = (header.match(/aria-current="page"/g) || []).length;
    const expected = page === "404.html" ? 0 : 1;
    if (current !== expected) error(`${page}: ${current} aria-current links in header, expected ${expected}`);
  }
  return pages.length;
}

/* ---------- Run ---------- */
console.log("Checking i18n dictionaries…");
const dicts = loadDictionaries();
const allKeys = checkDictionaries(dicts);
const pages = checkHtml(dicts, allKeys);
checkLayout();

console.log(
  `\n${Object.keys(dicts).length} dictionaries, ${allKeys.size} keys, ${pages} HTML files — ` +
  `${errors} error(s), ${warnings} warning(s).`
);
if (errors > 0) {
  console.error("i18n check FAILED");
  process.exit(1);
}
console.log("i18n check passed");
