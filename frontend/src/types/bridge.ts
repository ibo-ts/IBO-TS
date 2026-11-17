export interface IIboAppBridge {
  getMarket?(): string;
  getAppVersion?(): string;
  startMyketPurchase?(sku: string, payload: string): void;
  getMyketProduct?(sku: string): void;
  syncMyketPurchases?(): void;
  triggerHaptic?(kind: 'tap' | 'warning' | string): void;
  getAppCapabilities?(): string;
  initBilling?(publicKey: string): void;
  purchase?(sku: string): void;
  getDeviceId?(): string;
  showToast?(message: string): void;
  retry?(): void;
}

declare global {
  interface Window {
    IboApp?: IIboAppBridge;
    isMyketApp?: () => boolean;
    IN_MYKET_APP?: boolean;
    showToast?: (message: string, type?: 'success' | 'error' | 'info' | 'warning') => void;
    onMyketPurchaseResult?: (result: unknown) => void;
    onMyketSkuDetails?: (details: unknown) => void;
  }
}
