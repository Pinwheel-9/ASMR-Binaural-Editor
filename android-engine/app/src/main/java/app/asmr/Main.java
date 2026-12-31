package app.asmr;
import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.widget.*;
import org.json.*;
import java.io.*;

public class Main extends Activity {
    TextView out, chosen; Button pick, save, options, bench;

    static volatile boolean saving;
    final Handler ui = new Handler(Looper.getMainLooper());
    final Runnable tick = new Runnable() { public void run() { show(); ui.postDelayed(this, 500); } };

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout box = new LinearLayout(this); box.setOrientation(LinearLayout.VERTICAL); box.setPadding(48, 32, 48, 32);
        pick = new Button(this); pick.setText("음원 선택 후 겹치기");
        save = new Button(this); save.setText("결과 음원 저장"); save.setEnabled(false);
        options = new Button(this); options.setText("설정");
        bench = new Button(this); bench.setText("속도 시험 (1~2분)");
        chosen = new TextView(this); chosen.setTextSize(14);
        out = new TextView(this); out.setTextSize(15); out.setTextIsSelectable(true);
        ScrollView sv = new ScrollView(this); sv.addView(out);
        box.addView(chosen); box.addView(options); box.addView(pick); box.addView(save); box.addView(bench); box.addView(sv); setContentView(box);
        bench.setOnClickListener(new View.OnClickListener() { public void onClick(View v) {
            if (Work.busy) return;
            Work.busy = true; Work.status = "속도 시험 준비 중…";
            startForegroundService(new Intent(Main.this, Work.class).setAction("bench"));
            show();
        }});
        options.setOnClickListener(new View.OnClickListener() { public void onClick(View v) {
            startActivity(new Intent(Main.this, Options.class));
        }});
        if (Build.VERSION.SDK_INT >= 33) requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 3);   // 진행 알림
        pick.setOnClickListener(new View.OnClickListener() { public void onClick(View v) {
            startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), 1);
        }});
        save.setOnClickListener(new View.OnClickListener() { public void onClick(View v) {
            startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                .setType(mime(Work.result.getName())).putExtra(Intent.EXTRA_TITLE, Work.result.getName()), 2);
        }});
    }

    @Override protected void onActivityResult(int req, int res, Intent data) {
        if (res != RESULT_OK || data == null) return;
        final Uri uri = data.getData();
        if (req == 1) {
            if (Work.busy) return;
            Work.busy = true; Work.result = null; Work.status = "준비 중…";
            startForegroundService(new Intent(this, Work.class).putExtra("settings", settings()).setData(uri).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION));
        } else if (Work.result != null) {
            saving = true; Work.status = "저장 중…";
            final File from = Work.result;
            new Thread() { public void run() {
                try { copy(new FileInputStream(from), getContentResolver().openOutputStream(uri, "wt")); Work.status = "저장했습니다"; }
                catch (Throwable e) { Work.status = "실패: " + e.getMessage(); }
                saving = false;
            }}.start();
        }
        show();
    }

    void show() {                       // 서비스의 진행 상황을 화면에 옮김
        if (!out.getText().toString().equals(Work.status)) out.setText(Work.status);
        pick.setEnabled(!Work.busy && !saving);
        bench.setEnabled(!Work.busy && !saving);
        options.setEnabled(!Work.busy);                 // 처리 중인 값은 시작할 때 정해짐
        save.setEnabled(!Work.busy && !saving && Work.result != null);
    }

    @Override protected void onResume() {
        super.onResume();
        if (!Work.busy && Work.result == null) {          // 처리를 마친 뒤 앱이 꺼졌던 경우
            String last = getSharedPreferences("work", MODE_PRIVATE).getString("result", null);
            if (last != null && new File(last).exists()) {
                Work.result = new File(last);
                if (Work.status.isEmpty()) Work.status = "지난 결과가 있습니다. '결과 음원 저장'을 누르세요.";
            }
        }
        chosen.setText(summary());
        ui.post(tick);
    }
    @Override protected void onPause() { ui.removeCallbacks(tick); super.onPause(); }

    String settings() { return getSharedPreferences(Options.PREFS, MODE_PRIVATE).getString(Options.KEY, ""); }
    String summary() {
        try {
            JSONObject s = new JSONObject(settings());
            return "프리셋: " + (s.getBoolean("custom") ? "커스텀 (" + s.getString("preset") + "에서 고침)" : s.getString("preset"))
                + " · 저장 형식: " + s.getString("format");
        } catch (JSONException e) { return "프리셋: 자연스럽게 · 저장 형식: m4a"; }      // 아직 설정을 연 적이 없음
    }
    static String mime(String name) {
        return name.endsWith(".flac") ? "audio/flac" : name.endsWith(".wav") ? "audio/x-wav" : name.endsWith(".aac") ? "audio/aac" : "audio/mp4";
    }

    static void copy(InputStream in, OutputStream out) throws IOException {
        try (InputStream i = in; OutputStream o = out) {
            byte[] b = new byte[1 << 16];
            for (int n; (n = i.read(b)) > 0; ) o.write(b, 0, n);
        }
    }
    static void wipe(File d) {
        File[] l = d.listFiles();
        if (l != null) for (File f : l) { if (f.isDirectory() && !java.nio.file.Files.isSymbolicLink(f.toPath())) wipe(f); f.delete(); }
    }
}
