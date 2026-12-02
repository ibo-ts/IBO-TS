package com.ibots.admincms;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.SharedPreferences;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.hardware.biometrics.BiometricPrompt;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

public class AdminCmsActivity extends Activity {
    private static final String PREFS = "ibo_admin_cms_prefs";
    private static final String KEY_TOKEN = "admin_jwt";
    private static final String KEY_USER = "admin_user";
    private static final String API_LOGIN = "https://ibo-ts.com/api/v1/admin-cms/login";
    private static final String TARGET_URL = "https://ibo-ts.com";

    private String activeToken = "";
    private String activeUser = "Ali.khani0916";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
        String savedToken = prefs.getString(KEY_TOKEN, "");
        String savedUser = prefs.getString(KEY_USER, "Ali.khani0916");

        if (!savedToken.isEmpty() && Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            promptBiometric(savedToken, savedUser);
        } else {
            showLoginUi();
        }
    }

    private void promptBiometric(String savedToken, String savedUser) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.P) {
            showLoginUi();
            return;
        }
        BiometricPrompt prompt = new BiometricPrompt.Builder(this)
                .setTitle("ورود بیومتریک IBO-TS Admin CMS")
                .setSubtitle("برای دسترسی کامل به پنل مدیریت، اثر انگشت را اسکن کنید")
                .setNegativeButton("ورود با نام کاربری و رمز", getMainExecutor(), (d, w) -> showLoginUi())
                .build();

        prompt.authenticate(new CancellationSignal(), getMainExecutor(),
                new BiometricPrompt.AuthenticationCallback() {
                    @Override
                    public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult result) {
                        activeToken = savedToken;
                        activeUser = savedUser;
                        openCmsWebView();
                    }

                    @Override
                    public void onAuthenticationFailed() {
                        Toast.makeText(AdminCmsActivity.this, "اثر انگشت تایید نشد", Toast.LENGTH_SHORT).show();
                    }
                });
    }

    private GradientDrawable roundedBox(int fillColor, int strokeColor, int radiusPx) {
        GradientDrawable gd = new GradientDrawable();
        gd.setColor(fillColor);
        gd.setStroke(2, strokeColor);
        gd.setCornerRadius(radiusPx);
        return gd;
    }

    private void showLoginUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER);
        root.setPadding(56, 56, 56, 56);
        root.setBackgroundColor(0xFF020617);

        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(48, 56, 48, 56);
        card.setBackground(roundedBox(0xFF0F172A, 0xFF1E293B, 36));
        card.setLayoutDirection(View.LAYOUT_DIRECTION_RTL);

        TextView badge = new TextView(this);
        badge.setText("IBO-TS OWNER CMS");
        badge.setTextColor(0xFF22D3EE);
        badge.setTextSize(12f);
        badge.setTypeface(null, Typeface.BOLD);
        badge.setGravity(Gravity.CENTER);
        badge.setPadding(0, 0, 0, 12);
        card.addView(badge);

        TextView title = new TextView(this);
        title.setText("پنل مدیریت جامع ادمین");
        title.setTextColor(0xFFFFFFFF);
        title.setTextSize(20f);
        title.setTypeface(null, Typeface.BOLD);
        title.setGravity(Gravity.CENTER);
        title.setPadding(0, 0, 0, 36);
        card.addView(title);

        EditText userInput = new EditText(this);
        userInput.setHint("نام کاربری ادمین");
        userInput.setText("Ali.khani0916");
        userInput.setTextColor(0xFFFFFFFF);
        userInput.setHintTextColor(0xFF64748B);
        userInput.setPadding(32, 26, 32, 26);
        userInput.setBackground(roundedBox(0xFF020617, 0xFF334155, 24));
        LinearLayout.LayoutParams lpField = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lpField.setMargins(0, 0, 0, 24);
        userInput.setLayoutParams(lpField);
        card.addView(userInput);

        EditText passInput = new EditText(this);
        passInput.setHint("رمز عبور");
        passInput.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        passInput.setTextColor(0xFFFFFFFF);
        passInput.setHintTextColor(0xFF64748B);
        passInput.setPadding(32, 26, 32, 26);
        passInput.setBackground(roundedBox(0xFF020617, 0xFF334155, 24));
        LinearLayout.LayoutParams lpPass = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lpPass.setMargins(0, 0, 0, 36);
        passInput.setLayoutParams(lpPass);
        card.addView(passInput);

        Button loginBtn = new Button(this);
        loginBtn.setText("ورود امن + فعال‌سازی اثر انگشت");
        loginBtn.setTextColor(0xFFFFFFFF);
        loginBtn.setTextSize(14f);
        loginBtn.setTypeface(null, Typeface.BOLD);
        loginBtn.setPadding(32, 28, 32, 28);
        loginBtn.setBackground(roundedBox(0xFF0891B2, 0xFF22D3EE, 24));
        loginBtn.setOnClickListener(v -> performLogin(
                userInput.getText().toString().trim(),
                passInput.getText().toString()
        ));
        card.addView(loginBtn);

        root.addView(card, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT));
        setContentView(root);
    }

    private void performLogin(String username, String password) {
        new Thread(() -> {
            try {
                URL url = new URL(API_LOGIN);
                HttpURLConnection conn = (HttpURLConnection) url.openConnection();
                conn.setRequestMethod("POST");
                conn.setRequestProperty("Content-Type", "application/json");
                conn.setRequestProperty("X-Admin-App-Client", "IBO-TS-ADMIN-APK/1.0");
                conn.setDoOutput(true);

                JSONObject body = new JSONObject();
                body.put("username", username);
                body.put("password", password);
                try (OutputStream os = conn.getOutputStream()) {
                    os.write(body.toString().getBytes(StandardCharsets.UTF_8));
                }

                int code = conn.getResponseCode();
                BufferedReader br = new BufferedReader(new InputStreamReader(
                        code >= 400 ? conn.getErrorStream() : conn.getInputStream(),
                        StandardCharsets.UTF_8
                ));
                StringBuilder sb = new StringBuilder();
                String line;
                while ((line = br.readLine()) != null) sb.append(line);
                JSONObject resp = new JSONObject(sb.toString());

                if (code == 200 && resp.has("access_token")) {
                    activeToken = resp.getString("access_token");
                    activeUser = resp.optString("username", username);
                    getSharedPreferences(PREFS, MODE_PRIVATE)
                            .edit()
                            .putString(KEY_TOKEN, activeToken)
                            .putString(KEY_USER, activeUser)
                            .apply();
                    runOnUiThread(this::openCmsWebView);
                } else {
                    String err = resp.optString("detail", "خطا در ورود ادمین");
                    runOnUiThread(() -> Toast.makeText(this, err, Toast.LENGTH_LONG).show());
                }
            } catch (Exception e) {
                runOnUiThread(() -> Toast.makeText(this, "خطای شبکه: " + e.getMessage(), Toast.LENGTH_LONG).show());
            }
        }).start();
    }

    @SuppressLint("SetJavaScriptEnabled")
    private void openCmsWebView() {
        WebView webView = new WebView(this);
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        webView.addJavascriptInterface(new Object() {
            @JavascriptInterface
            public String getAdminToken() {
                return activeToken;
            }

            @JavascriptInterface
            public String getAdminUsername() {
                return activeUser;
            }
        }, "IboAdminApp");
        webView.setWebViewClient(new WebViewClient());
        webView.loadUrl(TARGET_URL);
        setContentView(webView);
    }
}
