/* Elsewhere front-end enhancements (D19, D23). Plain JS plus htmx events; no other dependencies.
   Everything here is an enhancement: without JS the first hero photo shows still, rows scroll natively,
   cards are plain links to the full page, and the review form opens through ?review=new. */
(() => {
  "use strict";
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const SLIDE_MS = 6500;

  /* ---- Navigation: transparent over the hero, glass once the page scrolls ---- */
  const body = document.body;
  if (body.classList.contains("el-home") || body.classList.contains("el-detail-page")) {
    const onScroll = () => body.classList.toggle("is-scrolled", window.scrollY > 40);
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }
  // An open mobile menu needs the solid bar too, so its links stay readable over the photo.
  const navCollapse = document.getElementById("main-nav");
  if (navCollapse) {
    navCollapse.addEventListener("show.bs.collapse", () => body.classList.add("is-scrolled"));
    navCollapse.addEventListener("hidden.bs.collapse", () => body.classList.toggle("is-scrolled", window.scrollY > 40));
  }

  /* ---- Hero slideshow: crossfade, gentle drift in CSS, progress ticks, pause/play ---- */
  const hero = document.querySelector(".el-hero");
  const toggle = hero && hero.querySelector(".el-hero-toggle");
  if (hero && toggle && hero.querySelector(".el-hero-slide")) {
    const credit = hero.querySelector("#hero-credit");
    const ticks = hero.querySelector(".el-hero-ticks");
    const slides = () => Array.from(hero.querySelectorAll(".el-hero-slide")); // failed images remove themselves
    let index = 0;
    let timer = null;
    let paused = reduceMotion.matches; // reduced motion: start paused; play is still available
    hero.style.setProperty("--el-slide-ms", `${SLIDE_MS}ms`);

    const drawTicks = () => {
      if (!ticks) return;
      ticks.replaceChildren(...slides().map((_, k) => {
        const tick = document.createElement("span");
        tick.className = "el-hero-tick" + (k === index ? " is-active" : "");
        return tick;
      }));
    };
    const show = (n) => {
      const all = slides();
      if (!all.length) return;
      index = (n + all.length) % all.length;
      all.forEach((img, k) => img.classList.toggle("is-active", k === index));
      if (credit) {
        const name = document.createElement("strong");
        name.textContent = all[index].dataset.name;
        credit.replaceChildren(name, ` · ${all[index].dataset.credit}`);
      }
      drawTicks();
    };
    const schedule = () => {
      clearInterval(timer);
      timer = null;
      if (!paused && !document.hidden && slides().length > 1) timer = setInterval(() => show(index + 1), SLIDE_MS);
    };
    const setPaused = (value) => {
      paused = value;
      hero.classList.toggle("is-paused", paused);
      toggle.setAttribute("aria-pressed", String(paused));
      toggle.setAttribute("aria-label", paused ? "Play background slideshow" : "Pause background slideshow");
      drawTicks();
      schedule();
    };
    hero.classList.add("is-animated");
    toggle.hidden = false;
    toggle.addEventListener("click", () => setPaused(!paused));
    document.addEventListener("visibilitychange", schedule); // no hidden-tab timers
    setPaused(paused);
  }

  /* ---- Collections: each row has its own arrows ---- */
  document.querySelectorAll(".el-collection").forEach((section) => {
    const row = section.querySelector(".el-row");
    const [prev, next] = section.querySelectorAll(".el-row-btn");
    if (!row || !prev || !next) return;
    const update = () => {
      const max = row.scrollWidth - row.clientWidth - 2; // sub-pixel slack
      prev.disabled = row.scrollLeft <= 2;
      next.disabled = row.scrollLeft >= max;
    };
    [prev, next].forEach((button) => {
      button.hidden = false;
      button.addEventListener("click", () => {
        row.scrollBy({ left: Number(button.dataset.dir) * row.clientWidth * 0.9, behavior: reduceMotion.matches ? "auto" : "smooth" });
      });
    });
    row.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  });

  /* ---- Dialogs: native modal <dialog> gives the focus trap and Esc; we add the closing
     animation and return focus to whatever opened it. ---- */
  const openers = new WeakMap();
  const openDialog = (dialog, opener) => {
    if (!dialog) return;
    if (dialog.open && !dialog.matches(":modal")) dialog.close(); // rendered open without JS → upgrade to modal
    if (!dialog.open) {
      dialog.classList.remove("is-closing");
      dialog.showModal();
    }
    if (opener) openers.set(dialog, opener);
    const first = dialog.querySelector("input:checked, [autofocus], .el-modal-close");
    if (first) first.focus();
  };
  const closeDialog = (dialog) => {
    if (!dialog || !dialog.open || dialog.classList.contains("is-closing")) return;
    const finish = () => {
      dialog.classList.remove("is-closing");
      dialog.close();
      const opener = openers.get(dialog);
      if (opener && opener.isConnected) opener.focus();
    };
    if (reduceMotion.matches) return finish();
    dialog.classList.add("is-closing");
    dialog.addEventListener("animationend", finish, { once: true });
  };
  document.addEventListener("cancel", (event) => { // Esc: animate closed instead of snapping
    if (event.target.matches && event.target.matches(".el-modal")) {
      event.preventDefault();
      closeDialog(event.target);
    }
  }, true);
  document.addEventListener("click", (event) => {
    const dialog = event.target.closest && event.target.closest("dialog.el-modal");
    if (event.target.matches && event.target.matches("dialog.el-modal")) return closeDialog(event.target); // backdrop
    const closer = event.target.closest("[data-close-dialog]");
    if (closer && dialog) {
      event.preventDefault();
      return closeDialog(dialog);
    }
    const trigger = event.target.closest("[data-open-dialog]");
    if (trigger) {
      const target = document.getElementById(trigger.dataset.openDialog);
      if (target) {
        event.preventDefault();
        openDialog(target, trigger);
      }
    }
  });
  const openOnLoad = (root) => {
    root.querySelectorAll("dialog[data-open-on-load]").forEach((dialog) => {
      dialog.removeAttribute("data-open-on-load");
      openDialog(dialog, document.querySelector(`[data-open-dialog="${dialog.id}"]`));
    });
  };

  /* ---- Quick view: htmx fills #quick-view-content from the card link; we open the dialog ---- */
  const quickView = document.getElementById("quick-view");
  let quickOpener = null;
  document.body.addEventListener("htmx:beforeRequest", (event) => {
    if (event.detail.target && event.detail.target.id === "quick-view-content") quickOpener = event.detail.elt;
  });
  document.body.addEventListener("htmx:responseError", (event) => {
    // A card whose destination just went away: fall back to the full page (which shows a friendly 404).
    if (event.detail.target && event.detail.target.id === "quick-view-content" && event.detail.elt.href) {
      window.location.href = event.detail.elt.href;
    }
  });

  /* ---- Save buttons: keep every control for the same destination in step (cards, rows, quick view).
     The HTMX swap replaces the clicked form, so we remember its parent and whether it had focus. ---- */
  const pendingSave = new Map(); // destination id -> { parent, hadFocus }
  document.body.addEventListener("htmx:beforeRequest", (event) => {
    const form = event.detail.elt;
    if (form.matches && form.matches(".el-save-form")) {
      pendingSave.set(form.dataset.saveFor, { parent: form.parentElement, hadFocus: form.contains(document.activeElement) });
    }
  });
  const applySaved = (id, name, saved) => {
    document.querySelectorAll(`.el-save-form[data-save-for="${id}"] .el-save`).forEach((button) => {
      button.setAttribute("aria-pressed", String(saved));
      button.setAttribute("aria-label", saved ? `Remove ${name} from saved` : `Save ${name}`);
      const text = button.querySelector(".el-save-text");
      if (text) text.textContent = saved ? "Saved" : "Save";
    });
  };
  document.body.addEventListener("htmx:afterSettle", (event) => {
    for (const [id, info] of pendingSave) {
      const fresh = info.parent && info.parent.querySelector(`.el-save-form[data-save-for="${id}"]`);
      if (!fresh) continue;
      pendingSave.delete(id);
      const button = fresh.querySelector(".el-save");
      const saved = button.getAttribute("aria-pressed") === "true";
      applySaved(id, fresh.dataset.name, saved);
      if (info.hadFocus) button.focus(); // keyboard users stay on the heart they pressed
      if (!reduceMotion.matches) {
        button.classList.add("is-popping");
        button.addEventListener("animationend", () => button.classList.remove("is-popping"), { once: true });
      }
      toast(saved ? `Saved ${fresh.dataset.name}` : `Removed ${fresh.dataset.name} from saved`);
    }
  });

  /* ---- Review form: live character count and star hover preview ---- */
  const wireReviewForm = (root) => {
    root.querySelectorAll("[data-count-for]").forEach((counter) => {
      const field = document.getElementById(counter.dataset.countFor);
      if (!field || field.dataset.counted) return;
      field.dataset.counted = "1";
      const update = () => { counter.textContent = field.value.length.toLocaleString(); };
      field.addEventListener("input", update);
      update();
    });
    root.querySelectorAll(".el-star-input").forEach((group) => {
      if (group.dataset.wired) return;
      group.dataset.wired = "1";
      const labels = Array.from(group.querySelectorAll("label"));
      labels.forEach((label, k) => {
        label.addEventListener("mouseenter", () => {
          group.classList.add("is-hovering");
          labels.forEach((l, j) => l.classList.toggle("is-lit", j <= k));
        });
      });
      group.addEventListener("mouseleave", () => group.classList.remove("is-hovering"));
    });
  };

  /* ---- Toast (also announced: role="status") ---- */
  const toastEl = document.getElementById("el-toast");
  let toastTimer = null;
  function toast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.classList.add("is-visible");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("is-visible"), 2600);
  }

  /* ---- htmx swaps ---- */
  document.body.addEventListener("htmx:afterSwap", (event) => {
    const target = event.detail.target;
    if (target && target.id === "quick-view-content") {
      openDialog(quickView, quickOpener);
      return;
    }
    wireReviewForm(document);
    const reviews = document.getElementById("reviews");
    if (reviews) openOnLoad(reviews); // validation errors and Edit re-open the review modal
  });

  /* ---- Floating filter menus (D23 refinement): selects marked data-el-select become an ARIA
     select-only combobox (button + listbox). The native <select> stays in the form, hidden, and
     holds the value, so submission, htmx triggers, and the no-JavaScript fallback are unchanged. ---- */
  const SELECT_ICONS = {
    "": '<circle cx="8" cy="8" r="5.8"/><path d="M10.4 5.6 9.1 9.1 5.6 10.4 6.9 6.9z"/>',
    national_park: '<path d="M8 1.8 3.6 8.6h2.6L3.8 12.4h8.4L9.8 8.6h2.6zM8 12.4v2"/>',
    beach: '<path d="M4.5 9.5a3.5 3.5 0 0 1 7 0M1.8 12.6c1.5 0 1.5 1 3.1 1s1.5-1 3.1-1 1.5 1 3.1 1 1.5-1 3.1-1"/>',
    waterfall: '<path d="M8 2.2c2.6 3 4 5.1 4 7.1a4 4 0 0 1-8 0c0-2 1.4-4.1 4-7.1z"/>',
    hot_spring: '<path d="M5 2.6c-1 1.2 1 2 0 3.4M8 2.2c-1 1.2 1 2 0 3.4M11 2.6c-1 1.2 1 2 0 3.4M2.4 9.8c0 2.2 2.5 3.8 5.6 3.8s5.6-1.6 5.6-3.8z"/>',
    mountain: '<path d="M1.4 13.4 6 5.2l2.5 4.4 2-2.8 4.1 6.6z"/>',
    lake: '<path d="M1.8 6.4c1.5 0 1.5 1 3.1 1s1.5-1 3.1-1 1.5 1 3.1 1 1.5-1 3.1-1M1.8 10.4c1.5 0 1.5 1 3.1 1s1.5-1 3.1-1 1.5 1 3.1 1 1.5-1 3.1-1"/>',
    cave: '<path d="M1.8 13.6V9a6.2 6.2 0 0 1 12.4 0v4.6M6 13.6V11a2 2 0 0 1 4 0v2.6"/>',
    landmark: '<path d="M8 14.2s4.6-4.3 4.6-7.6a4.6 4.6 0 0 0-9.2 0c0 3.3 4.6 7.6 4.6 7.6z"/><circle cx="8" cy="6.6" r="1.6"/>',
    other: '<path d="M8 2v3.2M8 10.8V14M2 8h3.2M10.8 8H14"/>',
    warm: '<circle cx="8" cy="8" r="2.9"/><path d="M8 1.4v1.7M8 12.9v1.7M1.4 8h1.7M12.9 8h1.7M3.3 3.3l1.2 1.2M11.5 11.5l1.2 1.2M3.3 12.7l1.2-1.2M11.5 4.5l1.2-1.2"/>',
    cold: '<path d="M8 1.6v12.8M2.5 4.8l11 6.4M2.5 11.2l11-6.4M6.4 2.9 8 4.4l1.6-1.5M6.4 13.1 8 11.6l1.6 1.5"/>',
    mild: '<path d="M3 13c0-6 4-10 10-10 0 6-4 10-10 10zM3 13l5.5-5.5"/>',
    newest: '<circle cx="8" cy="8" r="5.8"/><path d="M8 4.8V8l2.2 1.5"/>',
    name: '<path d="M5 2.8v10.4M2.6 10.8 5 13.2l2.4-2.4M9.5 4h4M9.5 8h3M9.5 12h2"/>',
    "-name": '<path d="M5 13.2V2.8M2.6 5.2 5 2.8l2.4 2.4M9.5 4h2M9.5 8h3M9.5 12h4"/>',
  };
  const svg = (paths, cls) => `<svg class="${cls}" viewBox="0 0 16 16" aria-hidden="true" focusable="false">${paths}</svg>`;
  const closeOpenSelects = (except) => {
    document.querySelectorAll(".el-select.is-open").forEach((wrap) => { if (wrap !== except) wrap.elClose(false); });
  };
  const enhanceSelect = (select) => {
    const previous = select.closest(".el-select");
    if (previous) previous.replaceWith(select); // an htmx history snapshot: rebuild from the plain select
    select.classList.remove("el-select-native");
    if (!select.id || !select.options.length) return;
    const label = document.querySelector(`label[for="${select.id}"]`);
    if (label && !label.id) label.id = `${select.id}-label`;

    const wrap = document.createElement("div");
    wrap.className = "el-select" + (select.classList.contains("el-glass-select") ? " el-select-glass" : "");
    select.before(wrap);
    // The button reuses the select's own classes, so the closed control looks exactly as before.
    const button = document.createElement("button");
    button.type = "button";
    button.id = `${select.id}-button`;
    button.className = `${select.className} el-select-btn`;
    button.setAttribute("role", "combobox");
    button.setAttribute("aria-haspopup", "listbox");
    button.setAttribute("aria-expanded", "false");
    button.setAttribute("aria-controls", `${select.id}-listbox`);
    if (label) button.setAttribute("aria-labelledby", label.id);
    const valueText = document.createElement("span");
    valueText.className = "el-select-value";
    button.append(valueText);

    const menu = document.createElement("ul");
    menu.id = `${select.id}-listbox`;
    menu.className = "el-select-menu";
    menu.setAttribute("role", "listbox");
    menu.tabIndex = -1;
    if (label) menu.setAttribute("aria-labelledby", label.id);
    const items = Array.from(select.options).map((option, k) => {
      const item = document.createElement("li");
      item.id = `${select.id}-option-${k}`;
      item.className = "el-select-option";
      item.setAttribute("role", "option");
      item.innerHTML = svg(SELECT_ICONS[option.value] || SELECT_ICONS.other, "el-select-icon") +
        '<span class="el-select-text"></span>' + svg('<path d="M3.4 8.6l3 3 6.2-7"/>', "el-select-check");
      item.querySelector(".el-select-text").textContent = option.text;
      item.addEventListener("click", () => { choose(k); close(true); });
      item.addEventListener("pointermove", () => setActive(k, false));
      menu.append(item);
      return item;
    });
    menu.addEventListener("mousedown", (event) => event.preventDefault()); // keep focus on the button
    wrap.append(select, button, menu);
    select.classList.add("el-select-native");

    let active = Math.max(0, select.selectedIndex);
    const sync = () => {
      const k = select.selectedIndex;
      valueText.textContent = k >= 0 ? select.options[k].text : "";
      items.forEach((item, j) => item.setAttribute("aria-selected", String(j === k)));
    };
    const setActive = (k, scroll = true) => {
      active = Math.max(0, Math.min(items.length - 1, k));
      items.forEach((item, j) => item.classList.toggle("is-active", j === active));
      button.setAttribute("aria-activedescendant", items[active].id);
      if (!scroll) return;
      const item = items[active];
      if (item.offsetTop < menu.scrollTop) menu.scrollTop = item.offsetTop - 8;
      else if (item.offsetTop + item.offsetHeight > menu.scrollTop + menu.clientHeight) {
        menu.scrollTop = item.offsetTop + item.offsetHeight - menu.clientHeight + 8;
      }
    };
    const choose = (k) => {
      if (k === select.selectedIndex) return;
      select.selectedIndex = k;
      // defaultSelected keeps the choice in htmx's history snapshot of the page
      Array.from(select.options).forEach((option, j) => { option.defaultSelected = j === k; });
      sync();
      select.dispatchEvent(new Event("change", { bubbles: true })); // htmx: change from:#explore-…
    };
    const isOpen = () => wrap.classList.contains("is-open");
    const open = () => {
      if (isOpen()) return;
      closeOpenSelects(wrap);
      // Prefer opening downward; open upward only when below is cramped and above has more room.
      // The menu's height is capped to the space it opens into, so it never runs off-screen.
      const rect = button.getBoundingClientRect();
      const header = document.querySelector(".el-header");
      const top = header ? header.getBoundingClientRect().bottom : 0;
      const below = window.innerHeight - rect.bottom - 28;
      const above = rect.top - top - 28;
      const up = below < Math.min(menu.scrollHeight, 220) && above > below;
      wrap.classList.toggle("opens-up", up);
      menu.style.maxHeight = `${Math.max(150, Math.min(352, up ? above : below))}px`;
      void menu.offsetWidth; // flush styles so the opening transition always starts from the closed state
      wrap.classList.add("is-open");
      button.setAttribute("aria-expanded", "true");
      setActive(Math.max(0, select.selectedIndex));
    };
    const close = (refocus) => {
      if (!isOpen()) return;
      wrap.classList.remove("is-open");
      button.setAttribute("aria-expanded", "false");
      button.removeAttribute("aria-activedescendant");
      items.forEach((item) => item.classList.remove("is-active"));
      if (refocus) button.focus();
    };
    wrap.elClose = close;

    let typed = "";
    let typedTimer = null;
    const findTyped = (character) => {
      typed += character.toLowerCase();
      clearTimeout(typedTimer);
      typedTimer = setTimeout(() => { typed = ""; }, 600);
      const start = isOpen() ? active : Math.max(0, select.selectedIndex);
      const offset = typed.length === 1 ? 1 : 0; // a single letter cycles to the next match
      for (let n = 0; n < items.length; n += 1) {
        const k = (start + offset + n) % items.length;
        if (select.options[k].text.toLowerCase().startsWith(typed)) return k;
      }
      return -1;
    };

    button.addEventListener("click", (event) => {
      if (event.detail === 0) return; // keyboard-generated clicks are handled in keydown
      if (isOpen()) close(false);
      else open();
    });
    button.addEventListener("keydown", (event) => {
      const { key, altKey } = event;
      const last = items.length - 1;
      if (!isOpen()) {
        if (["ArrowDown", "ArrowUp", "Enter", " "].includes(key)) {
          event.preventDefault();
          open();
        } else if (key === "Home" || key === "End") {
          event.preventDefault();
          open();
          setActive(key === "Home" ? 0 : last);
        } else if (key.length === 1 && !event.ctrlKey && !event.metaKey && !altKey) {
          const k = findTyped(key); // like a native select: typing changes the value while closed
          if (k >= 0) choose(k);
        }
        return;
      }
      if (key === "ArrowDown") { event.preventDefault(); setActive(active + 1); }
      else if (key === "ArrowUp" && altKey) { event.preventDefault(); choose(active); close(false); }
      else if (key === "ArrowUp") { event.preventDefault(); setActive(active - 1); }
      else if (key === "Home") { event.preventDefault(); setActive(0); }
      else if (key === "End") { event.preventDefault(); setActive(last); }
      else if (key === "PageDown") { event.preventDefault(); setActive(active + 10); }
      else if (key === "PageUp") { event.preventDefault(); setActive(active - 10); }
      else if (key === "Enter" || key === " ") { event.preventDefault(); choose(active); close(false); }
      else if (key === "Escape") { event.preventDefault(); event.stopPropagation(); close(false); }
      else if (key === "Tab") { choose(active); close(false); }
      else if (key.length === 1 && !event.ctrlKey && !event.metaKey && !altKey) {
        const k = findTyped(key);
        if (k >= 0) setActive(k);
      }
    });
    button.addEventListener("blur", () => close(false));
    if (label) label.addEventListener("click", (event) => { event.preventDefault(); button.focus(); });
    select.addEventListener("change", sync); // e.g. a form reset or another script
    sync();
  };
  const enhanceSelects = () => document.querySelectorAll("select[data-el-select]").forEach(enhanceSelect);
  document.addEventListener("pointerdown", (event) => {
    if (!event.target.closest(".el-select")) closeOpenSelects(null);
  });
  document.body.addEventListener("htmx:beforeHistorySave", () => closeOpenSelects(null));
  document.body.addEventListener("htmx:historyRestore", enhanceSelects);

  wireReviewForm(document);
  openOnLoad(document);
  enhanceSelects();
})();
