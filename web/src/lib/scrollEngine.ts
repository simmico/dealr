/** Single requestAnimationFrame scroll loop powered by Lenis, with modal pause/resume. */

import Lenis from "lenis";
import { pinProgress } from "./scrollMath";

type FrameCallback = (time: number) => void;
type DriveCallback = (p: number, rect: DOMRect, vh: number) => void;

const subscribers = new Set<FrameCallback>();
let lenis: Lenis | null = null;

export function startScroll(): () => void {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduced) {
    lenis = new Lenis({
      lerp: 0.09,
      smoothWheel: true,
      wheelMultiplier: 0.9,
    });
  }

  let raf = 0;
  const loop = (time: number) => {
    lenis?.raf(time);
    subscribers.forEach((fn) => fn(time));
    raf = requestAnimationFrame(loop);
  };
  raf = requestAnimationFrame(loop);

  return () => {
    cancelAnimationFrame(raf);
    lenis?.destroy();
    lenis = null;
  };
}

let lockedScrollY = 0;
let isLocked = false;

export function setModalScrollLock(locked: boolean): void {
  if (locked && !isLocked) {
    isLocked = true;
    lockedScrollY = window.scrollY;
    lenis?.stop();
    document.body.style.position = "fixed";
    document.body.style.top = `-${lockedScrollY}px`;
    document.body.style.left = "0";
    document.body.style.right = "0";
    document.body.style.overflow = "hidden";
  } else if (!locked && isLocked) {
    isLocked = false;
    document.body.style.position = "";
    document.body.style.top = "";
    document.body.style.left = "";
    document.body.style.right = "";
    document.body.style.overflow = "";
    window.scrollTo(0, lockedScrollY);
    lenis?.start();
  }
}

export function onFrame(fn: FrameCallback): () => void {
  subscribers.add(fn);
  return () => {
    subscribers.delete(fn);
  };
}

export function drive(section: HTMLElement, render: DriveCallback): () => void {
  let last = -1;
  return onFrame(() => {
    const { p, rect, vh } = pinProgress(section);
    if (rect.bottom < 0 || rect.top > vh) return;
    if (Math.abs(p - last) < 0.00005) return;
    last = p;
    render(p, rect, vh);
  });
}

export function scrollToTarget(hashOrY: string | number): void {
  const target =
    typeof hashOrY === "number"
      ? hashOrY
      : document.querySelector<HTMLElement>(hashOrY);
  if (target == null) return;
  if (lenis) {
    lenis.scrollTo(target, { duration: 1.0, immediate: target === 0 });
  } else if (typeof target === "number") {
    window.scrollTo({ top: target });
  } else {
    target.scrollIntoView({ behavior: "smooth" });
  }
}
