(() => {
  const menu = document.querySelector("#menu");
  const list = document.querySelector("#list");
  const links = Array.from(document.querySelectorAll("nav a"));
  const chapters = Array.from(document.querySelectorAll("header, section"));
  function highlight() {
    let id = "top";
    for (const chapter of chapters)
      if (chapter.getBoundingClientRect().top <= 125) id = chapter.id;
    if (
      window.scrollY + innerHeight >=
      document.documentElement.scrollHeight - 3
    )
      id = "sources";
    for (const a of links) {
      if (a.hash === "#" + id) a.setAttribute("aria-current", "location");
      else a.removeAttribute("aria-current");
    }
  }
  function reveal() {
    const dest = document.getElementById(location.hash.slice(1));
    if (dest && dest.closest("#list")) {
      list.open = true;
      dest.scrollIntoView({ block: "center" });
    }
    highlight();
  }
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a");
    if (!menu.contains(e.target) || a) menu.open = false;
    if (a && a.hash.startsWith("#ref-")) list.open = true;
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") menu.open = false;
  });
  window.addEventListener("hashchange", reveal);
  window.addEventListener("scroll", highlight, { passive: true });
  window.addEventListener("resize", highlight);
  const opened = [];
  window.addEventListener("beforeprint", () => {
    for (const el of document.querySelectorAll("main details:not([open])")) {
      opened.push(el);
      el.open = true;
    }
  });
  window.addEventListener("afterprint", () => {
    for (const el of opened.splice(0)) el.open = false;
  });
  reveal();
})();
