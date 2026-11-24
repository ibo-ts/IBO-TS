package com.ibots.trading;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.ServiceConnection;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.RemoteException;

import com.android.vending.billing.IInAppBillingService;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.LinkedList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Unified In-App Billing Client supporting both Cafe Bazaar and Myket (API v3).
 *
 * Market-specific parameters (Package & Bind Action):
 * - Cafe Bazaar: package "com.farsitel.bazaar", action "ir.cafebazaar.pardakht.InAppBillingService.BIND"
 * - Myket:       package "ir.mservices.market", action "ir.mservices.market.InAppBillingService.BIND"
 *
 * Security:
 * Purchase verification is enforced server-side against official store validation APIs
 * (/api/v1/subscriptions/store-verify). Local callbacks emit unified and backward-compatible
 * JS events to window.IboApp listeners.
 */
public class StoreBilling {

    public static final int REQ_PURCHASE = 42101;
    private static final String INAPP = "inapp";

    public interface Emitter { void emit(String js); }

    private final Activity activity;
    private final Emitter emitter;
    private final String market;
    private final String marketPackage;
    private final String bindAction;

    private final ExecutorService io = Executors.newSingleThreadExecutor();
    private final Object lock = new Object();
    private final List<Runnable> pending = new LinkedList<>();

    private IInAppBillingService service;
    private boolean bound = false;
    private boolean ready = false;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    public StoreBilling(Activity activity, String market, Emitter emitter) {
        this.activity = activity;
        this.market = market != null ? market.trim().toLowerCase() : "bazaar";
        this.emitter = emitter;

        if ("bazaar".equals(this.market)) {
            this.marketPackage = "com.farsitel.bazaar";
            this.bindAction = "ir.cafebazaar.pardakht.InAppBillingService.BIND";
        } else {
            // Default to Myket
            this.marketPackage = "ir.mservices.market";
            this.bindAction = "ir.mservices.market.InAppBillingService.BIND";
        }

        connect();
    }

    public String getMarket() {
        return market;
    }

    private void connect() {
        Intent intent = new Intent(bindAction);
        intent.setPackage(marketPackage);
        try {
            bound = activity.bindService(intent, connection, Context.BIND_AUTO_CREATE);
            if (!bound) emitFailure("market_unavailable:bind_rejected");
        } catch (Exception e) {
            bound = false;
            emitFailure("market_unavailable:" + e.getMessage());
        }
    }

    private static int responseCodeFromBundle(Bundle b) {
        Object o = b == null ? null : b.get("RESPONSE_CODE");
        if (o == null) return 0;
        if (o instanceof Integer) return (Integer) o;
        if (o instanceof Long) return (int) ((Long) o).longValue();
        try { return Integer.parseInt(String.valueOf(o)); } catch (Exception e) { return 6; }
    }

    private static int responseCodeFromIntent(Intent i) {
        if (i == null || i.getExtras() == null) return 0;
        return responseCodeFromBundle(i.getExtras());
    }

    private final ServiceConnection connection = new ServiceConnection() {
        @Override
        public void onServiceConnected(ComponentName name, IBinder binder) {
            service = IInAppBillingService.Stub.asInterface(binder);
            io.execute(() -> {
                try {
                    int code = service.isBillingSupported(3, activity.getPackageName(), INAPP);
                    synchronized (lock) {
                        if (code == 0) {
                            ready = true;
                            for (Runnable r : pending) io.execute(r);
                            pending.clear();
                        }
                    }
                } catch (RemoteException ignored) { }
            });
        }

        @Override
        public void onServiceDisconnected(ComponentName name) {
            service = null;
            ready = false;
            mainHandler.postDelayed(StoreBilling.this::connect, 1500);
        }
    };

    private boolean withService(Runnable task) {
        synchronized (lock) {
            if (ready && service != null) {
                io.execute(task);
                return true;
            }
            if (bound) pending.add(task);
            return bound;
        }
    }

    public void getSkuDetails(String sku) {
        boolean accepted = withService(() -> {
            try {
                ArrayList<String> ids = new ArrayList<>();
                ids.add(sku);
                Bundle query = new Bundle();
                query.putStringArrayList("ITEM_ID_LIST", ids);
                Bundle result = service.getSkuDetails(3, activity.getPackageName(), INAPP, query);
                int code = responseCodeFromBundle(result);
                ArrayList<String> details = result.getStringArrayList("DETAILS_LIST");
                if (code == 0 && details != null && !details.isEmpty()) {
                    JSONObject item = new JSONObject(details.get(0));
                    JSONObject out = new JSONObject();
                    out.put("ok", true);
                    out.put("market", market);
                    out.put("productId", item.optString("productId", sku));
                    out.put("price", item.optString("price", ""));
                    out.put("title", item.optString("title", ""));
                    emitProduct(out);
                } else {
                    JSONObject out = new JSONObject();
                    out.put("ok", false);
                    out.put("market", market);
                    out.put("productId", sku);
                    out.put("code", code);
                    emitProduct(out);
                }
            } catch (Exception e) {
                JSONObject out = new JSONObject();
                try {
                    out.put("ok", false);
                    out.put("market", market);
                    out.put("productId", sku);
                    out.put("error", e.getMessage() == null ? "error" : e.getMessage());
                } catch (Exception ignored) { }
                emitProduct(out);
            }
        });
        if (!accepted) emitFailure("market_unavailable");
    }

