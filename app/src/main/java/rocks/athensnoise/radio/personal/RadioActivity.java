package rocks.athensnoise.radio.personal;

import android.app.Activity;
import android.content.Context;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.media.AudioManager;
import android.os.Bundle;
import android.view.ViewGroup;
import android.webkit.WebView;

public final class RadioActivity extends Activity {
    private WebView screen;
    private static int skinColor = 0xff282a36;
    private static boolean useDarkIcons;

    static void setSkinBars(Context context, int color, boolean lightSurface) {
        skinColor = color;
        useDarkIcons = lightSurface;
        if (context instanceof RadioActivity) ((RadioActivity) context).paintSystemBars();
    }

    private void paintSystemBars() {
        Window window = getWindow();
        window.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
        window.setStatusBarColor(skinColor);
        window.setNavigationBarColor(skinColor);
        View decor = window.getDecorView();
        int flags = decor.getSystemUiVisibility();
        int lightBars = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        decor.setSystemUiVisibility(useDarkIcons ? flags | lightBars : flags & ~lightBars);
    }

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        requestWindowFeature(android.view.Window.FEATURE_NO_TITLE);
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        paintSystemBars();
        screen = RadioEngine.attach(this);
        setContentView(screen);
    }
    @Override public void onDestroy() {
        if (screen != null && screen.getParent() instanceof ViewGroup) {
            ((ViewGroup) screen.getParent()).removeView(screen);
        }
        RadioEngine.detach(screen);
        super.onDestroy();
    }
}
