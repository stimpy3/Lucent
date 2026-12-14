import type { ButtonHTMLAttributes } from 'react';
import { cn } from '@/lib/cn';

const VARIANTS = {
  primary: 'border-ink bg-ink text-surface hover:bg-ink-hover',
  secondary: 'border-ink bg-surface text-ink hover:bg-surface-sunken',
  outline: 'border-line bg-surface text-ink hover:bg-surface-sunken',
  plain: 'border-transparent bg-surface text-ink hover:bg-surface-sunken',
  ghost: 'border-transparent text-ink hover:bg-surface-sunken',
  inverse: 'border-surface bg-surface text-ink hover:bg-accent-soft',
  inverseOutline: 'border-ink-line text-surface hover:bg-ink-raised',
  alert: 'border-alert bg-alert text-ink hover:brightness-105',
  accent: 'border-accent bg-accent text-accent-ink-deep hover:border-accent-hover hover:bg-accent-hover',
};

const SIZES = {
  sm: 'gap-1.5 rounded-full px-3 py-1.25 text-xs',
  md: 'gap-2 rounded-full px-4 py-2.25 text-body',
};

export interface ButtonStyle {
  variant?: keyof typeof VARIANTS;
  size?: keyof typeof SIZES;
  className?: string;
}

/** Also used to style links as buttons. */
export function buttonClasses({ variant = 'primary', size = 'md', className }: ButtonStyle = {}) {
  return cn(
    'inline-flex items-center justify-center border font-bold whitespace-nowrap disabled:opacity-45',
    VARIANTS[variant],
    SIZES[size],
    className,
  );
}

type ButtonProps = ButtonStyle & ButtonHTMLAttributes<HTMLButtonElement>;

export function Button({ variant, size, className, type = 'button', ...props }: ButtonProps) {
  return <button type={type} className={buttonClasses({ variant, size, className })} {...props} />;
}