    public void buy(String sku, String payload) {
        if (!bound) {
            connect();
        }
        boolean accepted = withService(() -> {
            try {
                Bundle result = service.getBuyIntent(3, activity.getPackageName(), sku, INAPP,
                        payload == null ? "" : payload);
                int code = responseCodeFromBundle(result);
                if (code != 0) {
                    emitPurchaseError(code, "buy_intent_failed");
                    return;
                }
                PendingIntent pendingIntent = result.getParcelable("BUY_INTENT");
                if (pendingIntent == null) {
                    emitPurchaseError(6, "missing_buy_intent");
                    return;
                }
                activity.runOnUiThread(() -> {
                    try {
                        activity.startIntentSenderForResult(pendingIntent.getIntentSender(),
                                REQ_PURCHASE, new Intent(), 0, 0, 0);
                    } catch (Exception e) {
                        emitPurchaseError(6, "cannot_launch:" + e.getMessage());
                    }
                });
            } catch (Exception e) {
                emitPurchaseError(6, "remote:" + e.getMessage());
            }
        });
        if (!accepted) {
            attemptBuyWithRetries(sku, payload, 1);
        }
    }

    private void attemptBuyWithRetries(String sku, String payload, int attempt) {
        mainHandler.postDelayed(() -> {
            boolean retryAccepted = withService(() -> {
                try {
                    Bundle result = service.getBuyIntent(3, activity.getPackageName(), sku, INAPP,
                            payload == null ? "" : payload);
                    int code = responseCodeFromBundle(result);
                    if (code != 0) {
                        emitPurchaseError(code, "buy_intent_failed");
                        return;
                    }
                    PendingIntent pendingIntent = result.getParcelable("BUY_INTENT");
                    if (pendingIntent == null) {
                        emitPurchaseError(6, "missing_buy_intent");
                        return;
                    }
                    activity.runOnUiThread(() -> {
                        try {
                            activity.startIntentSenderForResult(pendingIntent.getIntentSender(),
                                    REQ_PURCHASE, new Intent(), 0, 0, 0);
                        } catch (Exception e) {
                            emitPurchaseError(6, "cannot_launch:" + e.getMessage());
                        }
                    });
                } catch (Exception e) {
                    emitPurchaseError(6, "remote:" + e.getMessage());
                }
            });
            if (!retryAccepted) {
                if (attempt < 3) {
                    connect();
                    attemptBuyWithRetries(sku, payload, attempt + 1);
                } else {
                    emitPurchaseError(3, "market_unavailable");
                }
            }
        }, 1200);
    }

