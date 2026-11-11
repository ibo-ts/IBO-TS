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
 * Minimal Myket in-app billing client (API v3, server-verified).
 *
 * We intentionally do NOT verify the RSA signature on-device: the purchase token
 * is validated server-side against Myket's official verify API
 * (developer.myket.ir/api/partners/.../purchases/products/{sku}/verify) which is
 * the authoritative fraud boundary. The token is then consumed server-side so
 * plan renewals keep working.
 *
 * Purchase results are handed to the web layer through JS callbacks:
 *   window.onMyketPurchaseResult({ok, productId, purchaseToken, orderId, ...})
 *   window.onMyketPendingPurchases([{productId, purchaseToken, ...}, ...])
 *   window.onMyketProduct({ok, productId, price, title})
 */
public class MyketBilling {

    public static final int REQ_PURCHASE = 42101;

    /**
     * Official Myket In-App Billing RSA Public Key for com.ibots.trading.
     * Used for local cryptographic signature validation (SHA1withRSA).
     */
    public static final String MYKET_RSA_PUBLIC_KEY =
        "MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDZso5W7X6vHD1eGFDQ+34j2ClXOAGUbhK2K7UIWCIBeavIoeyUzPgUgFdi6X7DVRqfZRn6zTNAN3FjVwalraSscfJi6Xqu/SwcrH64/PKHbJsf9DGbGuRQh6p13E2TYA4/4ySqyR8sJprfGvU8nrp4dVdigv+4R5xZJkb8SIZikwIDAQAB";

    private static final String MARKET_PACKAGE = "ir.mservices.market";
    private static final String BIND_ACTION = "ir.mservices.market.InAppBillingService.BIND";
    private static final String INAPP = "inapp";

