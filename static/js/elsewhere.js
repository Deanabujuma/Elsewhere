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

  wireReviewForm(document);
  openOnLoad(document);
})();
