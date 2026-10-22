package com.ibots.trading;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.ServiceConnection;
import android.os.Bundle;
import android.os.IBinder;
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

    private static final String MARKET_PACKAGE = "ir.mservices.market";
    private static final String BIND_ACTION = "ir.mservices.market.InAppBillingService.BIND";
    private static final String INAPP = "inapp";

    public interface Emitter { void emit(String js); }

    private final Activity activity;
    private final Emitter emitter;
    private final ExecutorService io = Executors.newSingleThreadExecutor();
    private final Object lock = new Object();
    private final List<Runnable> pending = new LinkedList<>();

    private IInAppBillingService service;
    private boolean bound = false;
    private boolean ready = false;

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
        } catch (Exception e) {
            emitFailure("market_unavailable:" + e.getMessage());
        }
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
                int code = result.getInt("RESPONSE_CODE", 6);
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
        boolean accepted = withService(() -> {
            try {
                Bundle result = service.getBuyIntent(3, activity.getPackageName(), sku, INAPP,
                        payload == null ? "" : payload);
                int code = result.getInt("RESPONSE_CODE", 6);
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
        if (!accepted) emitPurchaseError(3, "market_unavailable");
    }

    public boolean handleActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode != REQ_PURCHASE) return false;
        int responseCode = data != null ? data.getIntExtra("RESPONSE_CODE", 6) : 1;
        String purchaseData = data != null ? data.getStringExtra("INAPP_PURCHASE_DATA") : null;
        String signature = data != null ? data.getStringExtra("INAPP_DATA_SIGNATURE") : null;

        if (resultCode != Activity.RESULT_OK || responseCode != 0 || purchaseData == null) {
            emitPurchaseError(responseCode == 0 ? 1 : responseCode, "not_completed");
            return true;
        }
        try {
            JSONObject purchase = new JSONObject(purchaseData);
            JSONObject out = new JSONObject();
            out.put("ok", true);
            out.put("productId", purchase.optString("productId", ""));
            out.put("purchaseToken", purchase.optString("purchaseToken", ""));
            out.put("orderId", purchase.optString("orderId", ""));
            out.put("developerPayload", purchase.optString("developerPayload", ""));
            out.put("purchaseTime", purchase.optLong("purchaseTime", 0L));
            out.put("signature", signature == null ? "" : signature);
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
                Bundle result = service.getPurchases(3, activity.getPackageName(), INAPP, null);
                int code = result.getInt("RESPONSE_CODE", 6);
                JSONArray arr = new JSONArray();
                if (code == 0) {
                    ArrayList<String> dataList = result.getStringArrayList("INAPP_PURCHASE_DATA_LIST");
                    if (dataList != null) {
                        for (String raw : dataList) {
                            try { arr.put(new JSONObject(raw)); } catch (Exception ignored) { }
                        }
                    }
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
        try {
            if (bound) activity.unbindService(connection);
        } catch (Exception ignored) { }
        bound = false;
        ready = false;
        service = null;
        io.shutdownNow();
    }
}
