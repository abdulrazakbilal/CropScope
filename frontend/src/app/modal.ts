import { DestroyRef, inject } from '@angular/core';

/** Shared by the pop-up windows: lock the page behind them, close on Escape, give the window focus. */
export function useModal(close: () => void, host: () => HTMLElement | null) {
  const destroy = inject(DestroyRef);
  const body = document.body;
  const before = body.style.overflow;
  body.style.overflow = 'hidden';
  const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') close(); };
  document.addEventListener('keydown', onKey);
  const timer = setTimeout(() => host()?.querySelector<HTMLElement>('[role=dialog]')?.focus());
  destroy.onDestroy(() => { clearTimeout(timer); document.removeEventListener('keydown', onKey); body.style.overflow = before; });
}
