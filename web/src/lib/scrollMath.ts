/** Scroll math helpers derived from Scrolltide engine patterns. */

export const clamp = (v: number, min = 0, max = 1): number =>
  Math.min(max, Math.max(min, v));

export const lerp = (a: number, b: number, t: number): number =>
  a + (b - a) * t;

export const range = (v: number, a: number, b: number): number =>
  clamp((v - a) / (b - a));

export const smoothstep = (t: number): number => t * t * (3 - 2 * t);

export const easeOutCubic = (t: number): number => 1 - (1 - t) ** 3;

export function pinProgress(el: HTMLElement): {
  p: number;
  rect: DOMRect;
  vh: number;
} {
  const rect = el.getBoundingClientRect();
  const vh = window.innerHeight;
  return {
    p: clamp(-rect.top / Math.max(1, rect.height - vh)),
    rect,
    vh,
  };
}
