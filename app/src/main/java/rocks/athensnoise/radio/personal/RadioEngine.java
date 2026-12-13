package rocks.athensnoise.radio.personal;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.MutableContextWrapper;
import android.os.Handler;
import android.os.Looper;
import android.view.ViewGroup;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.IOException;

final class RadioEngine {
    static final String PAGE = "https://appassets.androidplatform.net/assets/player.html";
    static WebView web;
    static MutableContextWrapper windowContext;
    static boolean visible, requested;
    static String state = "stopped", title = "ATHENSNOISE Radio", artist = "", album = "";
    private static final Handler main = new Handler(Looper.getMainLooper());

    static WebView attach(Activity activity) {
        visible = true;
        if (web == null) {
            windowContext = new MutableContextWrapper(activity);
            web = new WebView(windowContext);
            web.setBackgroundColor(0xff282a36);
            WebSettings settings = web.getSettings();
            settings.setUserAgentString("Athensnoise-Player4Android/" + BuildConfig.VERSION_NAME);
            settings.setJavaScriptEnabled(true);
            settings.setDomStorageEnabled(true);
            settings.setAllowFileAccess(false);
            settings.setAllowContentAccess(false);
            settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
            // Playback is initiated by the dial or by an explicit system media control.
            settings.setMediaPlaybackRequiresUserGesture(false);
            web.setWebViewClient(new LocalPage());
            web.addJavascriptInterface(new Bridge(web), "AndroidRadio");
            web.loadUrl(PAGE);
        } else {
            windowContext.setBaseContext(activity);
            if (web.getParent() instanceof ViewGroup) ((ViewGroup) web.getParent()).removeView(web);
        }
        return web;
    }
    static void detach(WebView screen) {
        if (web != screen || web == null || web.getParent() != null) return;
        visible = false;
        windowContext.setBaseContext(web.getContext().getApplicationContext());
        releaseIfIdle();
    }
    static boolean running() { return "playing".equals(state) || "loading".equals(state); }
    static void releaseIfIdle() {
        if (visible || running() || web == null) return;
        WebView old = web;
        web = null;
        windowContext = null;
        old.removeJavascriptInterface("AndroidRadio");
        old.destroy();
        title = "ATHENSNOISE Radio"; artist = ""; album = "";
    }
    static void stop() {
        if (web != null) web.evaluateJavascript("if (typeof stop === 'function') stop()", null);
    }
    static void play() {
        if (web != null) web.evaluateJavascript("if (typeof start === 'function' && !wanted) start()", null);
    }
    static final class LocalPage extends WebViewClient {
        @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            if (!PAGE.equals(request.getUrl().toString())) return null;
            try {
                return new WebResourceResponse("text/html", "UTF-8", view.getContext().getAssets().open("player.html"));
            } catch (IOException error) { return new WebResourceResponse("text/plain", "UTF-8", null); }
        }
        @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) { return true; }
    }
    static final class Bridge {
        private final WebView owner;
        Bridge(WebView view) { owner = view; }
        @JavascriptInterface public void setSystemBars(final int color, final boolean lightSurface) {
            main.post(new Runnable() {
                @Override public void run() {
                    if (owner == web) RadioActivity.setSkinBars(windowContext.getBaseContext(), color, lightSurface);
                }
            });
        }
        @JavascriptInterface public void update(final String next, final String song, final String band, final String record) {
            main.post(new Runnable() {
                @Override public void run() {
                    if (owner != web) return;
                    if (!"playing".equals(next) && !"loading".equals(next) && !"stopped".equals(next) && !"error".equals(next)) return;
                    if (next.equals(state) && song.equals(title) && band.equals(artist) && record.equals(album)) return;
                    state = next; title = song; artist = band; album = record;
                    Context context = owner.getContext().getApplicationContext();
                    if (running() && !requested) {
                        requested = true;
                        try { context.startForegroundService(new Intent(context, PlaybackService.class)); }
                        catch (RuntimeException error) { requested = false; stop(); }
                    }
                    if (PlaybackService.instance != null) PlaybackService.instance.refresh();
                    releaseIfIdle();
                }
            });
        }
    }
}
