/** Native scroll lock and navigation helpers. */

let lockedScrollY = 0;
let isLocked = false;

export function setModalScrollLock(locked: boolean): void {
  if (locked && !isLocked) {
    isLocked = true;
    lockedScrollY = window.scrollY;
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
  }
}

export function scrollToTarget(hashOrY: string | number): void {
  if (typeof hashOrY === "number") {
    window.scrollTo({ top: hashOrY });
    return;
  }
  const target = document.querySelector<HTMLElement>(hashOrY);
  if (target == null) return;
  target.scrollIntoView({ behavior: "smooth" });
}
