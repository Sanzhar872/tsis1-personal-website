/*
 * main.js — mobile navigation and scroll reveal animations.
 * No inline handlers; everything is attached here.
 */
(function () {
  "use strict";

  var root = document.documentElement;
  root.classList.remove("no-js");
  root.classList.add("js");

  /* ---------- Mobile navigation ---------- */
  function initNav() {
    var toggle = document.querySelector(".nav-toggle");
    var nav = document.getElementById("site-nav");
    if (!toggle || !nav) return;

    var desktop = window.matchMedia("(min-width: 768px)");

    function label(isOpen) {
      var key = isOpen ? "common.menuClose" : "common.menuOpen";
      var text = window.SiteI18n && window.SiteI18n.t(key);
      if (text) toggle.setAttribute("aria-label", text);
      // Keep the declarative attribute in sync so i18n re-renders stay correct.
      toggle.setAttribute("data-i18n-attr", "aria-label:" + key);
    }

    function setOpen(isOpen, returnFocus) {
      toggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
      nav.classList.toggle("is-open", isOpen);
      label(isOpen);
      if (!isOpen && returnFocus) toggle.focus();
    }

    toggle.addEventListener("click", function () {
      var isOpen = toggle.getAttribute("aria-expanded") === "true";
      setOpen(!isOpen, false);
      if (!isOpen) {
        var first = nav.querySelector("a");
        if (first) first.focus();
      }
    });

    // Escape closes the menu and returns focus to the burger.
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && toggle.getAttribute("aria-expanded") === "true") {
        setOpen(false, true);
      }
    });

    // Click outside the header closes the menu.
    document.addEventListener("click", function (event) {
      if (toggle.getAttribute("aria-expanded") !== "true") return;
      if (!event.target.closest(".site-header")) setOpen(false, false);
    });

    // Tabbing out of the open menu closes it.
    nav.addEventListener("focusout", function (event) {
      if (desktop.matches) return;
      var next = event.relatedTarget;
      if (next && !nav.contains(next) && next !== toggle) setOpen(false, false);
    });

    // Reset state when switching to the desktop layout.
    var onChange = function (e) { if (e.matches) setOpen(false, false); };
    if (desktop.addEventListener) desktop.addEventListener("change", onChange);
    else if (desktop.addListener) desktop.addListener(onChange);

    document.addEventListener("i18n:change", function () {
      label(toggle.getAttribute("aria-expanded") === "true");
    });
  }

  /* ---------- Scroll reveal ---------- */
  function initReveal() {
    var items = document.querySelectorAll(".reveal");
    var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (reduced || !("IntersectionObserver" in window)) {
      for (var i = 0; i < items.length; i++) items[i].classList.add("is-visible");
      return;
    }

    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });

    for (var j = 0; j < items.length; j++) observer.observe(items[j]);
  }

  function init() {
    initNav();
    initReveal();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
