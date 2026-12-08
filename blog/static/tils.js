for (const entry of document.querySelectorAll(".til")) {
  const header = entry.querySelector("header");
  const body = entry.querySelector(".til-body");
  const button = entry.querySelector("button");
  let expanded = false;

  function updatePreview() {
    const fullHeight = header.offsetHeight + body.offsetHeight;
    const overflows = fullHeight > window.innerHeight / 3;
    button.hidden = !overflows;
    entry.classList.toggle("is-collapsed", overflows && !expanded);
    button.setAttribute("aria-expanded", String(expanded));
    button.textContent = expanded ? "Show less" : "Show more";
  }

  button.addEventListener("click", () => {
    expanded = !expanded;
    updatePreview();
  });
  // Images and web fonts can change the natural height after the first render.
  const observer = new ResizeObserver(updatePreview);
  observer.observe(header);
  observer.observe(body);
  window.addEventListener("resize", updatePreview);
  updatePreview();
}
