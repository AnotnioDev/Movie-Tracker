/* Movie Tracker: progressive enhancements. Every page still works without this file. */
(() => {
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = matchMedia("(pointer: fine)").matches;

  /* Busy buttons: keep the label, add a spinner, block double submits. */
  document.addEventListener("submit", (event) => {
    if (event.defaultPrevented) return;
    const form = event.target;
    const button = event.submitter || form.querySelector("button[type=submit]");
    if (!button) return;
    if (button.getAttribute("aria-busy") === "true") { event.preventDefault(); return; }
    button.setAttribute("aria-busy", "true");
    if (button.dataset.busyLabel) {
      button.dataset.idleLabel = button.textContent;
      button.textContent = button.dataset.busyLabel;
    }
    if (form.hasAttribute("data-crate-form")) document.querySelector(".crate")?.classList.add("is-opening");
  });
  window.addEventListener("pageshow", (event) => {
    if (!event.persisted) return;
    document.querySelectorAll("[aria-busy=true]").forEach((button) => {
      button.removeAttribute("aria-busy");
      if (button.dataset.idleLabel) button.textContent = button.dataset.idleLabel;
    });
    document.querySelector(".crate")?.classList.remove("is-opening");
  });

  /* Keyboard: "/" jumps to search, Cmd/Ctrl+Enter submits a textarea's form. */
  document.addEventListener("keydown", (event) => {
    const target = event.target;
    const typing = target.closest("input, textarea, select, [contenteditable]");
    if (event.key === "/" && !typing && !event.metaKey && !event.ctrlKey && !event.altKey) {
      const search = document.getElementById("q");
      event.preventDefault();
      if (search) { search.focus(); search.select(); } else { location.href = "/search"; }
    }
    if (event.key === "Enter" && (event.metaKey || event.ctrlKey) && target.matches("textarea")) {
      event.preventDefault();
      target.form?.requestSubmit();
    }
  });

  /* Live search: fetch the results as you type and swap them in. */
  const search = document.getElementById("q");
  const results = document.getElementById("results");
  if (search && results) {
    if (!search.value && finePointer) search.focus();
    let timer;
    let controller;
    search.addEventListener("input", () => {
      clearTimeout(timer);
      const term = search.value.trim();
      if (term.length < 2) return;
      timer = setTimeout(async () => {
        controller?.abort();
        controller = new AbortController();
        const url = "/search?q=" + encodeURIComponent(term);
        results.setAttribute("aria-busy", "true");
        try {
          const response = await fetch(url, { signal: controller.signal });
          const page = new DOMParser().parseFromString(await response.text(), "text/html");
          const fresh = page.getElementById("results");
          if (fresh && search.value.trim() === term) {
            results.innerHTML = fresh.innerHTML;
            history.replaceState(null, "", url);
            document.title = page.title;
          }
        } catch (error) {
          if (error.name !== "AbortError") results.removeAttribute("aria-busy");
        } finally {
          results.removeAttribute("aria-busy");
        }
      }, 300);
    });
  }

  /* Tilt and shine: posters lean towards the pointer. */
  if (finePointer && !reduceMotion) {
    let active = null;
    const reset = (el) => ["--rx", "--ry", "--mx", "--my"].forEach((p) => el.style.removeProperty(p));
    document.addEventListener("pointermove", (event) => {
      const el = event.target.closest?.("[data-tilt]");
      if (active && active !== el) { reset(active); active.classList.remove("is-tilting"); }
      active = el;
      if (!el) return;
      const box = el.getBoundingClientRect();
      const x = (event.clientX - box.left) / box.width - 0.5;
      const y = (event.clientY - box.top) / box.height - 0.5;
      el.classList.add("is-tilting");
      el.style.setProperty("--rx", `${(-y * 12).toFixed(2)}deg`);
      el.style.setProperty("--ry", `${(x * 14).toFixed(2)}deg`);
      el.style.setProperty("--mx", `${((x + 0.5) * 100).toFixed(1)}%`);
      el.style.setProperty("--my", `${((y + 0.5) * 100).toFixed(1)}%`);
    });
  }

  /* Count-up numbers on the stats page. */
  if (!reduceMotion) {
    document.querySelectorAll("[data-count]").forEach((el) => {
      const end = Number(el.dataset.count);
      const decimals = el.dataset.count.includes(".") ? 1 : 0;
      if (!Number.isFinite(end) || end === 0) return;
      const start = performance.now();
      const step = (now) => {
        const progress = Math.min(1, (now - start) / 1100);
        el.textContent = (end * (1 - Math.pow(1 - progress, 4))).toFixed(decimals);
        if (progress < 1) requestAnimationFrame(step);
      };
      el.textContent = (0).toFixed(decimals);
      requestAnimationFrame(step);
    });
  }

  /* Reels: spin a strip of cards and land on the winner, then reveal it. */
  const seen = (key) => { try { return key && sessionStorage.getItem(key); } catch { return null; } };
  const remember = (key) => { try { if (key) sessionStorage.setItem(key, "1"); } catch { /* private mode */ } };

  document.querySelectorAll("[data-reel]").forEach((reel) => {
    const track = reel.querySelector(".reel-track");
    const windowEl = reel.querySelector(".reel-window");
    const cards = track.children;
    const winner = cards[Number(reel.dataset.winner)];
    const reveal = document.getElementById(reel.dataset.reveal);
    const skip = reel.querySelector("[data-reel-skip]");
    if (!winner) return;
    const offset = (jitter = 0) =>
      -(winner.offsetLeft + winner.offsetWidth / 2 - windowEl.clientWidth / 2 + jitter);

    const land = (focus, snap) => {
      reel.classList.remove("is-spinning");
      reel.classList.add("is-landed");
      if (snap) track.style.transform = `translateX(${offset()}px)`;
      winner.classList.add("is-winner");
      reveal?.classList.remove("is-hidden");
      reveal?.classList.add("is-revealed");
      if (skip) skip.hidden = true;
      remember(reel.dataset.key);
      if (focus) reveal?.querySelector("[data-focus]")?.focus({ preventScroll: true });
    };

    if (reduceMotion || seen(reel.dataset.key)) { land(false, true); return; }

    reveal?.classList.add("is-hidden");
    const jitter = (Math.random() - 0.5) * winner.offsetWidth * 0.7;
    let done = false;
    const finish = (focus, snap) => { if (!done) { done = true; land(focus, snap); } };
    reel.scrollIntoView({ block: "center", behavior: "smooth" });
    requestAnimationFrame(() => requestAnimationFrame(() => {
      reel.classList.add("is-spinning");
      track.style.transform = `translateX(${offset(jitter)}px)`;
    }));
    track.addEventListener("transitionend", () => setTimeout(() => finish(true, false), 350), { once: true });
    skip?.addEventListener("click", () => finish(true, true));
    window.addEventListener("resize", () => { if (done) track.style.transform = `translateX(${offset()}px)`; });
  });
})();
