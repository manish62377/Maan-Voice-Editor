package com.multivoicestudio.app;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.speech.tts.TextToSpeech;
import android.util.Base64;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.DownloadListener;
import android.webkit.JavascriptInterface;
import android.webkit.URLUtil;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.util.Locale;

public class MainActivity extends Activity {

    private static final int FILE_CHOOSER_REQ = 1001;
    private WebView webView;
    private WebView browserWebView;
    private LinearLayout browserContainer;
    private TextToSpeech tts;
    private boolean ttsReady = false;
    private ValueCallback<Uri[]> filePathCallback;

    private void openInAppBrowser(String url) {
        runOnUiThread(() -> {
            if (browserContainer != null && browserWebView != null) {
                browserWebView.loadUrl(url);
                browserContainer.setVisibility(View.VISIBLE);
            }
        });
    }

    private void closeInAppBrowser() {
        runOnUiThread(() -> {
            if (browserContainer != null) {
                browserContainer.setVisibility(View.GONE);
            }
        });
    }

    private void enqueueDownload(String url, String contentDisposition, String mimetype) {
        try {
            DownloadManager.Request req = new DownloadManager.Request(Uri.parse(url));
            String fname = URLUtil.guessFileName(url, contentDisposition, mimetype);
            req.setTitle(fname);
            req.setDescription("Saving to Downloads/MultiVoiceStudio");
            req.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            req.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, "MultiVoiceStudio/" + fname);
            DownloadManager dm = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
            if (dm != null) dm.enqueue(req);
            runOnUiThread(() -> Toast.makeText(this, "Downloading: " + fname, Toast.LENGTH_SHORT).show());
        } catch (Exception e) {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
            } catch (Exception ex) {
                runOnUiThread(() -> Toast.makeText(this, "Cannot open download link: " + ex.getMessage(), Toast.LENGTH_SHORT).show());
            }
        }
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // Initialize offline Android Hindi/English TTS fallback
        tts = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS) {
                ttsReady = true;
                int res = tts.setLanguage(new Locale("hi", "IN"));
                if (res == TextToSpeech.LANG_MISSING_DATA || res == TextToSpeech.LANG_NOT_SUPPORTED) {
                    tts.setLanguage(Locale.US);
                }
            }
        });

        webView = new WebView(this);
        webView.setLayerType(View.LAYER_TYPE_HARDWARE, null);
        webView.setBackgroundColor(Color.parseColor("#000000"));
        webView.setFitsSystemWindows(true);

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            webView.setOnApplyWindowInsetsListener((View v, WindowInsets insets) -> {
                android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.systemBars());
                v.setPadding(bars.left, bars.top, bars.right, bars.bottom);
                return insets;
            });
        }

        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        ws.setAllowFileAccess(true);
        ws.setAllowContentAccess(true);
        ws.setMediaPlaybackRequiresUserGesture(false);
        ws.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        ws.setUseWideViewPort(true);
        ws.setLoadWithOverviewMode(true);

        webView.addJavascriptInterface(new AndroidBridge(), "AndroidBridge");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String host = uri.getHost() != null ? uri.getHost() : "";
                if (uri.toString().startsWith("file://")
                        || host.equals("127.0.0.1")
                        || host.equals("localhost")
                        || host.endsWith(".trycloudflare.com")) {
                    return false;
                }
                if (host.contains("pixabay.com") || host.contains("mixkit.co")) {
                    openInAppBrowser(uri.toString());
                    return true;
                }
                startActivity(new Intent(Intent.ACTION_VIEW, uri));
                return true;
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(
                    WebView view,
                    ValueCallback<Uri[]> callback,
                    FileChooserParams params
            ) {
                if (filePathCallback != null) {
                    filePathCallback.onReceiveValue(null);
                }
                filePathCallback = callback;
                try {
                    Intent intent = params.createIntent();
                    intent.setType("*/*");
                    intent.putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"video/*", "audio/*", "application/json", "text/plain"});
                    startActivityForResult(Intent.createChooser(intent, "Select File (Video / Audio / Project)"), FILE_CHOOSER_REQ);
                    return true;
                } catch (Exception e) {
                    filePathCallback = null;
                    return false;
                }
            }
        });

        webView.setDownloadListener((DownloadListener) (url, userAgent, contentDisposition, mimetype, contentLength) ->
                enqueueDownload(url, contentDisposition, mimetype));

        // Build clean secondary in-app browser tab for Pixabay / Mixkit SFX browsing
        browserContainer = new LinearLayout(this);
        browserContainer.setOrientation(LinearLayout.VERTICAL);
        browserContainer.setBackgroundColor(Color.parseColor("#000000"));
        browserContainer.setVisibility(View.GONE);

        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setBackgroundColor(Color.parseColor("#09090d"));
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(16, 12, 16, 12);

        Button btnBackStudio = new Button(this);
        btnBackStudio.setText("← Back to Studio");
        btnBackStudio.setTextColor(Color.parseColor("#00e5d4"));
        btnBackStudio.setBackgroundColor(Color.TRANSPARENT);
        btnBackStudio.setOnClickListener(v -> closeInAppBrowser());

        Button btnPix = new Button(this);
        btnPix.setText("Pixabay");
        btnPix.setTextColor(Color.WHITE);
        btnPix.setBackgroundColor(Color.TRANSPARENT);
        btnPix.setOnClickListener(v -> openInAppBrowser("https://pixabay.com/sound-effects/"));

        Button btnMix = new Button(this);
        btnMix.setText("Mixkit");
        btnMix.setTextColor(Color.WHITE);
        btnMix.setBackgroundColor(Color.TRANSPARENT);
        btnMix.setOnClickListener(v -> openInAppBrowser("https://mixkit.co/free-sound-effects/"));

        bar.addView(btnBackStudio);
        bar.addView(btnPix);
        bar.addView(btnMix);

        browserWebView = new WebView(this);
        WebSettings bws = browserWebView.getSettings();
        bws.setJavaScriptEnabled(true);
        bws.setDomStorageEnabled(true);
        bws.setMediaPlaybackRequiresUserGesture(false);
        browserWebView.setWebViewClient(new WebViewClient());
        browserWebView.setDownloadListener((url, ua, cd, mime, len) -> enqueueDownload(url, cd, mime));

        browserContainer.addView(bar, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT));
        browserContainer.addView(browserWebView, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        FrameLayout rootFrame = new FrameLayout(this);
        rootFrame.addView(webView, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT));
        rootFrame.addView(browserContainer, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT));

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            rootFrame.setOnApplyWindowInsetsListener((View v, WindowInsets insets) -> {
                android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.systemBars());
                v.setPadding(bars.left, bars.top, bars.right, bars.bottom);
                return insets;
            });
        }

        setContentView(rootFrame);
        webView.loadUrl("file:///android_asset/www/index.html");
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == FILE_CHOOSER_REQ && filePathCallback != null) {
            Uri[] results = null;
            if (resultCode == RESULT_OK && data != null) {
                Uri uri = data.getData();
                if (uri != null) {
                    results = new Uri[]{uri};
                }
            }
            filePathCallback.onReceiveValue(results);
            filePathCallback = null;
        } else {
            super.onActivityResult(requestCode, resultCode, data);
        }
    }

    @Override
    public void onBackPressed() {
        if (browserContainer != null && browserContainer.getVisibility() == View.VISIBLE) {
            if (browserWebView != null && browserWebView.canGoBack()) {
                browserWebView.goBack();
            } else {
                closeInAppBrowser();
            }
            return;
        }
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        if (tts != null) {
            tts.stop();
            tts.shutdown();
        }
        if (browserWebView != null) {
            browserWebView.destroy();
        }
        if (webView != null) {
            webView.destroy();
        }
        super.onDestroy();
    }

    public class AndroidBridge {

        @JavascriptInterface
        public void speak(String text, float pitch, float rate, String langTag) {
            runOnUiThread(() -> {
                if (!ttsReady || tts == null || text == null || text.trim().isEmpty()) {
                    return;
                }
                Locale loc = (langTag != null && langTag.startsWith("en"))
                        ? new Locale("en", "IN")
                        : new Locale("hi", "IN");
                int avail = tts.setLanguage(loc);
                if (avail == TextToSpeech.LANG_MISSING_DATA || avail == TextToSpeech.LANG_NOT_SUPPORTED) {
                    tts.setLanguage(Locale.US);
                }
                tts.setPitch(Math.max(0.5f, Math.min(2.0f, pitch)));
                tts.setSpeechRate(Math.max(0.5f, Math.min(2.0f, rate)));
                tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "mvs_" + System.currentTimeMillis());
            });
        }

        @JavascriptInterface
        public void stopSpeak() {
            runOnUiThread(() -> {
                if (tts != null) {
                    tts.stop();
                }
            });
        }

        @JavascriptInterface
        public boolean saveBase64File(String filename, String mimeType, String base64Data) {
            try {
                byte[] bytes = Base64.decode(base64Data, Base64.DEFAULT);
                String safeName = filename.replaceAll("[^a-zA-Z0-9._-]", "_");

                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    ContentValues cv = new ContentValues();
                    cv.put(MediaStore.Downloads.DISPLAY_NAME, safeName);
                    cv.put(MediaStore.Downloads.MIME_TYPE, mimeType != null ? mimeType : "audio/mpeg");
                    cv.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/MultiVoiceStudio");
                    ContentResolver resolver = getContentResolver();
                    Uri uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, cv);
                    if (uri == null) return false;
                    try (OutputStream out = resolver.openOutputStream(uri)) {
                        if (out == null) return false;
                        out.write(bytes);
                    }
                } else {
                    File dir = new File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "MultiVoiceStudio");
                    if (!dir.exists()) dir.mkdirs();
                    File outFile = new File(dir, safeName);
                    try (FileOutputStream fos = new FileOutputStream(outFile)) {
                        fos.write(bytes);
                    }
                }
                runOnUiThread(() -> Toast.makeText(
                        MainActivity.this,
                        "Saved: Downloads/MultiVoiceStudio/" + safeName,
                        Toast.LENGTH_LONG
                ).show());
                return true;
            } catch (Exception e) {
                runOnUiThread(() -> Toast.makeText(
                        MainActivity.this,
                        "Save error: " + e.getMessage(),
                        Toast.LENGTH_LONG
                ).show());
                return false;
            }
        }

        @JavascriptInterface
        public void openSfxBrowser(String url) {
            openInAppBrowser(url);
        }

        @JavascriptInterface
        public void toast(String message) {
            runOnUiThread(() -> Toast.makeText(MainActivity.this, message, Toast.LENGTH_SHORT).show());
        }
    }
}
