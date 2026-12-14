'use client';

import { type ReactNode, useEffect, useRef } from 'react';
import { cn } from '@/lib/cn';

interface ModalProps {
  label: string;
  /** Escape or a click outside. Without it the modal waits for one of its own buttons. */
  onDismiss?: () => void;
  className?: string;
  children: ReactNode;
}

/** A native dialog, so focus stays inside it. A child marked data-autofocus gets the focus first. */
export function Modal({ label, onDismiss, className, children }: ModalProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const open = () => {
    const d = dialog.current;
    if (!d || d.open) return;
    d.showModal();
    d.querySelector<HTMLElement>('[data-autofocus]')?.focus();
  };
  useEffect(open, []);

  return (
    <dialog
      ref={dialog}
      aria-label={label}
      onCancel={(e) => {
        e.preventDefault();
        onDismiss?.();
      }}
      onKeyDown={(e) => {
        if (e.key === 'Escape' && !onDismiss) e.preventDefault();
      }}
      // A browser may close it anyway on a second Escape.
      onClose={open}
      onClick={(e) => e.target === e.currentTarget && onDismiss?.()}
      className={cn(
        'enter m-auto w-[calc(100vw-2.5rem)] overflow-hidden rounded-xl bg-surface p-0 shadow-modal backdrop:bg-ink/55',
        className,
      )}
    >
      {children}
    </dialog>
  );
}
