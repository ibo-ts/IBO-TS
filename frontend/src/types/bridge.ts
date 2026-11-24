export interface StorePurchaseCallbackPayload {
  ok?: boolean;
  market?: string;
  productId?: string;
  purchaseToken?: string;
  orderId?: string;
  developerPayload?: string;
  purchaseTime?: number;
  code?: number;
  reason?: string;
}

export interface IIboAppBridge {
  getMarket?(): string;
  getAppVersion?(): string;
  startStorePurchase?(sku: string, payload: string): void;
  startBazaarPurchase?(sku: string, payload: string): void;
  startMyketPurchase?(sku: string, payload: string): void;
  getStoreProduct?(sku: string): void;
  getBazaarProduct?(sku: string): void;
  getMyketProduct?(sku: string): void;
  syncStorePurchases?(): void;
  syncBazaarPurchases?(): void;
  syncMyketPurchases?(): void;
  consumeStorePurchase?(purchaseToken: string): void;
  consumeBazaarPurchase?(purchaseToken: string): void;
  consumeMyketPurchase?(purchaseToken: string): void;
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
    isStoreApp?: () => boolean;
    IN_MYKET_APP?: boolean;
    showToast?: (message: string, type?: 'success' | 'error' | 'info' | 'warning') => void;
    onStorePurchaseResult?: (result: StorePurchaseCallbackPayload) => void;
    onBazaarPurchaseResult?: (result: StorePurchaseCallbackPayload) => void;
    onMyketPurchaseResult?: (result: StorePurchaseCallbackPayload) => void;
    onStorePendingPurchases?: (items: StorePurchaseCallbackPayload[]) => void;
    onBazaarPendingPurchases?: (items: StorePurchaseCallbackPayload[]) => void;
    onMyketPendingPurchases?: (items: StorePurchaseCallbackPayload[]) => void;
    onStoreConsumeResult?: (result: unknown) => void;
    onStoreSkuDetails?: (details: unknown) => void;
    onBazaarSkuDetails?: (details: unknown) => void;
    onMyketSkuDetails?: (details: unknown) => void;
  }
}
