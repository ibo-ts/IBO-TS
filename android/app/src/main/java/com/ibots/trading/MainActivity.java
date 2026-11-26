package com.ibots.trading;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.Dialog;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.HapticFeedbackConstants;
import android.view.KeyEvent;
import android.view.View;
import android.view.WindowManager;
import android.webkit.ConsoleMessage;
import android.webkit.CookieManager;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.RelativeLayout;
import android.widget.Toast;

/**
 * IBO-TS Trader — native WebView shell (production).
 * - White system bars (status + navigation) as seamless continuation of the app frame
 * - No visible browser-style progress line (a plain webview should stay invisible)
 * - Branded built-in offline/error page (bundled asset, white template)
 * - Cold-start white flash to match the web splash background
 */
public class MainActivity extends Activity {

    private WebView webView;
    private RelativeLayout offlineView;
    private RelativeLayout splashOverlay;
    private StoreBilling billing;
    private Dialog popupDialog;

    private static final String TARGET_URL = "https://ibo-ts.ir";
    private static final String MIRROR_URL = "https://landing.ibo-ts.ir";
    private static final String ERROR_URL  = "file:///android_asset/ibo_error.html";

    private String getTargetUrl() {
        try {
            int resId = getResources().getIdentifier("target_url", "string", getPackageName());
            if (resId != 0) {
                String val = getString(resId);
                if (val != null && !val.trim().isEmpty()) {
                    return val.trim();
                }
            }
        } catch (Exception ignored) {}
        return TARGET_URL;
    }

    private String getMirrorUrl() {
        try {
            int resId = getResources().getIdentifier("mirror_url", "string", getPackageName());
            if (resId != 0) {
                String val = getString(resId);
                if (val != null && !val.trim().isEmpty()) {
                    return val.trim();
                }
            }
        } catch (Exception ignored) {}
        return MIRROR_URL;
    }

    private String getMarketType() {
        try {
            int resId = getResources().getIdentifier("market_type", "string", getPackageName());
            if (resId != 0) {
                String val = getString(resId);
                if (val != null && !val.trim().isEmpty()) {
                    return val.trim().toLowerCase();
                }
            }
        } catch (Exception ignored) {}
        return "bazaar";
    }

    private boolean mirrorTried = false;
    private boolean usingMirror = false;      // currently serving the landing mirror
    private boolean returningToPrimary = false; // mid-attempt to switch back to primary

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // ── Unified Light Chrome: status bar, navigation bar, cold-start background ──
        applyUnifiedLightSystemBars();

