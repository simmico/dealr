/** Quiet scroll reveals that never leave a blank page. */

export function watchReveals(root: ParentNode = document): () => void {
  if (!("IntersectionObserver" in window)) {
    root
      .querySelectorAll("[data-reveal]")
      .forEach((el) => el.classList.add("is-in"));
    return () => {};
  }

  const io = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        entry.target.classList.add("is-in");
        io.unobserve(entry.target);
      }
    },
    { rootMargin: "0px 0px -8% 0px" }
  );

  const watch = () => {
    root
      .querySelectorAll("[data-reveal]:not(.is-in)")
      .forEach((el) => io.observe(el));
  };

  watch();
  const targetNode = root === document ? document.body : root;
  const mo = new MutationObserver(watch);
  mo.observe(targetNode, { childList: true, subtree: true });

  const safetyTimer = window.setTimeout(() => {
    root
      .querySelectorAll("[data-reveal]:not(.is-in)")
      .forEach((el) => el.classList.add("is-in"));
  }, 1800);

  return () => {
    window.clearTimeout(safetyTimer);
    mo.disconnect();
    io.disconnect();
  };
}