    public static boolean verifyPurchase(String signedData, String signature) {
        if (signedData == null || signature == null || signature.isEmpty()) return false;
        try {
            byte[] decodedKey = android.util.Base64.decode(MYKET_RSA_PUBLIC_KEY, android.util.Base64.DEFAULT);
            java.security.spec.X509EncodedKeySpec keySpec = new java.security.spec.X509EncodedKeySpec(decodedKey);
            java.security.KeyFactory keyFactory = java.security.KeyFactory.getInstance("RSA");
            java.security.PublicKey pubKey = keyFactory.generatePublic(keySpec);

            java.security.Signature sig = java.security.Signature.getInstance("SHA1withRSA");
            sig.initVerify(pubKey);
            sig.update(signedData.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            return sig.verify(android.util.Base64.decode(signature, android.util.Base64.DEFAULT));
        } catch (Exception ignored) {
            return false;
        }
    }

    public interface Emitter { void emit(String js); }

    private final Activity activity;
    private final Emitter emitter;
    private final ExecutorService io = Executors.newSingleThreadExecutor();
    private final Object lock = new Object();
    private final List<Runnable> pending = new LinkedList<>();

    private IInAppBillingService service;
    private boolean bound = false;
    private boolean ready = false;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    public MyketBilling(Activity activity, Emitter emitter) {
        this.activity = activity;
        this.emitter = emitter;
        connect();
    }

    private void connect() {
        Intent intent = new Intent(BIND_ACTION);
        intent.setPackage(MARKET_PACKAGE);
        try {
            bound = activity.bindService(intent, connection, Context.BIND_AUTO_CREATE);
            if (!bound) emitFailure("market_unavailable:bind_rejected");
        } catch (Exception e) {
            bound = false;
            emitFailure("market_unavailable:" + e.getMessage());
        }
    }

    /**
     * Known IAB v3 quirk (mirrors myketstore/myket-billing-client IAB.java):
     * RESPONSE_CODE can arrive as Integer, Long, or be missing entirely.
     * A naive getInt() either crashes or reads 0/6 wrongly and rejects valid
     * purchases. Handle all three shapes defensively.
     */
    private static int responseCodeFromBundle(Bundle b) {
        Object o = b == null ? null : b.get("RESPONSE_CODE");
        if (o == null) return 0;               // documented: null means OK
        if (o instanceof Integer) return (Integer) o;
        if (o instanceof Long) return (int) ((Long) o).longValue();
        try { return Integer.parseInt(String.valueOf(o)); } catch (Exception e) { return 6; }
    }

    private static int responseCodeFromIntent(Intent i) {
        if (i == null || i.getExtras() == null) return 0; // null extras: treat as OK (known issue)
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
            // Myket market process was killed; rebind so the next purchase
            // attempt doesn't hang on a dead binder.
            mainHandler.postDelayed(MyketBilling.this::connect, 1500);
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
                    out.put("productId", item.optString("productId", sku));
                    out.put("price", item.optString("price", ""));
                    out.put("title", item.optString("title", ""));
                    emit("window.onMyketProduct(" + out + ");");
                } else {
                    JSONObject out = new JSONObject();
                    out.put("ok", false);
                    out.put("productId", sku);
                    out.put("code", code);
                    emit("window.onMyketProduct(" + out + ");");
                }
            } catch (Exception e) {
                JSONObject out = new JSONObject();
                try {
                    out.put("ok", false);
                    out.put("productId", sku);
                    out.put("error", e.getMessage() == null ? "error" : e.getMessage());
                } catch (Exception ignored) { }
                emit("window.onMyketProduct(" + out + ");");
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
            // Give service a chance to bind asynchronously for first-time callers (multiple retries)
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
            // 7 = ITEM_ALREADY_OWNED: the token exists but the flow was interrupted
            // (app killed mid-transaction). Surface it distinctly so the web layer
            // can call syncPurchases() instead of telling the user "purchase failed".
            if (responseCode == 7) {
                try {
                    JSONObject out = new JSONObject();
                    out.put("ok", false);
                    out.put("code", 7);
                    out.put("reason", "item_already_owned_retry");
                    emit("window.onMyketPurchaseResult(" + out + ");");
                } catch (Exception ignored) { }
                return true;
            }
            emitPurchaseError(responseCode == 0 ? 1 : responseCode, "not_completed");
            return true;
        }
        try {
            JSONObject purchase = new JSONObject(purchaseData);
            boolean localValid = verifyPurchase(purchaseData, signature);
            JSONObject out = new JSONObject();
            out.put("ok", localValid);
            out.put("localSignatureValid", localValid);
            if (!localValid) {
                out.put("reason", "invalid_signature");
                emit("window.onMyketPurchaseResult(" + out + ");");
                return true;
            }
            // Emit only minimal, server-bound fields; avoid exposing raw token/signature in WebView JS.
            out.put("productId", purchase.optString("productId", ""));
            out.put("orderId", purchase.optString("orderId", ""));
            out.put("developerPayload", purchase.optString("developerPayload", ""));
            out.put("purchaseTime", purchase.optLong("purchaseTime", 0L));
            emit("window.onMyketPurchaseResult(" + out + ");");
        } catch (Exception e) {
            emitPurchaseError(6, "parse_error");
        }
        return true;
    }

    /** Re-delivers any owned-but-unconfirmed purchases (e.g. after a crash or network drop). */
    public void syncPurchases() {
        boolean accepted = withService(() -> {
            try {
                // Paginate: getPurchases returns up to a page per call and may
                // include a CONTINUE_TOKEN — stop only when it is empty.
                JSONArray arr = new JSONArray();
                String continueToken = null;
                for (int page = 0; page < 5; page++) {
                    Bundle result = service.getPurchases(3, activity.getPackageName(), INAPP, continueToken);
                    int code = responseCodeFromBundle(result);
                    if (code != 0) break;
                    ArrayList<String> dataList = result.getStringArrayList("INAPP_PURCHASE_DATA_LIST");
                    if (dataList != null) {
                        for (String raw : dataList) {
                            try { arr.put(new JSONObject(raw)); } catch (Exception ignored) { }
                        }
                    }
                    continueToken = result.getString("INAPP_CONTINUATION_TOKEN");
                    if (continueToken == null || continueToken.isEmpty()) break;
                }
                emit("window.onMyketPendingPurchases(" + arr + ");");
            } catch (RemoteException e) {
                emit("window.onMyketPendingPurchases([]);");
            }
        });
        if (!accepted) emit("window.onMyketPendingPurchases([]);");
    }

    private void emit(String js) {
        emitter.emit(js);
    }

    private void emitPurchaseError(int code, String reason) {
        try {
            JSONObject out = new JSONObject();
            out.put("ok", false);
            out.put("code", code);
            out.put("reason", reason);
            emit("window.onMyketPurchaseResult(" + out + ");");
        } catch (Exception ignored) { }
    }

    private void emitFailure(String reason) {
        try {
            JSONObject out = new JSONObject();
            out.put("ok", false);
            out.put("reason", reason);
            emit("window.onMyketPurchaseResult(" + out + ");");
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
