import React from 'react';
import clsx from 'clsx';

type Tone = 'default' | 'brand' | 'profit' | 'loss' | 'warning';

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  tone?: Tone;
  interactive?: boolean;
}

const TONE_CLASSES: Record<Tone, string> = {
  default: 'border-line bg-surface',
  brand: 'border-brand/35 bg-[linear-gradient(135deg,rgba(79,140,255,.13),rgba(18,24,32,.96))]',
  profit: 'border-trade-profit/30 bg-[linear-gradient(135deg,rgba(22,199,132,.11),rgba(18,24,32,.96))]',
  loss: 'border-trade-loss/30 bg-[linear-gradient(135deg,rgba(234,57,67,.11),rgba(18,24,32,.96))]',
  warning: 'border-trade-warning/30 bg-[linear-gradient(135deg,rgba(240,180,41,.11),rgba(18,24,32,.96))]',
};

export function Card({ tone = 'default', interactive = false, className, children, onClick, onKeyDown, ...rest }: CardProps) {
  const isInteractive = interactive || Boolean(onClick);
  return (
    <div
      className={clsx('rounded-[16px] border p-5 shadow-[0_12px_30px_rgba(0,0,0,.16)] transition-[border-color,background-color,transform,box-shadow] duration-150', TONE_CLASSES[tone], isInteractive && 'cursor-pointer hover:-translate-y-px hover:border-brand/60 hover:shadow-[0_16px_36px_rgba(0,0,0,.22)]', className)}
      role={isInteractive ? 'button' : undefined}
      tabIndex={isInteractive ? 0 : undefined}
      onClick={onClick}
      onKeyDown={(event) => {
        onKeyDown?.(event);
        if (isInteractive && onClick && (event.key === 'Enter' || event.key === ' ')) {
          event.preventDefault();
          onClick(event as unknown as React.MouseEvent<HTMLDivElement>);
        }
      }}
      {...rest}
    >
      {children}
    </div>
  );
}

export default Card;
