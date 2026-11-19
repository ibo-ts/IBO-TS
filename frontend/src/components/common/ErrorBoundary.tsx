import { Component, ErrorInfo, ReactNode } from 'react';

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
        <div style={{
          minHeight: '100vh',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          background: '#0b0f19',
          color: '#f8fafc',
          padding: '24px',
          fontFamily: isEn
            ? "'Inter', 'Outfit', 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif"
            : "'Vazirmatn', 'Vazir', system-ui, -apple-system, sans-serif",
          direction: isEn ? 'ltr' : 'rtl',
          textAlign: 'center',
        }}>
          <div style={{
            maxWidth: '480px',
            background: '#131b2e',
            border: '1px solid rgba(255,255,255,0.08)',
            borderRadius: '16px',
            padding: '32px 24px',
            boxShadow: '0 20px 40px rgba(0,0,0,0.4)',
          }}>
            <div style={{
              width: '56px',
              height: '56px',
              borderRadius: '50%',
              background: 'rgba(239, 68, 68, 0.1)',
              color: '#ef4444',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '28px',
              margin: '0 auto 16px',
            }}>
              ⚠️
            </div>
            <h2 style={{ fontSize: '18px', fontWeight: 'bold', marginBottom: '8px' }}>
              {isEn ? 'Application Loading Error' : 'خطا در بارگذاری بخش‌هایی از برنامه'}
            </h2>
            <p style={{ fontSize: '13px', color: '#94a3b8', lineHeight: 1.6, marginBottom: '20px' }}>
              {isEn
                ? 'IBO-TS encountered a temporary rendering issue. Please reload the page.'
                : 'IBO-TS با مشکل موقت در پردازش مواجه شد. لطفاً یک‌بار صفحه را تازه‌سازی کنید.'}
            </p>
            <button
              onClick={this.handleReload}
              style={{
                backgroundColor: '#0284c7',
                color: '#ffffff',
                border: 'none',
                borderRadius: '8px',
                padding: '10px 24px',
                fontSize: '14px',
                fontWeight: 600,
                cursor: 'pointer',
              }}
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
