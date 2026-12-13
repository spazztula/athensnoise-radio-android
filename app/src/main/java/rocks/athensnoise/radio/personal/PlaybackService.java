package rocks.athensnoise.radio.personal;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.media.AudioManager;
import android.media.MediaMetadata;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.os.IBinder;

public final class PlaybackService extends Service {
    static PlaybackService instance;
    private static final String STATION_NAME = "ATHENSNOISE Radio";
    private static final String CHANNEL = "live-radio";
    private static final String STOP = "rocks.athensnoise.radio.personal.STOP";
    private static final int NOTICE = 1;
    private MediaSession session;
    private NotificationManager notices;
    private PendingIntent showApp, stopAudio;
    private boolean foreground;
    private final BroadcastReceiver unplugged = new BroadcastReceiver() {
        @Override public void onReceive(Context context, Intent intent) { RadioEngine.stop(); }
    };
    @Override public void onCreate() {
        super.onCreate();
        instance = this;
        notices = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        notices.createNotificationChannel(new NotificationChannel(CHANNEL, "Live radio", NotificationManager.IMPORTANCE_LOW));
        session = new MediaSession(this, STATION_NAME);
        session.setCallback(new MediaSession.Callback() {
            @Override public void onPlay() { RadioEngine.play(); }
            @Override public void onPause() { RadioEngine.stop(); }
            @Override public void onStop() { RadioEngine.stop(); }
        });
        showApp = PendingIntent.getActivity(this, 0, new Intent(this, RadioActivity.class), PendingIntent.FLAG_IMMUTABLE);
        stopAudio = PendingIntent.getService(this, 1, new Intent(this, PlaybackService.class).setAction(STOP), PendingIntent.FLAG_IMMUTABLE);
        session.setSessionActivity(showApp);
        registerReceiver(unplugged, new IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY));
    }
    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        if (!foreground) {
            startForeground(NOTICE, notification());
            foreground = true;
        }
        if (intent != null && STOP.equals(intent.getAction())) RadioEngine.stop();
        refresh();
        return START_NOT_STICKY;
    }
    private Notification notification() {
        Notification.MediaStyle style = new Notification.MediaStyle().setMediaSession(session.getSessionToken()).setShowActionsInCompactView(0);
        return new Notification.Builder(this, CHANNEL).setSmallIcon(android.R.drawable.ic_media_play)
            .setContentTitle(RadioEngine.title).setContentText(RadioEngine.artist).setSubText(STATION_NAME).setContentIntent(showApp)
            .setShowWhen(false).setOnlyAlertOnce(true).setOngoing(true).setVisibility(Notification.VISIBILITY_PUBLIC)
            .addAction(android.R.drawable.ic_media_pause, "Stop", stopAudio).setStyle(style).build();
    }
    void refresh() {
        if (!foreground) return;
        if (!RadioEngine.running()) {
            session.setActive(false);
            foreground = false;
            RadioEngine.requested = false;
            stopForeground(STOP_FOREGROUND_REMOVE);
            stopSelf();
            return;
        }
        int state = "playing".equals(RadioEngine.state) ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_BUFFERING;
        session.setMetadata(new MediaMetadata.Builder().putString(MediaMetadata.METADATA_KEY_TITLE, RadioEngine.title)
            .putString(MediaMetadata.METADATA_KEY_ARTIST, RadioEngine.artist).putString(MediaMetadata.METADATA_KEY_ALBUM, RadioEngine.album).build());
        session.setPlaybackState(new PlaybackState.Builder().setActions(PlaybackState.ACTION_STOP | PlaybackState.ACTION_PLAY |
            PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE).setState(state, PlaybackState.PLAYBACK_POSITION_UNKNOWN, 1f).build());
        session.setActive(true);
        notices.notify(NOTICE, notification());
    }
    @Override public void onDestroy() {
        instance = null;
        unregisterReceiver(unplugged);
        session.release();
        // A system-initiated stop must also disconnect the stream.
        if (foreground) { RadioEngine.requested = false; RadioEngine.stop(); }
        RadioEngine.releaseIfIdle();
        super.onDestroy();
    }
    @Override public IBinder onBind(Intent intent) { return null; }
}
