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
  loading?: boolean;
}

const VARIANT_CLASSES: Record<Variant, string> = {
  primary: 'bg-brand text-white hover:bg-[#6b9dff] shadow-[0_8px_24px_rgba(79,140,255,.22)]',
  secondary: 'border border-line bg-surface text-primary hover:bg-elevated hover:border-brand/60',
  ghost: 'bg-transparent text-secondary hover:bg-elevated hover:text-primary',
  danger: 'bg-trade-loss text-white hover:bg-[#f25b63] shadow-[0_8px_24px_rgba(234,57,67,.2)]',
  success: 'bg-trade-profit text-[#06130e] hover:bg-[#38d99a] shadow-[0_8px_24px_rgba(22,199,132,.2)]',
};

const SIZE_CLASSES: Record<Size, string> = {
  sm: 'min-h-8 px-3 text-xs rounded-[10px] gap-1.5',
  md: 'min-h-10 px-4 text-sm rounded-[10px] gap-2',
  lg: 'min-h-12 px-5 text-sm rounded-[10px] gap-2',
};

export function Button({
  variant = 'primary', size = 'md', icon, iconPosition = 'start', fullWidth = false,
  loading = false, className, children, disabled, ...rest
}: ButtonProps) {
  return (
    <button
      type={rest.type ?? 'button'}
      aria-busy={loading || undefined}
      disabled={disabled || loading}
      className={clsx(
        'inline-flex items-center justify-center font-semibold transition-[background-color,border-color,color,transform,box-shadow] duration-150 ease-out active:scale-[.98] disabled:pointer-events-none disabled:opacity-45 focus-visible:outline-2 focus-visible:outline-brand focus-visible:outline-offset-2',
        VARIANT_CLASSES[variant], SIZE_CLASSES[size], fullWidth && 'w-full', className,
      )}
      {...rest}
    >
      {loading ? <span aria-hidden="true" className="h-4 w-4 animate-spin rounded-full border-2 border-current border-r-transparent" /> : icon && iconPosition === 'start' ? icon : null}
      {children ? <span>{children}</span> : null}
      {!loading && icon && iconPosition === 'end' ? icon : null}
    </button>
  );
}

export default Button;
