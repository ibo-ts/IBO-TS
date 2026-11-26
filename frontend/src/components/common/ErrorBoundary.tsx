import { Component, ErrorInfo, ReactNode } from 'react';
import { AlertTriangle } from './TailwindIcons';

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null,
  };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('[ErrorBoundary caught error]:', error, errorInfo);
  }

  public handleReload = () => {
    window.location.reload();
  };

  public render() {
    if (this.state.hasError) {
      const isEn = typeof document !== 'undefined' && (document.documentElement.lang === 'en' || document.documentElement.dir === 'ltr');
      return (
        <div
          className="min-h-screen flex items-center justify-center bg-slate-950 text-slate-50 p-6 font-sans text-center"
          dir={isEn ? 'ltr' : 'rtl'}
        >
          <div className="max-w-md w-full bg-slate-900 border border-white/10 rounded-2xl p-8 shadow-2xl">
            <div className="w-14 h-14 rounded-full bg-rose-500/10 text-rose-500 flex items-center justify-center text-2xl mx-auto mb-4">
              <AlertTriangle className="w-7 h-7 text-rose-500" />
            </div>
            <h2 className="text-lg font-bold mb-2 text-white">
              {isEn ? 'Application Loading Error' : 'خطا در بارگذاری بخش‌هایی از برنامه'}
            </h2>
            <p className="text-xs text-slate-400 leading-relaxed mb-5">
              {isEn
                ? 'IBO-TS encountered a temporary rendering issue. Please reload the page.'
                : 'IBO-TS با مشکل موقت در پردازش مواجه شد. لطفاً یک‌بار صفحه را تازه‌سازی کنید.'}
            </p>
            <button
              onClick={this.handleReload}
              className="bg-brand-600 hover:bg-brand-500 text-white rounded-xl px-6 py-2.5 text-sm font-bold shadow-md transition-all cursor-pointer"
            >
              {isEn ? 'Reload Page' : 'بارگذاری مجدد صفحه'}
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
