import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { ErrorBoundary } from './components/common/ErrorBoundary';
import './index.css';

const rootElement = document.getElementById('root');
if (rootElement) {
  ReactDOM.createRoot(rootElement).render(
    <React.StrictMode>
      <ErrorBoundary>
        <App />
      </ErrorBoundary>
    </React.StrictMode>
  );

  // Immediate, robust removal of the HTML/CSS splash overlay so it cannot block touch events
  if (typeof window !== 'undefined') {
    if (typeof (window as any).__hideAppSplash === 'function') {
      try { (window as any).__hideAppSplash(); } catch {}
    }
    const s = document.getElementById('app-splash');
    if (s) {
      s.style.display = 'none';
      s.style.pointerEvents = 'none';
      try { s.remove(); } catch {}
    }
    const st = document.getElementById('app-splash-styles');
    if (st) {
      try { st.remove(); } catch {}
    }
  }
}
