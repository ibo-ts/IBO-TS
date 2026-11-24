import React from 'react';
import { ArrowRight } from './TailwindIcons';
import { useI18n } from '../../i18n';

export interface BackToDashboardButtonProps {
  onClick: () => void;
  className?: string;
  compactOnMobile?: boolean;
}

/**
 * Unified Canary Yellow "Back to Dashboard" button.
 * Preserves strict direction invariance:
 * - In RTL (Persian / ibo-ts.ir): Arrow points Right (return to origin).
 * - In LTR (English / ibo-ts.com): Arrow points Left (return to origin).
 * - Position and typography remain 100% stable across all screen sizes and views.
 */
export const BackToDashboardButton: React.FC<BackToDashboardButtonProps> = ({
  onClick,
  className = '',
  compactOnMobile = false,
}) => {
  const { locale } = useI18n();
  const isRtl = locale === 'fa';

  return (
    <button
      onClick={onClick}
      className={`inline-flex items-center gap-1.5 shrink-0 rounded-2xl bg-yellow-400 hover:bg-yellow-300 active:bg-yellow-500 text-slate-950 px-3.5 sm:px-4 py-2 text-xs font-black shadow-md border border-yellow-500/40 transition-all hover:scale-[1.02] active:scale-[0.98] cursor-pointer select-none ${className}`}
      title={isRtl ? 'بازگشت به داشبورد اصلی' : 'Back to Main Dashboard'}
      aria-label={isRtl ? 'بازگشت به داشبورد' : 'Back to Dashboard'}
    >
      <ArrowRight className={`h-4 w-4 shrink-0 transition-transform ${isRtl ? '' : 'rotate-180'}`} />
      <span className={compactOnMobile ? 'hidden sm:inline font-black' : 'font-black'}>
        {isRtl ? 'بازگشت به داشبورد' : 'Back to Dashboard'}
      </span>
      {compactOnMobile && (
        <span className="sm:hidden font-black">
          {isRtl ? 'داشبورد' : 'Dashboard'}
        </span>
      )}
    </button>
  );
};
