export function scrollToSection(section: Element | null): void {
  if (!section) return;
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  section.scrollIntoView({behavior: reducedMotion ? "auto" : "smooth"});
}
