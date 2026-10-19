package com.ibots.trading;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.webkit.ConsoleMessage;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.RelativeLayout;
import android.widget.TextView;

public class MainActivity extends Activity {

    private WebView     webView;
    private ProgressBar progressBar;
    private LinearLayout offlineView;

    private static final String TARGET_URL = "https://ibo-ts.com";

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // ── Root layout ──────────────────────────────────────
        RelativeLayout root = new RelativeLayout(this);
        root.setBackgroundColor(0xFF0F0F23);
        root.setLayoutParams(new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT,
                RelativeLayout.LayoutParams.MATCH_PARENT));

        // ── Progress bar (top) ───────────────────────────────
        progressBar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        RelativeLayout.LayoutParams pbLp = new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT, 6);
        pbLp.addRule(RelativeLayout.ALIGN_PARENT_TOP);
        progressBar.setLayoutParams(pbLp);
        progressBar.setMax(100);
        progressBar.getProgressDrawable().setColorFilter(
                0xFF4F46E5, android.graphics.PorterDuff.Mode.SRC_IN);
        progressBar.setVisibility(View.GONE);

        // ── Offline/error view ───────────────────────────────
        offlineView = new LinearLayout(this);
        offlineView.setOrientation(LinearLayout.VERTICAL);
        offlineView.setGravity(0x11); // CENTER
        offlineView.setBackgroundColor(0xFF0F0F23);
        offlineView.setVisibility(View.GONE);
        RelativeLayout.LayoutParams ovLp = new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT,
                RelativeLayout.LayoutParams.MATCH_PARENT);
        offlineView.setLayoutParams(ovLp);

        TextView offlineIcon = new TextView(this);
        offlineIcon.setText("📡");
        offlineIcon.setTextSize(48);
        offlineIcon.setGravity(0x11);

        TextView offlineMsg = new TextView(this);
        offlineMsg.setText("اتصال به اینترنت برقرار نیست\nلطفاً اتصال خود را بررسی کنید");
        offlineMsg.setTextColor(0xFF94A3B8);
        offlineMsg.setTextSize(16);
        offlineMsg.setGravity(0x11); // CENTER
        offlineMsg.setPadding(32, 16, 32, 16);

        TextView retryBtn = new TextView(this);
        retryBtn.setText("تلاش مجدد");
        retryBtn.setTextColor(0xFFFFFFFF);
        retryBtn.setBackgroundColor(0xFF4F46E5);
        retryBtn.setPadding(48, 24, 48, 24);
        retryBtn.setGravity(0x11);
        retryBtn.setOnClickListener(v -> {
            offlineView.setVisibility(View.GONE);
            webView.setVisibility(View.VISIBLE);
            webView.reload();
        });

        offlineView.addView(offlineIcon);
        offlineView.addView(offlineMsg);
        offlineView.addView(retryBtn);

        // ── WebView ──────────────────────────────────────────
        webView = new WebView(this);
        RelativeLayout.LayoutParams wvLp = new RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.MATCH_PARENT,
                RelativeLayout.LayoutParams.MATCH_PARENT);
        webView.setLayoutParams(wvLp);

        root.addView(webView);
        root.addView(offlineView);
        root.addView(progressBar);
        setContentView(root);

        configureWebView();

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

        // PWA-friendly User-Agent
        ws.setUserAgentString(
            "Mozilla/5.0 (Linux; Android 12; IBO-TS) " +
            "AppleWebKit/537.36 (KHTML, like Gecko) " +
            "Chrome/120.0.0.0 Mobile Safari/537.36 " +
            "IBO-TS-App/2.1"
        );

        webView.setWebViewClient(new IboWebViewClient());
        webView.setWebChromeClient(new IboWebChromeClient());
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
            progressBar.setVisibility(View.GONE);
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest req,
                                    WebResourceError err) {
            // Show offline screen only for main frame errors
            if (req.isForMainFrame()) {
                webView.setVisibility(View.GONE);
                offlineView.setVisibility(View.VISIBLE);
                progressBar.setVisibility(View.GONE);
            }
        }
    }

    // ── WebChromeClient ──────────────────────────────────────
    private class IboWebChromeClient extends WebChromeClient {

        @Override
        public void onProgressChanged(WebView view, int progress) {
            if (progress < 100) {
                progressBar.setVisibility(View.VISIBLE);
                progressBar.setProgress(progress);
            } else {
                progressBar.setVisibility(View.GONE);
            }
        }

        @Override
        public boolean onConsoleMessage(ConsoleMessage cm) {
            return true; // suppress in release build
        }

        @Override
        public void onPermissionRequest(PermissionRequest request) {
            request.deny(); // deny mic/camera
        }
    }

    // ── Back button ──────────────────────────────────────────
    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_BACK) {
            if (offlineView.getVisibility() == View.VISIBLE) {
                finish();
                return true;
            }
            if (webView.canGoBack()) {
                webView.goBack();
                return true;
            }
        }
        return super.onKeyDown(keyCode, event);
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
        if (webView != null) {
            webView.stopLoading();
            webView.clearHistory();
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}
