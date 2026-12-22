package id.tocfl.harian;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import androidx.webkit.WebViewAssetLoader;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Locale;
import java.util.Set;

/**
 * Shows the web app from assets/www through WebViewAssetLoader (a real https origin, so
 * fetch() of strokes/*.json and localStorage work) and gives it speech through Android TTS.
 */
public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final String START = "https://" + HOST + "/assets/www/index.html";

    private WebView web;
    private TextToSpeech tts;
    private volatile boolean ttsReady = false;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        web = new WebView(this);
        // Same red as the launch screen, so there is no white flash before the page paints
        web.setBackgroundColor(0xFFB3122A);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);

        final WebViewAssetLoader loader = new WebViewAssetLoader.Builder()
                .setDomain(HOST)
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                return loader.shouldInterceptRequest(request.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                if (HOST.equals(u.getHost())) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception ignored) { }
                return true;
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                pushVoices();
            }
        });
        web.setWebChromeClient(new WebChromeClient());
        web.addJavascriptInterface(new TtsBridge(), "AndroidTTS");
        web.addJavascriptInterface(new AppBridge(), "AndroidApp");

        tts = new TextToSpeech(this, status -> {
            ttsReady = status == TextToSpeech.SUCCESS;
            if (!ttsReady) return;
            tts.setLanguage(Locale.TAIWAN);
            tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                @Override public void onStart(String id) { }
                @Override public void onDone(String id) { done(id, true); }
                @Override public void onError(String id) { done(id, false); }
                @Override public void onStop(String id, boolean interrupted) { done(id, false); }
            });
            runOnUiThread(this::pushVoices);
        });

        if (savedInstanceState != null) web.restoreState(savedInstanceState);
        else web.loadUrl(START);

        Updater.check(this, false);
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    protected void onResume() {
        super.onResume();
        Updater.resumePendingInstall(this);
    }

    /** Back closes the open panel or overlay inside the app first; only then leaves. */
    @Override
    public void onBackPressed() {
        web.evaluateJavascript(
                "(function(){var p=document.getElementById('pop');if(p&&!p.hidden){p.hidden=true;return 1}"
                        + "var o=document.getElementById('ov');if(o&&!o.hidden){var b=o.querySelector('[data-act=close]');if(b){b.click();return 1}}return 0})()",
                v -> { if ("0".equals(v)) MainActivity.super.onBackPressed(); });
    }

    @Override
    protected void onDestroy() {
        if (tts != null) { tts.stop(); tts.shutdown(); }
        web.destroy();
        super.onDestroy();
    }

    private void done(String id, boolean ok) {
        runOnUiThread(() -> web.evaluateJavascript(
                "window.__ttsDone&&__ttsDone(" + JSONObject.quote(id) + "," + ok + ")", null));
    }

    private String voicesJson() {
        JSONArray arr = new JSONArray();
        if (!ttsReady) return "[]";
        try {
            Set<Voice> vs = tts.getVoices();
            if (vs == null) return "[]";
            for (Voice v : vs) {
                Locale l = v.getLocale();
                if (!"zh".equals(l.getLanguage())) continue;
                String c = l.getCountry();
                if ("HK".equals(c) || "MO".equals(c)) continue; // Cantonese
                JSONObject o = new JSONObject();
                o.put("name", v.getName());
                o.put("voiceURI", v.getName());
                o.put("lang", "zh-" + (c.isEmpty() ? "CN" : c));
                o.put("localService", !v.isNetworkConnectionRequired());
                arr.put(o);
            }
        } catch (Exception ignored) { }
        return arr.toString();
    }

    private void pushVoices() {
        web.evaluateJavascript("window.__ttsVoices&&__ttsVoices(" + voicesJson() + ")", null);
    }

    /** window.AndroidTTS — used by the speechSynthesis shim in index.html. */
    private class TtsBridge {
        @JavascriptInterface
        public String voices() { return voicesJson(); }

        @JavascriptInterface
        public void speak(String id, String text, String lang, float rate, float pitch, String voiceName) {
            if (!ttsReady) { done(id, false); return; }
            Voice chosen = null;
            if (voiceName != null && !voiceName.isEmpty() && tts.getVoices() != null) {
                for (Voice v : tts.getVoices()) if (v.getName().equals(voiceName)) { chosen = v; break; }
            }
            if (chosen != null) tts.setVoice(chosen);
            else tts.setLanguage(Locale.forLanguageTag(lang == null || lang.isEmpty() ? "zh-TW" : lang));
            tts.setSpeechRate(rate > 0 ? rate : 1f);
            tts.setPitch(pitch > 0 ? pitch : 1f);
            Bundle b = new Bundle();
            b.putString(TextToSpeech.Engine.KEY_PARAM_UTTERANCE_ID, id);
            int r = tts.speak(text, TextToSpeech.QUEUE_ADD, b, id);
            if (r != TextToSpeech.SUCCESS) done(id, false);
        }

        @JavascriptInterface
        public void stop() { if (ttsReady) tts.stop(); }
    }

    /** window.AndroidApp — app version and manual update check, shown in the app's settings. */
    private class AppBridge {
        @JavascriptInterface
        public String version() { return BuildConfig.VERSION_NAME; }

        @JavascriptInterface
        public void checkUpdate() { runOnUiThread(() -> Updater.check(MainActivity.this, true)); }

        /** Status bar and navigation bar heights in dp ("top,bottom"), so the opening screen can line its logo up with the system splash. */
        @JavascriptInterface
        public String bars() {
            float d = getResources().getDisplayMetrics().density;
            return Math.round(dim("status_bar_height") / d) + "," + Math.round(dim("navigation_bar_height") / d);
        }
    }

    private int dim(String name) {
        int id = getResources().getIdentifier(name, "dimen", "android");
        return id > 0 ? getResources().getDimensionPixelSize(id) : 0;
    }
}
