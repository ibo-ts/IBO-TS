import React from 'react';
import clsx from 'clsx';

type Tone = 'default' | 'brand' | 'profit' | 'loss' | 'warning';

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  tone?: Tone;
  interactive?: boolean;
}

const TONE_CLASSES: Record<Tone, string> = {
  default: 'border-slate-200 bg-white',
  brand: 'border-brand-200/90 bg-gradient-to-br from-brand-500/10 via-brand-500/5 to-brand-400/15',
  profit: 'border-emerald-200/90 bg-gradient-to-br from-emerald-500/10 via-teal-500/5 to-green-500/15',
  loss: 'border-red-200/90 bg-gradient-to-br from-red-500/10 via-rose-500/5 to-red-400/10',
  warning: 'border-amber-200/90 bg-gradient-to-br from-amber-500/10 via-amber-400/5 to-amber-300/10',
};

/**
 * The one card/panel shell for the whole product: same radius, border,
 * padding and shadow everywhere. Compose content inside; use `tone` only
 * for the handful of places a tint carries real meaning (brand highlight,
 * profit, loss, warning) rather than decoration.
 */
export function Card({ tone = 'default', interactive = false, className, children, ...rest }: CardProps) {
  return (
    <div
      className={clsx(
        'rounded-3xl border p-5 shadow-sm transition-all',
        TONE_CLASSES[tone],
        interactive && 'cursor-pointer hover:shadow-md hover:border-brand-400',
        className
      )}
      {...rest}
    >
      {children}
    </div>
  );
}

export default Card;
