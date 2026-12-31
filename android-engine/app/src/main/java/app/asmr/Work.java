package app.asmr;
import android.app.*;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.database.Cursor;
import android.net.Uri;
import android.os.*;
import android.provider.OpenableColumns;
import com.chaquo.python.Python;
import java.io.*;

public class Work extends Service {      // 화면을 끄거나 다른 앱으로 가도 처리가 이어지도록, 알림을 띄운 서비스에서 실행
    static volatile boolean busy;
    static volatile String status = "";
    static volatile File result;
    static final String CHANNEL = "work";

    public class Step { public void step(final String s) { say("처리 중 " + s.replaceFirst(" ", "% ")); } }

    @Override public IBinder onBind(Intent i) { return null; }

    NotificationManager notes() { return getSystemService(NotificationManager.class); }

    Notification note(String text, boolean running) {
        PendingIntent open = PendingIntent.getActivity(this, 0, new Intent(this, Main.class), PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(this, CHANNEL).setSmallIcon(android.R.drawable.ic_media_play)
            .setContentTitle("ASMR 편집").setContentText(text).setContentIntent(open)
            .setOngoing(running).setAutoCancel(!running).setOnlyAlertOnce(true).build();
    }

    void say(String s) { status = s; notes().notify(1, note(s, true)); }

    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        notes().createNotificationChannel(new NotificationChannel(CHANNEL, "처리 상태", NotificationManager.IMPORTANCE_LOW));
        if (Build.VERSION.SDK_INT >= 29) startForeground(1, note("준비 중…", true), ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
        else startForeground(1, note("준비 중…", true));
        if (intent == null) { busy = false; stopSelf(); return START_NOT_STICKY; }
        final Uri uri = intent.getData();
        final String settings = intent.getStringExtra("settings");
        final boolean bench = "bench".equals(intent.getAction());
        final PowerManager.WakeLock lock = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "asmr:work");
        lock.acquire(6 * 60 * 60 * 1000L);          // 화면이 꺼져도 CPU는 계속 돌게 함
        new Thread() { public void run() {
            String done;
            try { done = bench ? bench() : process(uri, settings); }
            catch (Throwable e) { done = "실패: " + e.getMessage(); }
            status = done; busy = false;
            lock.release();
            stopForeground(true); stopSelf();
            notes().notify(2, note(done.startsWith("실패") ? "실패. 눌러서 내용을 확인하세요." : bench ? "속도 시험 완료" : "완료. 눌러서 결과를 저장하세요.", false));
        }}.start();
        return START_NOT_STICKY;
    }

    String process(Uri uri, String settings) throws Exception {
        notes().cancel(2);
        getSharedPreferences("work", MODE_PRIVATE).edit().clear().apply();
        Main.wipe(getCacheDir());
        File in = new File(getCacheDir(), "in"), o = new File(getCacheDir(), "out"), w = new File(getCacheDir(), "work");
        in.mkdirs(); o.mkdirs(); w.mkdirs();
        String name = "audio";
        try (Cursor c = getContentResolver().query(uri, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst()) name = c.getString(0).replace('/', '_');
        }
        say("음원 복사 중…");
        long t = SystemClock.elapsedRealtime();
        File src = new File(in, name);
        Main.copy(getContentResolver().openInputStream(uri), new FileOutputStream(src));
        long copied = (SystemClock.elapsedRealtime() - t) / 1000;
        File models = models();
        say("처리 시작…");
        long t0 = SystemClock.elapsedRealtime();
        String[] made = Python.getInstance().getModule("engine").callAttr("run", src.getPath(), o.getPath(), w.getPath(),
            getApplicationInfo().nativeLibraryDir + "/libffmpeg.so", models.getPath(), new Step(), settings,
            getSharedPreferences("speed", MODE_PRIVATE).getInt("threads", 4), getSharedPreferences("speed", MODE_PRIVATE).getInt("tag_threads", 4)).toString().split("\n", 2);
        src.delete();
        result = new File(made[0]);
        getSharedPreferences("work", MODE_PRIVATE).edit().putString("result", made[0]).apply();   // 앱이 꺼졌다 켜져도 저장 가능
        return "완료 (" + (SystemClock.elapsedRealtime() - t0) / 1000 + "초). '결과 음원 저장'을 누르세요.\n\n"
            + "파일 복사 " + copied + "초\n" + (made.length > 1 ? made[1] : "");
    }

    String bench() throws Exception {        // 이 폰에 맞는 동시 처리 수를 재서 기억해 둠
        notes().cancel(2);
        say("속도 시험 준비 중…");
        String[] got = Python.getInstance().getModule("bench").callAttr("run", models().getPath(), new Step()).toString().split("\n", 2);
        String[] n = got[0].split(" ");           // 받아쓰기, 소리 분류
        getSharedPreferences("speed", MODE_PRIVATE).edit().putInt("threads", Integer.parseInt(n[0])).putInt("tag_threads", Integer.parseInt(n[1])).apply();
        return got[1];
    }

    File models() throws IOException {          // APK 안의 모델을 처음 한 번만 앱 저장소로 복사
        File root = new File(getFilesDir(), "models");
        for (String name : new String[]{
                "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17/model.int8.onnx",
                "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17/tokens.txt",
                "sherpa-onnx-ced-mini-audio-tagging-2024-04-19/model.int8.onnx",
                "sherpa-onnx-ced-mini-audio-tagging-2024-04-19/class_labels_indices.csv"}) {
            File f = new File(root, name), part = new File(root, name + ".part");
            if (f.exists()) continue;
            say("모델 준비 중… (처음 한 번)");
            f.getParentFile().mkdirs();
            Main.copy(getAssets().open("models/" + name), new FileOutputStream(part));
            if (!part.renameTo(f)) throw new IOException("모델을 저장하지 못했습니다: " + name);
        }
        return root;
    }
}
