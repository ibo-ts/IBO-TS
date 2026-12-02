package com.ibots.admincms;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.SharedPreferences;
import android.hardware.biometrics.BiometricPrompt;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.text.InputType;
import android.view.Gravity;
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
                .setTitle("احراز هویت بیومتریک IBO-TS CMS")
                .setSubtitle("برای ورود به پنل مدیریت اثر انگشت خود را اسکن کنید")
                .setNegativeButton("ورود با رمز عبور", getMainExecutor(), (d, w) -> showLoginUi())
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

    private void showLoginUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER);
        root.setPadding(64, 64, 64, 64);
        root.setBackgroundColor(0xFF020617);

        TextView title = new TextView(this);
        title.setText("ورود به پنل مدیریت IBO-TS");
        title.setTextColor(0xFFFFFFFF);
        title.setTextSize(20f);
        title.setGravity(Gravity.CENTER);
        root.addView(title);

        EditText userInput = new EditText(this);
        userInput.setHint("نام کاربری (Ali.khani0916)");
        userInput.setText("Ali.khani0916");
        userInput.setTextColor(0xFFFFFFFF);
        userInput.setHintTextColor(0xFF94A3B8);
        root.addView(userInput);

        EditText passInput = new EditText(this);
        passInput.setHint("رمز عبور ادمین");
        passInput.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        passInput.setTextColor(0xFFFFFFFF);
        passInput.setHintTextColor(0xFF94A3B8);
        root.addView(passInput);

        Button loginBtn = new Button(this);
        loginBtn.setText("ورود و فعال‌سازی اثر انگشت");
        loginBtn.setOnClickListener(v -> performLogin(
                userInput.getText().toString().trim(),
                passInput.getText().toString()
        ));
        root.addView(loginBtn);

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
