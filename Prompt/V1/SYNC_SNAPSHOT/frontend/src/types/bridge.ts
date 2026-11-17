export interface IIboAppBridge {
  initBilling?(publicKey: string): void;
  purchase?(sku: string): void;
  getDeviceId?(): string;
  showToast?(message: string): void;
}

declare global {
  interface Window {
    IboApp?: IIboAppBridge;
    showToast?: (message: string, type?: 'success' | 'error' | 'info' | 'warning') => void;
  }
}
