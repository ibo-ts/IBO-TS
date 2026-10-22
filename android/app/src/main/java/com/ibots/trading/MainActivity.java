package com.ibots.trading;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.view.WindowManager;
import android.webkit.ConsoleMessage;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.RelativeLayout;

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
    private MyketBilling billing;

    private static final String TARGET_URL = "https://ibo-ts.com";
    private static final String MIRROR_URL = "https://landing.ibo-ts.com";
    private static final String ERROR_URL  = "file:///android_asset/ibo_error.html";

    private boolean mirrorTried = false;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // ── White chrome: status bar, navigation bar, cold-start background ──
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            getWindow().setStatusBarColor(Color.WHITE);
            getWindow().setNavigationBarColor(Color.WHITE);
        }
        // Light system icons (dark glyphs on white)
        int flags = getWindow().getDecorView().getSystemUiVisibility()
                | View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
                | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        getWindow().getDecorView().setSystemUiVisibility(flags);
        getWindow().setBackgroundDrawable(new ColorDrawable(Color.WHITE));

        // ── Root layout (white — continuation of the app image) ──
        RelativeLayout root = new RelativeLayout(this);
        root.setBackgroundColor(Color.WHITE);
        root.setLayoutParams(new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT,
                RelativeLayout.LayoutParams.MATCH_PARENT));

        // ── Branded offline/error view (bundled asset template) ──
        offlineView = new RelativeLayout(this);
        offlineView.setBackgroundColor(Color.WHITE);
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
        RelativeLayout.LayoutParams wvLp = new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT,
                RelativeLayout.LayoutParams.MATCH_PARENT);
        webView.setLayoutParams(wvLp);

        root.addView(webView);
        root.addView(offlineView);
        setContentView(root);

        configureWebView();

        // Myket in-app billing (required by Myket store policy for digital plans).
        // Purchase results are relayed to the web layer through JS callbacks.
        billing = new MyketBilling(this, js -> runOnUiThread(() -> {
            if (webView != null) webView.evaluateJavascript(js, null);
        }));

        if (savedInstanceState != null) {
            webView.restoreState(savedInstanceState);
        } else {
            webView.loadUrl(TARGET_URL);
        }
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

        // Security — HTTPS only, no local file access
        ws.setAllowFileAccess(false);
        ws.setAllowContentAccess(false);
        ws.setGeolocationEnabled(false);
        ws.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);

        // Media
        ws.setMediaPlaybackRequiresUserGesture(false);

        // PWA-friendly User-Agent (site uses this marker to hide PWA-only CTAs)
        ws.setUserAgentString(
            "Mozilla/5.0 (Linux; Android 12; IBO-TS) " +
            "AppleWebKit/537.36 (KHTML, like Gecko) " +
            "Chrome/120.0.0.0 Mobile Safari/537.36 " +
            "IBO-TS-App/2.2"
        );

        webView.setWebViewClient(new IboWebViewClient());
        webView.setWebChromeClient(new IboWebChromeClient());
        webView.addJavascriptInterface(new AppBridge(), "IboApp");
    }

    // ── Native bridge (Myket billing + market identity) ──────
    private class AppBridge {
        @android.webkit.JavascriptInterface
        public String getMarket() { return "myket"; }

        @android.webkit.JavascriptInterface
        public String getAppVersion() {
            try {
                return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            } catch (Exception e) {
                return "";
            }
        }

        @android.webkit.JavascriptInterface
        public void startMyketPurchase(String sku, String payload) {
            if (billing != null) billing.buy(sku, payload);
        }

        @android.webkit.JavascriptInterface
        public void getMyketProduct(String sku) {
            if (billing != null) billing.getSkuDetails(sku);
        }

        @android.webkit.JavascriptInterface
        public void syncMyketPurchases() {
            if (billing != null) billing.syncPurchases();
        }
    }

    // ── WebViewClient ────────────────────────────────────────
    private class IboWebViewClient extends WebViewClient {

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
            String url = req.getUrl().toString();
            // Keep ibo-ts.com and subdomains inside app
            if (url.contains("ibo-ts.com")
                    || url.startsWith("javascript:")
                    || url.startsWith("blob:")
                    || url.startsWith("about:")) {
                return false;
            }
            // Open all external URLs in system browser
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
            } catch (Exception ignored) {}
            return true;
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            super.onPageFinished(view, url);
            // Real page loaded — make sure the offline template is hidden
            if (offlineView.getVisibility() == View.VISIBLE) {
                offlineView.setVisibility(View.GONE);
                webView.setVisibility(View.VISIBLE);
            }
            // Re-deliver any purchased-but-unconfirmed Myket tokens to the web layer
            if (billing != null) billing.syncPurchases();
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest req,
                                    WebResourceError err) {
            // Main-frame failure only
            if (!req.isForMainFrame()) return;

            // Auto-fallback: if the primary host fails, silently retry the mirror
            // (landing.ibo-ts.com). Only once, only for the primary host.
            String cur = req.getUrl() != null ? req.getUrl().toString() : "";
            if (!mirrorTried && (cur.startsWith("https://ibo-ts.com") || cur.equals("about:blank"))) {
                mirrorTried = true;
                view.loadUrl(MIRROR_URL);
                return;
            }

            // Otherwise show the branded error template
            runOnUiThread(() -> {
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
    }

    // ── Error-page bridge: "تلاش مجدد" reloads the page actually in use ──
    private class ErrBridge {
        @android.webkit.JavascriptInterface
        public void retry() {
            runOnUiThread(() -> {
                offlineView.setVisibility(View.GONE);
                webView.setVisibility(View.VISIBLE);
                String url = webView.getUrl();
                webView.loadUrl(url != null ? url : TARGET_URL);
            });
        }
    }

    // ── Back button ──────────────────────────────────────────
    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_BACK) {
            if (offlineView.getVisibility() == View.VISIBLE) {
                offlineView.setVisibility(View.GONE);
                webView.setVisibility(View.VISIBLE);
                String url = webView.getUrl();
                webView.loadUrl(url != null ? url : TARGET_URL);
                return true;
            }
            if (webView.canGoBack()) {
                webView.goBack();
                return true;
            }
        }
        return super.onKeyDown(keyCode, event);
    }

    // ── Myket purchase result ────────────────────────────────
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
