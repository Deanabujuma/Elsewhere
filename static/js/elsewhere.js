/* Elsewhere: hero slideshow and collection arrows (D19). Plain JS, no dependencies.
   Everything here is an enhancement: without JS the first hero photo shows still and rows scroll natively. */
(() => {
  "use strict";
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  /* ---- Hero slideshow: crossfade every 5 s, Ken Burns drift in CSS, pause/play button ---- */
  const hero = document.querySelector(".el-hero");
  const toggle = hero && hero.querySelector(".el-hero-toggle");
  if (hero && toggle && hero.querySelector(".el-hero-slide")) {
    const credit = hero.querySelector("#hero-credit");
    const slides = () => Array.from(hero.querySelectorAll(".el-hero-slide")); // live: failed images remove themselves
    let index = 0;
    let timer = null;
    // Respect reduced-motion: start paused; the visitor can still press play (crossfade only, no zoom).
    let paused = reduceMotion.matches;

    const show = (n) => {
      const all = slides();
      if (!all.length) return;
      index = (n + all.length) % all.length;
      all.forEach((img, k) => img.classList.toggle("is-active", k === index));
      if (credit) credit.textContent = `${all[index].dataset.name} · ${all[index].dataset.credit}`;
    };
    const schedule = () => {
      clearInterval(timer);
      timer = null;
      if (!paused && !document.hidden && slides().length > 1) {
        timer = setInterval(() => show(index + 1), 5000);
      }
    };
    const setPaused = (value) => {
      paused = value;
      hero.classList.toggle("is-paused", paused);
      toggle.setAttribute("aria-pressed", String(paused));
      schedule();
    };

    hero.classList.add("is-animated");
    toggle.hidden = false;
    toggle.addEventListener("click", () => setPaused(!paused));
    document.addEventListener("visibilitychange", schedule); // no hidden-tab timers
    setPaused(paused);
  }

  /* ---- Collections: each row has its own left/right arrows ---- */
  document.querySelectorAll(".el-collection").forEach((section) => {
    const row = section.querySelector(".el-row");
    const [prev, next] = section.querySelectorAll(".el-row-btn");
    if (!row || !prev || !next) return;
    const update = () => {
      const max = row.scrollWidth - row.clientWidth - 2; // 2px slack for sub-pixel widths
      prev.disabled = row.scrollLeft <= 2;
      next.disabled = row.scrollLeft >= max;
    };
    [prev, next].forEach((button) => {
      button.hidden = false;
      button.addEventListener("click", () => {
        row.scrollBy({
          left: Number(button.dataset.dir) * row.clientWidth * 0.9,
          behavior: reduceMotion.matches ? "auto" : "smooth",
        });
      });
    });
    row.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  });
})();