    public boolean handleActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode != REQ_PURCHASE) return false;
        int responseCode = responseCodeFromIntent(data);
        String purchaseData = data != null ? data.getStringExtra("INAPP_PURCHASE_DATA") : null;
        String signature = data != null ? data.getStringExtra("INAPP_DATA_SIGNATURE") : null;

        if (resultCode != Activity.RESULT_OK || responseCode != 0 || purchaseData == null) {
            if (responseCode == 7) {
                try {
                    JSONObject out = new JSONObject();
                    out.put("ok", false);
                    out.put("market", market);
                    out.put("code", 7);
                    out.put("reason", "item_already_owned_retry");
                    emitPurchaseResult(out);
                } catch (Exception ignored) { }
                return true;
            }
            emitPurchaseError(responseCode == 0 ? 1 : responseCode, "not_completed");
            return true;
        }

        try {
            JSONObject purchase = new JSONObject(purchaseData);
            JSONObject out = new JSONObject();
            out.put("ok", true);
            out.put("market", market);
            out.put("productId", purchase.optString("productId", ""));
            out.put("purchaseToken", purchase.optString("purchaseToken", ""));
            out.put("orderId", purchase.optString("orderId", ""));
            out.put("developerPayload", purchase.optString("developerPayload", ""));
            out.put("purchaseTime", purchase.optLong("purchaseTime", 0L));
            if (signature != null) {
                out.put("signature", signature);
            }
            emitPurchaseResult(out);
        } catch (Exception e) {
            emitPurchaseError(6, "parse_error");
        }
        return true;
    }

    public void syncPurchases() {
        boolean accepted = withService(() -> {
            try {
                JSONArray arr = new JSONArray();
                String continueToken = null;
                for (int page = 0; page < 5; page++) {
                    Bundle result = service.getPurchases(3, activity.getPackageName(), INAPP, continueToken);
                    int code = responseCodeFromBundle(result);
                    if (code != 0) break;
                    ArrayList<String> dataList = result.getStringArrayList("INAPP_PURCHASE_DATA_LIST");
                    if (dataList != null) {
                        for (String raw : dataList) {
                            try {
                                JSONObject obj = new JSONObject(raw);
                                obj.put("market", market);
                                arr.put(obj);
                            } catch (Exception ignored) { }
                        }
                    }
                    continueToken = result.getString("INAPP_CONTINUATION_TOKEN");
                    if (continueToken == null || continueToken.isEmpty()) break;
                }
                emitPendingPurchases(arr);
            } catch (RemoteException e) {
                emitPendingPurchases(new JSONArray());
            }
        });
        if (!accepted) emitPendingPurchases(new JSONArray());
    }

    /**
     * Marks a verified consumable purchase as consumed via AIDL v3 so users can
     * renew or upgrade plans cleanly (essential for Cafe Bazaar renewals).
     */
    public void consumePurchase(String purchaseToken) {
        if (purchaseToken == null || purchaseToken.trim().isEmpty()) return;
        final String token = purchaseToken.trim();
        withService(() -> {
            try {
                int code = service.consumePurchase(3, activity.getPackageName(), token);
                JSONObject out = new JSONObject();
                out.put("ok", code == 0);
                out.put("market", market);
                out.put("code", code);
                out.put("purchaseToken", token);
                emitter.emit("if(typeof window.onStoreConsumeResult==='function')window.onStoreConsumeResult(" + out + ");");
            } catch (Exception e) {
                try {
                    JSONObject out = new JSONObject();
                    out.put("ok", false);
                    out.put("market", market);
                    out.put("purchaseToken", token);
                    out.put("error", e.getMessage() == null ? "consume_error" : e.getMessage());
                    emitter.emit("if(typeof window.onStoreConsumeResult==='function')window.onStoreConsumeResult(" + out + ");");
                } catch (Exception ignored) { }
            }
        });
    }

    private void emitPurchaseResult(JSONObject out) {
        String json = out.toString();
        // Emit to generic store callback
        emitter.emit("if(typeof window.onStorePurchaseResult==='function')window.onStorePurchaseResult(" + json + ");");
        // Emit to market-specific callbacks for backward compatibility
        if ("bazaar".equals(market)) {
            emitter.emit("if(typeof window.onBazaarPurchaseResult==='function')window.onBazaarPurchaseResult(" + json + ");");
        }
        emitter.emit("if(typeof window.onMyketPurchaseResult==='function')window.onMyketPurchaseResult(" + json + ");");
    }

    private void emitProduct(JSONObject out) {
        String json = out.toString();
        emitter.emit("if(typeof window.onStoreProduct==='function')window.onStoreProduct(" + json + ");");
        if ("bazaar".equals(market)) {
            emitter.emit("if(typeof window.onBazaarProduct==='function')window.onBazaarProduct(" + json + ");");
        }
        emitter.emit("if(typeof window.onMyketProduct==='function')window.onMyketProduct(" + json + ");");
    }

    private void emitPendingPurchases(JSONArray arr) {
        String json = arr.toString();
        emitter.emit("if(typeof window.onStorePendingPurchases==='function')window.onStorePendingPurchases(" + json + ");");
        if ("bazaar".equals(market)) {
            emitter.emit("if(typeof window.onBazaarPendingPurchases==='function')window.onBazaarPendingPurchases(" + json + ");");
        }
        emitter.emit("if(typeof window.onMyketPendingPurchases==='function')window.onMyketPendingPurchases(" + json + ");");
    }

    private void emitPurchaseError(int code, String reason) {
        try {
            JSONObject out = new JSONObject();
            out.put("ok", false);
            out.put("market", market);
            out.put("code", code);
            out.put("reason", reason);
            emitPurchaseResult(out);
        } catch (Exception ignored) { }
    }

    private void emitFailure(String reason) {
        try {
            JSONObject out = new JSONObject();
            out.put("ok", false);
            out.put("market", market);
            out.put("reason", reason);
            emitPurchaseResult(out);
        } catch (Exception ignored) { }
    }

    public void dispose() {
        mainHandler.removeCallbacksAndMessages(null);
        try {
            if (bound) activity.unbindService(connection);
        } catch (Exception ignored) { }
        bound = false;
        ready = false;
        service = null;
        io.shutdownNow();
    }
}

