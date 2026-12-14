import type { ReactNode } from 'react';
import { cn } from '@/lib/cn';

interface ModalProps {
  className?: string;
  children: ReactNode;
}

export function Modal({ className, children }: ModalProps) {
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-ink/55 p-5">
      <div className={cn('w-full overflow-hidden rounded-xl bg-surface shadow-modal', className)}>
        {children}
      </div>
    </div>
  );
}
