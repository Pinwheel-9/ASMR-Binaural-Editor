package app.asmr;
import android.app.Activity;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.*;
import android.provider.OpenableColumns;
import android.view.*;
import android.widget.*;
import com.chaquo.python.Python;
import java.io.*;

public class Main extends Activity {
    TextView out; Button pick, save; File result;

    public class Step { public void step(final String s) { say("처리 중 " + s.replaceFirst(" ", "% ")); } }
    void say(final String s) { runOnUiThread(new Runnable() { public void run() { out.setText(s); } }); }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout box = new LinearLayout(this); box.setOrientation(LinearLayout.VERTICAL); box.setPadding(48, 32, 48, 32);
        pick = new Button(this); pick.setText("음원 선택 후 겹치기");
        save = new Button(this); save.setText("결과 음원 저장"); save.setEnabled(false);
        out = new TextView(this); out.setTextSize(15); out.setTextIsSelectable(true);
        ScrollView sv = new ScrollView(this); sv.addView(out);
        box.addView(pick); box.addView(save); box.addView(sv); setContentView(box);
        pick.setOnClickListener(new View.OnClickListener() { public void onClick(View v) {
            startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), 1);
        }});
        save.setOnClickListener(new View.OnClickListener() { public void onClick(View v) {
            startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                .setType("audio/mp4").putExtra(Intent.EXTRA_TITLE, result.getName()), 2);
        }});
    }

    @Override protected void onActivityResult(final int req, int res, Intent data) {
        if (res != RESULT_OK || data == null) return;
        final Uri uri = data.getData();
        pick.setEnabled(false); save.setEnabled(false); say(req == 1 ? "음원 복사 중…" : "저장 중…");
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        new Thread() { public void run() {
            try {
                if (req == 2) {
                    copy(new FileInputStream(result), getContentResolver().openOutputStream(uri, "wt"));
                    say("저장했습니다");
                } else {
                    result = null;
                    wipe(getCacheDir());
                    File in = new File(getCacheDir(), "in"), o = new File(getCacheDir(), "out"), w = new File(getCacheDir(), "work");
                    in.mkdirs(); o.mkdirs(); w.mkdirs();
                    String name = "audio";
                    try (Cursor c = getContentResolver().query(uri, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
                        if (c != null && c.moveToFirst()) name = c.getString(0).replace('/', '_');
                    }
                    File src = new File(in, name);
                    copy(getContentResolver().openInputStream(uri), new FileOutputStream(src));
                    long t0 = SystemClock.elapsedRealtime();
                    result = new File(Python.getInstance().getModule("engine").callAttr("run", src.getPath(), o.getPath(), w.getPath(),
                        getApplicationInfo().nativeLibraryDir + "/libffmpeg.so", new Step()).toString());
                    src.delete();
                    say("완료 (" + (SystemClock.elapsedRealtime() - t0) / 1000 + "초). '결과 음원 저장'을 누르세요.");
                }
            } catch (Throwable e) { say("실패: " + e.getMessage()); }
            runOnUiThread(new Runnable() { public void run() {
                pick.setEnabled(true); save.setEnabled(result != null);
                getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            }});
        }}.start();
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
