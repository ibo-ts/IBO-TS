export type ToastType = 'success' | 'error' | 'info' | 'warning';

export const dispatchToast = (message: string, type: ToastType = 'info') => {
  // Check if native Android WebView bridge is available
  if (window.IboApp && typeof window.IboApp.showToast === 'function') {
    try {
      window.IboApp.showToast(message);
      return;
    } catch (e) {
      console.warn('Native toast call failed, falling back to DOM toast', e);
    }
  }

  // Fallback to legacy DOM toast if existing template.js is loaded
  if (typeof window.showToast === 'function') {
    window.showToast(message, type);
    return;
  }

  // Self-contained DOM toast fallback
  const toastId = 'ibots-toast-container';
  let container = document.getElementById(toastId);
  if (!container) {
    container = document.createElement('div');
    container.id = toastId;
    container.className = 'fixed top-4 left-1/2 -translate-x-1/2 z-50 flex flex-col gap-2 pointer-events-none max-w-sm w-full px-4';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  const bgColors: Record<ToastType, string> = {
    success: 'bg-emerald-600 text-white',
    error: 'bg-red-600 text-white',
    warning: 'bg-amber-600 text-white',
    info: 'bg-slate-800 text-white',
  };

  toast.className = `${bgColors[type]} px-4 py-2.5 rounded-xl shadow-lg text-sm font-medium flex items-center justify-between transition-all duration-300 opacity-0 transform translate-y-2 pointer-events-auto`;
  toast.innerText = message;
  container.appendChild(toast);

  requestAnimationFrame(() => {
    toast.classList.remove('opacity-0', 'translate-y-2');
  });

  setTimeout(() => {
    toast.classList.add('opacity-0', '-translate-y-2');
    setTimeout(() => toast.remove(), 300);
  }, 3500);
};
