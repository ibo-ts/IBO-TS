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

  // Smooth dismissal of the HTML/CSS initial preloader splash
  if (typeof window !== 'undefined' && typeof (window as any).__hideAppSplash === 'function') {
    (window as any).__hideAppSplash();
  }
}