        // ── Root layout (unified light — seamless from top status bar to bottom nav bar) ──
        RelativeLayout root = new RelativeLayout(this);
        root.setBackgroundColor(Color.parseColor("#FFFFFF"));
        root.setLayoutParams(new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT,
                RelativeLayout.LayoutParams.MATCH_PARENT));
        root.setFitsSystemWindows(true);

        // ── Branded offline/error view (bundled asset template) ──
        offlineView = new RelativeLayout(this);
        offlineView.setBackgroundColor(Color.parseColor("#FFFFFF"));
        offlineView.setVisibility(View.GONE);
        RelativeLayout.LayoutParams ovLp = new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT,
                RelativeLayout.LayoutParams.MATCH_PARENT);
        offlineView.setLayoutParams(ovLp);
        RelativeLayout errWebView = new RelativeLayout(this);
        errWebView.setLayoutParams(new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT,
                RelativeLayout.LayoutParams.MATCH_PARENT));
        WebView errWv = new WebView(this);
        RelativeLayout.LayoutParams ewLp = new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT,
                RelativeLayout.LayoutParams.MATCH_PARENT);
        errWv.setLayoutParams(ewLp);
        WebSettings ews = errWv.getSettings();
        ews.setJavaScriptEnabled(true);
        errWv.addJavascriptInterface(new ErrBridge(), "IboApp");
        errWebView.addView(errWv);
        errWv.loadUrl(ERROR_URL);
        offlineView.addView(errWebView);

        // ── Main WebView ─────────────────────────────────────
        webView = new WebView(this);
        webView.setBackgroundColor(Color.parseColor("#FFFFFF"));
        RelativeLayout.LayoutParams wvLp = new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT,
                RelativeLayout.LayoutParams.MATCH_PARENT);
        webView.setLayoutParams(wvLp);

        // ── Native IBO-TS Light Splash / Loading Overlay ─────
        splashOverlay = buildLightSplashOverlay();

        root.addView(webView);
        root.addView(offlineView);
        root.addView(splashOverlay);
        setContentView(root);

        // Safety timeout: hide splash after max 7s even on slow networks
        new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(this::hideSplashOverlay, 7000);

        configureWebView();

        // Store in-app billing (strictly Cafe Bazaar or Myket AIDL v3)
        String marketType = getMarketType();
        if ("bazaar".equalsIgnoreCase(marketType) || "myket".equalsIgnoreCase(marketType)) {
            billing = new StoreBilling(this, marketType, js -> runOnUiThread(() -> {
                if (webView != null) webView.evaluateJavascript(js, null);
            }));
        }

        if (savedInstanceState != null) {
            webView.restoreState(savedInstanceState);
        } else {
            Uri data = getIntent() != null ? getIntent().getData() : null;
            if (data != null && isAppHost(data)) {
                webView.loadUrl(data.toString());
            } else {
                webView.loadUrl(getTargetUrl());
            }
        }
    }

    private void applyUnifiedLightSystemBars() {
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_TRANSLUCENT_STATUS | WindowManager.LayoutParams.FLAG_TRANSLUCENT_NAVIGATION);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            getWindow().setStatusBarColor(Color.parseColor("#FFFFFF"));
            getWindow().setNavigationBarColor(Color.parseColor("#FFFFFF"));
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            getWindow().setNavigationBarContrastEnforced(false);
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R && getWindow().getInsetsController() != null) {
            int lightMask = android.view.WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                    | android.view.WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
            getWindow().getInsetsController().setSystemBarsAppearance(lightMask, lightMask);
        } else {
            int flags = getWindow().getDecorView().getSystemUiVisibility();
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                flags |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                flags |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
            }
            getWindow().getDecorView().setSystemUiVisibility(flags);
        }
        getWindow().setBackgroundDrawable(new ColorDrawable(Color.parseColor("#FFFFFF")));
    }

    private RelativeLayout buildLightSplashOverlay() {
        RelativeLayout overlay = new RelativeLayout(this);
        android.graphics.drawable.GradientDrawable bg = new android.graphics.drawable.GradientDrawable(
                android.graphics.drawable.GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{Color.parseColor("#FFFFFF"), Color.parseColor("#F8FAFC"), Color.parseColor("#EEF2FF")});
        overlay.setBackground(bg);
        overlay.setLayoutParams(new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT,
                RelativeLayout.LayoutParams.MATCH_PARENT));
        overlay.setClickable(true);

        android.widget.LinearLayout box = new android.widget.LinearLayout(this);
        box.setOrientation(android.widget.LinearLayout.VERTICAL);
        box.setGravity(android.view.Gravity.CENTER);
        RelativeLayout.LayoutParams boxLp = new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.WRAP_CONTENT,
                RelativeLayout.LayoutParams.WRAP_CONTENT);
        boxLp.addRule(RelativeLayout.CENTER_IN_PARENT);
        box.setLayoutParams(boxLp);

        float dp = getResources().getDisplayMetrics().density;

        android.widget.ImageView logo = new android.widget.ImageView(this);
        int logoRes = getResources().getIdentifier("ibots_logo", "raw", getPackageName());
        if (logoRes == 0) logoRes = getResources().getIdentifier("ic_launcher", "drawable", getPackageName());
        if (logoRes != 0) logo.setImageResource(logoRes);
        android.widget.LinearLayout.LayoutParams logoLp = new android.widget.LinearLayout.LayoutParams((int) (96 * dp), (int) (96 * dp));
        logoLp.bottomMargin = (int) (16 * dp);
        logo.setLayoutParams(logoLp);
        box.addView(logo);

        android.widget.TextView title = new android.widget.TextView(this);
        title.setText("IBO-TS");
        title.setTextSize(26);
        title.setTypeface(null, android.graphics.Typeface.BOLD);
        title.setTextColor(Color.parseColor("#0F172A"));
        title.setGravity(android.view.Gravity.CENTER);
        box.addView(title);

        android.widget.TextView sub = new android.widget.TextView(this);
        sub.setText("Smart Algorithmic Trading");
        sub.setTextSize(13);
        sub.setTextColor(Color.parseColor("#4F46E5"));
        sub.setGravity(android.view.Gravity.CENTER);
        android.widget.LinearLayout.LayoutParams subLp = new android.widget.LinearLayout.LayoutParams(
                android.widget.LinearLayout.LayoutParams.WRAP_CONTENT,
                android.widget.LinearLayout.LayoutParams.WRAP_CONTENT);
        subLp.topMargin = (int) (4 * dp);
        subLp.bottomMargin = (int) (24 * dp);
        sub.setLayoutParams(subLp);
        box.addView(sub);

        android.widget.ProgressBar spinner = new android.widget.ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        spinner.setIndeterminate(true);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            spinner.setIndeterminateTintList(android.content.res.ColorStateList.valueOf(Color.parseColor("#4F46E5")));
        }
        android.widget.LinearLayout.LayoutParams spLp = new android.widget.LinearLayout.LayoutParams((int) (180 * dp), (int) (6 * dp));
        spinner.setLayoutParams(spLp);
        box.addView(spinner);

        overlay.addView(box);
        return overlay;
    }

    private void hideSplashOverlay() {
        if (splashOverlay == null || splashOverlay.getVisibility() == View.GONE) return;
        splashOverlay.animate()
                .alpha(0f)
                .setDuration(300)
                .withEndAction(() -> {
                    if (splashOverlay != null) splashOverlay.setVisibility(View.GONE);
                })
                .start();
    }

    @SuppressLint("SetJavaScriptEnabled")
    private void configureWebView() {
        WebSettings ws = webView.getSettings();

        // Core features
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);

        // Layout
        ws.setLoadWithOverviewMode(true);
        ws.setUseWideViewPort(true);
        ws.setBuiltInZoomControls(false);
        ws.setDisplayZoomControls(false);

        // Caching (AppCache removed in API 34 — service worker handles PWA cache)
        ws.setCacheMode(WebSettings.LOAD_DEFAULT);

        // Auth popups (Google Identity Services, Telegram Login Widget)
        ws.setSupportMultipleWindows(true);
        ws.setJavaScriptCanOpenWindowsAutomatically(true);

        // Keep auth cookies inside the app's cookie jar so session-resolve works
        CookieManager.getInstance().setAcceptCookie(true);
        CookieManager.getInstance().setAcceptThirdPartyCookies(webView, true);

        // Security — HTTPS only, no local file access
        ws.setAllowFileAccess(false);
        ws.setAllowContentAccess(false);
        ws.setGeolocationEnabled(false);
        ws.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);

        // Media
        ws.setMediaPlaybackRequiresUserGesture(false);

        // PWA-friendly User-Agent with explicit store marker
        String uaMarket = getMarketType();
        ws.setUserAgentString(
            "Mozilla/5.0 (Linux; Android 12; IBO-TS) " +
            "AppleWebKit/537.36 (KHTML, like Gecko) " +
            "Chrome/120.0.0.0 Mobile Safari/537.36 " +
            "IBO-TS-App/2.6 (market=" + uaMarket + ")"
        );

        webView.setWebViewClient(new IboWebViewClient());
        webView.setWebChromeClient(new IboWebChromeClient());
        webView.addJavascriptInterface(new AppBridge(), "IboApp");

        webView.setClickable(true);
        webView.setFocusable(true);
        webView.setFocusableInTouchMode(true);
        webView.requestFocus();
    }

    // Check if the URI belongs to our verified app hosts (no substring match vulnerabilities)
    private boolean isAppHost(Uri uri) {
        if (uri == null) return false;
        String host = uri.getHost();
        if (host == null || host.trim().isEmpty()) {
            // Local file/asset/data/blob schemes used internally, or relative paths
            String scheme = uri.getScheme();
            return scheme == null || scheme.isEmpty()
                    || scheme.equals("file") || scheme.equals("data")
                    || scheme.equals("blob") || scheme.equals("about");
        }
        host = host.toLowerCase();
        return host.equals("ibo-ts.ir")
                || host.endsWith(".ibo-ts.ir")
                || host.equals("ibo-ts.com")
                || host.endsWith(".ibo-ts.com")
                || host.equals("localhost")
                || host.equals("127.0.0.1");
    }

    // Auth providers must stay in-app so their cookies land in the same jar as the site.
    private boolean isAuthHost(Uri uri) {
        String host = uri.getHost();
        if (host == null) return false;
        host = host.toLowerCase();
        return host.equals("accounts.google.com")
                || host.equals("accounts.youtube.com")
                || host.equals("oauth.telegram.org")
                || host.equals("telegram.org")
                || host.endsWith(".telegram.org");
    }

    // ── Native bridge (Store billing + market identity) ──────
    private class AppBridge {
        @android.webkit.JavascriptInterface
        public String getMarket() { return getMarketType(); }

        @android.webkit.JavascriptInterface
        public String getAppVersion() {
            try {
                return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            } catch (Exception e) {
                return "";
            }
        }

        @android.webkit.JavascriptInterface
        public void startStorePurchase(String sku, String payload) {
            if (billing != null) billing.buy(sku, payload);
        }

        @android.webkit.JavascriptInterface
        public void startBazaarPurchase(String sku, String payload) {
            if (billing != null) billing.buy(sku, payload);
        }

        @android.webkit.JavascriptInterface
        public void startMyketPurchase(String sku, String payload) {
            if (billing != null) billing.buy(sku, payload);
        }

        @android.webkit.JavascriptInterface
        public void purchase(String sku) {
            if (billing != null) billing.buy(sku, "");
        }

        @android.webkit.JavascriptInterface
        public void getStoreProduct(String sku) {
            if (billing != null) billing.getSkuDetails(sku);
        }

        @android.webkit.JavascriptInterface
        public void getBazaarProduct(String sku) {
            if (billing != null) billing.getSkuDetails(sku);
        }

        @android.webkit.JavascriptInterface
        public void getMyketProduct(String sku) {
            if (billing != null) billing.getSkuDetails(sku);
        }

        @android.webkit.JavascriptInterface
        public void syncStorePurchases() {
            if (billing != null) billing.syncPurchases();
        }

        @android.webkit.JavascriptInterface
        public void syncBazaarPurchases() {
            if (billing != null) billing.syncPurchases();
        }

        @android.webkit.JavascriptInterface
        public void syncMyketPurchases() {
            if (billing != null) billing.syncPurchases();
        }

        @android.webkit.JavascriptInterface
        public void consumeStorePurchase(String purchaseToken) {
            if (billing != null) billing.consumePurchase(purchaseToken);
        }

        @android.webkit.JavascriptInterface
        public void consumeBazaarPurchase(String purchaseToken) {
            if (billing != null) billing.consumePurchase(purchaseToken);
        }

        @android.webkit.JavascriptInterface
        public void consumeMyketPurchase(String purchaseToken) {
            if (billing != null) billing.consumePurchase(purchaseToken);
        }

        @android.webkit.JavascriptInterface
        public void triggerHaptic(String kind) {
            runOnUiThread(() -> {
                if (webView != null) {
                    int flag = "warning".equalsIgnoreCase(kind)
                            ? HapticFeedbackConstants.LONG_PRESS
                            : HapticFeedbackConstants.KEYBOARD_TAP;
                    webView.performHapticFeedback(flag);
                }
            });
        }

        @android.webkit.JavascriptInterface
        public String getAppCapabilities() {
            return "{\"platform\":\"android\",\"market\":\"" + getMarketType() + "\",\"jev_copilot\":true,\"bridge_version\":3}";
        }

        @android.webkit.JavascriptInterface
        public void closeApp() {
            runOnUiThread(MainActivity.this::finishAffinity);
        }
    }

    // ── WebViewClient ────────────────────────────────────────
    private class IboWebViewClient extends WebViewClient {

        private boolean handleUrl(WebView view, Uri uri) {
            if (uri == null) return false;
            String scheme = uri.getScheme() != null ? uri.getScheme().toLowerCase() : "";
            // Internal schemes and safe web hosts stay inside WebView
            if (scheme.equals("javascript") || scheme.equals("data") || scheme.equals("blob") || scheme.equals("about") || scheme.equals("file")) {
                return false;
            }
            // Relative URIs (no host or empty scheme) belong to the current page / webview
            String host = uri.getHost();
            if (host == null || host.trim().isEmpty() || scheme.isEmpty()) {
                return false;
            }
            // Keep the site and OAuth providers inside the app: the login callback sets
            // an HttpOnly cookie in this WebView's cookie jar, then /session-resolve
            // exchanges it for the app JWT. Opening them externally would lose the cookie.
            if (isAppHost(uri) || isAuthHost(uri)) {
                return false;
            }
            // Non-web schemes (tg://, intent://, market://) → hand off to the OS
            if (!scheme.equals("http") && !scheme.equals("https")) {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (Exception ignored) {}
                return true;
            }
            // Open all other external URLs in system browser
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, uri));
            } catch (Exception ignored) {}
            return true;
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
            return handleUrl(view, req.getUrl());
        }

        @SuppressWarnings("deprecation")
        @Override
        public boolean shouldOverrideUrlLoading(WebView view, String url) {
            if (url == null) return false;
            return handleUrl(view, Uri.parse(url));
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            super.onPageFinished(view, url);
            hideSplashOverlay();
            // Real page loaded — make sure the offline template is hidden
            if (offlineView.getVisibility() == View.VISIBLE) {
                offlineView.setVisibility(View.GONE);
                webView.setVisibility(View.VISIBLE);
            }
            webView.requestFocus();
            view.evaluateJavascript(
                "(function(){try{if(typeof window.__hideAppSplash==='function'){window.__hideAppSplash();}var s=document.getElementById('app-splash');if(s){s.style.display='none';s.remove();}}catch(e){}})();",
                null
            );
            // Back on the primary host: clear mirror state so future failures
            // can fall back again and onResume stops retrying.
            if (url != null && (url.startsWith("https://ibo-ts.ir") || url.startsWith("https://ibo-ts.com"))) {
                usingMirror = false;
                returningToPrimary = false;
            }
            // Re-deliver any purchased-but-unconfirmed Myket tokens to the web layer
            if (billing != null) billing.syncPurchases();
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest req,
                                    WebResourceError err) {
            // Main-frame failure only
            if (!req.isForMainFrame()) return;

            String cur = req.getUrl() != null ? req.getUrl().toString() : "";

            // Auto-fallback: if the primary host fails on a fresh attempt,
            // silently retry the alternative host or mirror. Only once.
            if (!mirrorTried && (cur.contains("ibo-ts.ir") || cur.contains("ibo-ts.com") || cur.equals("about:blank"))) {
                mirrorTried = true;
                usingMirror = true;
                returningToPrimary = false;
                String fallback = cur.contains("ibo-ts.ir") ? "https://ibo-ts.com" : getMirrorUrl();
                view.loadUrl(fallback);
                return;
            }

            // We tried to return to the primary host from the mirror and it failed:
            // silently go back to the working mirror instead of showing an error.
            if (usingMirror && returningToPrimary) {
                returningToPrimary = false;
                view.loadUrl(getMirrorUrl());
                return;
            }

            // Otherwise show the branded error template
            runOnUiThread(() -> {
                hideSplashOverlay();
                webView.setVisibility(View.GONE);
                offlineView.setVisibility(View.VISIBLE);
            });
        }
    }

    // ── WebChromeClient ──────────────────────────────────────
    private class IboWebChromeClient extends WebChromeClient {

        // No progress UI at all — the app must not look like a plain webview
        @Override
        public boolean onConsoleMessage(ConsoleMessage cm) {
            return true; // suppress in release build
        }

        @Override
        public void onPermissionRequest(PermissionRequest request) {
            request.deny(); // deny mic/camera
        }

        // Google Identity Services / Telegram Login Widget open a popup. Without
        // multi-window support those flows silently fail inside a WebView.
        @Override
        public boolean onCreateWindow(WebView view, boolean isDialog, boolean isUserGesture,
                                      android.os.Message resultMsg) {
            WebView popup = new WebView(MainActivity.this);
            WebSettings ps = popup.getSettings();
            ps.setJavaScriptEnabled(true);
            ps.setDomStorageEnabled(true);
            ps.setDatabaseEnabled(true);
            ps.setSupportMultipleWindows(false);
            ps.setJavaScriptCanOpenWindowsAutomatically(true);
            ps.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
            ps.setAllowFileAccess(false);
            ps.setAllowContentAccess(false);
            ps.setGeolocationEnabled(false);
            ps.setUserAgentString(webView.getSettings().getUserAgentString());
            CookieManager.getInstance().setAcceptCookie(true);
            CookieManager.getInstance().setAcceptThirdPartyCookies(popup, true);

            popup.setWebViewClient(new PopupWebViewClient());
            popup.setWebChromeClient(new WebChromeClient() {
                @Override
                public void onCloseWindow(WebView window) {
                    if (popupDialog != null) popupDialog.dismiss();
                }
            });

            FrameLayout container = new FrameLayout(MainActivity.this);
            container.addView(popup, new FrameLayout.LayoutParams(
                    FrameLayout.LayoutParams.MATCH_PARENT,
                    FrameLayout.LayoutParams.MATCH_PARENT));

            popupDialog = new Dialog(MainActivity.this,
                    android.R.style.Theme_DeviceDefault_Light_NoActionBar);
            popupDialog.setContentView(container);
            popupDialog.setOnDismissListener(d -> {
                popup.stopLoading();
                popup.destroy();
                popupDialog = null;
            });
            popupDialog.show();

            WebView.WebViewTransport transport = (WebView.WebViewTransport) resultMsg.obj;
            transport.setWebView(popup);
            resultMsg.sendToTarget();
            return true;
        }
    }

    // Popup windows stay in-app (OAuth cookies); non-web schemes go to the OS.
    private class PopupWebViewClient extends WebViewClient {
        private boolean handlePopupUrl(WebView v, Uri uri) {
            if (uri == null) return false;
            String scheme = uri.getScheme() != null ? uri.getScheme().toLowerCase() : "";
            if (scheme.equals("javascript") || scheme.equals("data") || scheme.equals("blob") || scheme.equals("about") || scheme.equals("file")) {
                return false;
            }
            String host = uri.getHost();
            if (host == null || host.trim().isEmpty() || scheme.isEmpty()) {
                return false;
            }
            if (isAppHost(uri) || isAuthHost(uri)) {
                return false;
            }
            if (!scheme.equals("http") && !scheme.equals("https")) {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (Exception ignored) {}
                return true;
            }
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, uri));
            } catch (Exception ignored) {}
            return true;
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest req) {
            return handlePopupUrl(v, req.getUrl());
        }

        @SuppressWarnings("deprecation")
        @Override
        public boolean shouldOverrideUrlLoading(WebView v, String url) {
            if (url == null) return false;
            return handlePopupUrl(v, Uri.parse(url));
        }

        @Override
        public void onPageFinished(WebView v, String url) {
            // OAuth returned to our site inside the popup: reload main page when auth succeeded,
            // then close popup dialog safely without racing against active user logins.
            if (url != null && (url.contains("ibo-ts.ir") || url.contains("ibo-ts.com"))) {
                if (url.contains("auth=ok") || url.contains("token=") || url.contains("/api/v1/auth/google/callback")) {
                    runOnUiThread(() -> {
                        webView.loadUrl(getTargetUrl() + "/?auth=ok");
                        new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(() -> {
                            if (popupDialog != null && popupDialog.isShowing()) {
                                popupDialog.dismiss();
                            }
                        }, 1200);
                    });
                }
            }
        }
    }

    // ── Error-page bridge: "تلاش مجدد" reloads the page actually in use ──
    private class ErrBridge {
        @android.webkit.JavascriptInterface
        public void retry() {
            runOnUiThread(() -> {
                offlineView.setVisibility(View.GONE);
                webView.setVisibility(View.VISIBLE);
                // Prefer the primary host on retry; if we were on the mirror,
                // treat this as a return attempt (mirror stays the fallback).
                if (usingMirror) {
                    returningToPrimary = true;
                    webView.loadUrl(getTargetUrl());
                } else {
                    String url = webView.getUrl();
                    webView.loadUrl(url != null ? url : getTargetUrl());
                }
            });
        }
    }

    // ── Back button & gesture navigation ───────────────────────
    private long lastBackPressedTime = 0;
    private Toast exitToast = null;

    @Override
    public void onBackPressed() {
        if (offlineView.getVisibility() == View.VISIBLE) {
            offlineView.setVisibility(View.GONE);
            webView.setVisibility(View.VISIBLE);
            String url = webView.getUrl();
            webView.loadUrl(url != null ? url : getTargetUrl());
            return;
        }
        if (webView.canGoBack()) {
            webView.goBack();
            return;
        }
        if (usingMirror) {
            if (!returningToPrimary) {
                returningToPrimary = true;
                webView.loadUrl(getTargetUrl());
                return;
            }
        }

        long currentTime = System.currentTimeMillis();
        if (currentTime - lastBackPressedTime < 2000) {
            if (exitToast != null) {
                exitToast.cancel();
            }
            super.onBackPressed();
            finishAffinity();
        } else {
            lastBackPressedTime = currentTime;
            String msg = (webView.getUrl() != null && webView.getUrl().contains("ibo-ts.com"))
                    ? "Press back again to exit"
                    : "برای خروج از برنامه، دوباره دکمه بازگشت را بزنید";
            exitToast = Toast.makeText(this, msg, Toast.LENGTH_SHORT);
            exitToast.show();
        }
    }

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_BACK) {
            onBackPressed();
            return true;
        }
        return super.onKeyDown(keyCode, event);
    }

    // ── Myket purchase result ────────────────────────────────
    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        if (intent != null && intent.getData() != null && webView != null) {
            Uri data = intent.getData();
            if (isAppHost(data)) {
                webView.loadUrl(data.toString());
            }
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (billing != null && billing.handleActivityResult(requestCode, resultCode, data)) {
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    // ── Lifecycle ────────────────────────────────────────────
    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        webView.saveState(out);
    }

    @Override
    protected void onResume() {
        super.onResume();
        webView.onResume();
        webView.resumeTimers();
        // If we are currently on the mirror because the primary host was down,
        // silently try the primary host again on every foreground return.
        // If it is still down, onReceivedError sends us back to the mirror
        // without ever showing an error page.
        if (usingMirror && !returningToPrimary) {
            returningToPrimary = true;
            webView.loadUrl(getTargetUrl());
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        webView.onPause();
        webView.pauseTimers();
    }

    @Override
    protected void onDestroy() {
        if (billing != null) {
            billing.dispose();
            billing = null;
        }
        if (webView != null) {
            webView.stopLoading();
            webView.clearHistory();
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}
