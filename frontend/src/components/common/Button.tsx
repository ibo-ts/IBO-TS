import React from 'react';
import clsx from 'clsx';

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'success';
type Size = 'sm' | 'md' | 'lg';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  icon?: React.ReactNode;
  iconPosition?: 'start' | 'end';
  fullWidth?: boolean;
}

/**
 * The one button style for the whole product. Every CTA, form submit, and
 * action trigger should render through this component so brand look (color,
 * radius, shadow, hover/active motion) stays identical everywhere instead of
 * being re-invented per screen.
 */
const VARIANT_CLASSES: Record<Variant, string> = {
  primary:
    'bg-gradient-to-r from-brand-600 via-brand-600 to-brand-700 hover:from-brand-500 hover:to-brand-600 text-white shadow-md shadow-brand-500/20',
  secondary:
    'border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 shadow-sm',
  ghost:
    'bg-transparent hover:bg-brand-50 text-brand-700',
  danger:
    'bg-gradient-to-r from-rose-600 to-red-600 hover:from-rose-500 hover:to-red-500 text-white shadow-md shadow-red-500/20',
  // Reserved for money-moving / earnings actions (payout wallet, affiliate
  // payouts) where green carries real meaning -- not a decorative choice.
  success:
    'bg-emerald-600 hover:bg-emerald-500 text-white shadow-md shadow-emerald-500/20',
};

const SIZE_CLASSES: Record<Size, string> = {
  sm: 'px-3.5 py-2 text-xs rounded-xl gap-1.5',
  md: 'px-5 py-3 text-xs rounded-2xl gap-2',
  lg: 'px-6 py-3.5 text-sm rounded-2xl gap-2',
};

export function Button({
  variant = 'primary',
  size = 'md',
  icon,
  iconPosition = 'start',
  fullWidth = false,
  className,
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      className={clsx(
        'inline-flex items-center justify-center font-black transition-all active:scale-[0.98] disabled:opacity-50 disabled:pointer-events-none',
        VARIANT_CLASSES[variant],
        SIZE_CLASSES[size],
        fullWidth && 'w-full',
        className
      )}
      {...rest}
    >
      {icon && iconPosition === 'start' ? icon : null}
      {children ? <span>{children}</span> : null}
      {icon && iconPosition === 'end' ? icon : null}
    </button>
  );
}

export default Button;
