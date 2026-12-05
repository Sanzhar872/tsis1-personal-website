/*
 * i18n.js — language switching for kk / ru / en.
 *
 * Dictionaries are plain JS files (assets/js/i18n/*.js) that register
 * themselves on window.I18N, so the site works from file:// without fetch().
 *
 * Markup conventions:
 *   data-i18n="key"                 -> element.textContent = dict[key]
 *   data-i18n-attr="attr:key;..."   -> element.setAttribute(attr, dict[key])
 *   <title data-i18n="...">         -> document title
 *   <meta name="description" data-i18n-attr="content:...">
 *   <button data-lang="kk|ru|en">   -> language switcher buttons
 *
 * Language priority: ?lang= query param > localStorage > default (ru).
 */
(function () {
  "use strict";

  var SUPPORTED = ["kk", "ru", "en"];
  var DEFAULT_LANG = "ru";
  var STORAGE_KEY = "lang";
  var dictionaries = window.I18N || {};
  var storageWorks = true;
  var current = DEFAULT_LANG;

  function isSupported(lang) {
    return SUPPORTED.indexOf(lang) !== -1;
  }

  function readStored() {
    try {
      return window.localStorage.getItem(STORAGE_KEY);
    } catch (e) {
      storageWorks = false;
      return null;
    }
  }

  function store(lang) {
    try {
      window.localStorage.setItem(STORAGE_KEY, lang);
      storageWorks = true;
    } catch (e) {
      // Private mode or blocked storage: fall back to ?lang= links.
      storageWorks = false;
    }
  }

  function readQuery() {
    try {
      var value = new URLSearchParams(window.location.search).get("lang");
      return isSupported(value) ? value : null;
    } catch (e) {
      return null;
    }
  }

  /* Look up a key; returns null when missing so the Russian fallback stays. */
  function t(key, lang) {
    var dict = dictionaries[lang || current];
    if (dict && Object.prototype.hasOwnProperty.call(dict, key)) {
      return dict[key];
    }
    return null;
  }

  function translateText(root) {
    var nodes = root.querySelectorAll("[data-i18n]");
    for (var i = 0; i < nodes.length; i++) {
      var key = nodes[i].getAttribute("data-i18n");
      var value = t(key);
      if (value !== null) {
        nodes[i].textContent = value;
      } else if (window.console) {
        console.warn("[i18n] missing key '" + key + "' for '" + current + "'");
      }
    }
  }

  function translateAttributes(root) {
    var nodes = root.querySelectorAll("[data-i18n-attr]");
    for (var i = 0; i < nodes.length; i++) {
      var pairs = nodes[i].getAttribute("data-i18n-attr").split(";");
      for (var j = 0; j < pairs.length; j++) {
        var pair = pairs[j].split(":");
        if (pair.length !== 2) continue;
        var attr = pair[0].trim();
        var value = t(pair[1].trim());
        if (attr && value !== null) {
          nodes[i].setAttribute(attr, value);
        }
      }
    }
  }

  function updateSwitcher() {
    var buttons = document.querySelectorAll("[data-lang]");
    for (var i = 0; i < buttons.length; i++) {
      var pressed = buttons[i].getAttribute("data-lang") === current;
      buttons[i].setAttribute("aria-pressed", pressed ? "true" : "false");
    }
  }

  /* Keep ?lang= in the address bar in sync if the visitor arrived with it. */
  function syncUrl() {
    if (!window.history || !window.history.replaceState) return;
    try {
      var url = new URL(window.location.href);
      if (url.searchParams.has("lang") || !storageWorks) {
        url.searchParams.set("lang", current);
        window.history.replaceState(null, "", url.toString());
      }
    } catch (e) {
      /* file:// URLs in old browsers — ignore */
    }
  }

  /* If localStorage is unavailable, carry the language through internal links. */
  function decorateLinks() {
    if (storageWorks) return;
    var links = document.querySelectorAll("a[href]");
    for (var i = 0; i < links.length; i++) {
      var href = links[i].getAttribute("href");
      if (!href || /^(https?:|mailto:|tel:|#)/i.test(href)) continue;
      var parts = href.split("#");
      var base = parts[0].replace(/([?&])lang=[^&]*&?/, "$1").replace(/[?&]$/, "");
      var sep = base.indexOf("?") === -1 ? "?" : "&";
      links[i].setAttribute("href", base + sep + "lang=" + current + (parts[1] ? "#" + parts[1] : ""));
    }
  }

  function apply(lang) {
    if (!isSupported(lang) || !dictionaries[lang]) lang = DEFAULT_LANG;
    current = lang;
    document.documentElement.setAttribute("lang", lang);
    translateText(document);
    translateAttributes(document);
    updateSwitcher();
    syncUrl();
    decorateLinks();
    document.dispatchEvent(new CustomEvent("i18n:change", { detail: { lang: lang } }));
  }

  function setLang(lang) {
    if (!isSupported(lang)) return;
    store(lang);
    apply(lang);
  }

  function onSwitcherClick(event) {
    var target = event.target.closest ? event.target.closest("[data-lang]") : null;
    if (!target) return;
    event.preventDefault();
    setLang(target.getAttribute("data-lang"));
  }

  function init() {
    var fromQuery = readQuery();
    var initial = fromQuery || readStored() || DEFAULT_LANG;
    if (!isSupported(initial)) initial = DEFAULT_LANG;
    if (fromQuery) store(fromQuery);
    apply(initial);
    document.addEventListener("click", onSwitcherClick);
  }

  // Public API used by main.js (e.g. translated burger labels).
  window.SiteI18n = {
    t: t,
    setLang: setLang,
    getLang: function () { return current; }
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
