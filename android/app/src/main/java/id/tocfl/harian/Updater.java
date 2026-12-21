package id.tocfl.harian;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.DownloadManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.net.Uri;
import android.os.Environment;
import android.provider.Settings;
import android.widget.Toast;

import androidx.core.content.ContextCompat;
import androidx.core.content.FileProvider;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

/**
 * Checks the repository's latest GitHub release. Release tags are "v1.0.N" where N is the
 * versionCode the workflow built with; when N is newer, the APK is downloaded and installed.
 */
final class Updater {
    private static File pending;

    private Updater() { }

    static void check(Activity a, boolean manual) {
        if (manual) Toast.makeText(a, "Mengecek update…", Toast.LENGTH_SHORT).show();
        new Thread(() -> {
            try {
                URL url = new URL("https://api.github.com/repos/" + BuildConfig.UPDATE_REPO + "/releases/latest");
                HttpURLConnection c = (HttpURLConnection) url.openConnection();
                c.setRequestProperty("Accept", "application/vnd.github+json");
                c.setConnectTimeout(10000);
                c.setReadTimeout(10000);
                if (c.getResponseCode() != 200) { if (manual) toast(a, "Belum ada rilis, atau tidak bisa terhubung."); return; }
                StringBuilder sb = new StringBuilder();
                try (BufferedReader r = new BufferedReader(new InputStreamReader(c.getInputStream(), StandardCharsets.UTF_8))) {
                    String line;
                    while ((line = r.readLine()) != null) sb.append(line);
                }
                JSONObject j = new JSONObject(sb.toString());
                String tag = j.optString("tag_name", "");
                int code = codeFromTag(tag);
                String apk = null;
                JSONArray assets = j.optJSONArray("assets");
                if (assets != null) for (int i = 0; i < assets.length(); i++) {
                    JSONObject as = assets.getJSONObject(i);
                    if (as.optString("name").endsWith(".apk")) { apk = as.optString("browser_download_url"); break; }
                }
                if (code <= BuildConfig.VERSION_CODE || apk == null) {
                    if (manual) toast(a, "Aplikasi sudah versi terbaru (" + BuildConfig.VERSION_NAME + ").");
                    return;
                }
                final String apkUrl = apk;
                final String notes = j.optString("body", "");
                a.runOnUiThread(() -> {
                    if (a.isFinishing()) return;
                    new AlertDialog.Builder(a)
                            .setTitle("Versi baru tersedia")
                            .setMessage("Versi " + tag.replaceFirst("^v", "") + " sudah ada (sekarang " + BuildConfig.VERSION_NAME + ").\n\n"
                                    + (notes.length() > 400 ? notes.substring(0, 400) + "…" : notes)
                                    + "\n\nProgres belajarmu tetap tersimpan setelah update.")
                            .setPositiveButton("Update", (d, w) -> download(a, apkUrl, tag))
                            .setNegativeButton("Nanti", null)
                            .show();
                });
            } catch (Exception e) {
                if (manual) toast(a, "Gagal mengecek update. Periksa koneksi internet.");
            }
        }).start();
    }

    private static int codeFromTag(String tag) {
        try {
            String[] p = tag.replaceFirst("^v", "").split("\\.");
            return Integer.parseInt(p[p.length - 1]);
        } catch (Exception e) {
            return -1;
        }
    }

    private static void toast(Activity a, String msg) {
        a.runOnUiThread(() -> Toast.makeText(a, msg, Toast.LENGTH_LONG).show());
    }

    private static void download(Activity a, String url, String tag) {
        try {
            File dir = a.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
            File f = new File(dir, "TOCFL-Harian-update.apk");
            if (f.exists()) f.delete();
            DownloadManager dm = (DownloadManager) a.getSystemService(Context.DOWNLOAD_SERVICE);
            DownloadManager.Request r = new DownloadManager.Request(Uri.parse(url))
                    .setTitle("Mandarin Practice " + tag)
                    .setDescription("Mengunduh update")
                    .setMimeType("application/vnd.android.package-archive")
                    .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                    .setDestinationUri(Uri.fromFile(f));
            final long id = dm.enqueue(r);
            Toast.makeText(a, "Mengunduh update…", Toast.LENGTH_SHORT).show();
            BroadcastReceiver rcv = new BroadcastReceiver() {
                @Override
                public void onReceive(Context ctx, Intent intent) {
                    if (intent.getLongExtra(DownloadManager.EXTRA_DOWNLOAD_ID, -1) != id) return;
                    try { a.unregisterReceiver(this); } catch (Exception ignored) { }
                    if (f.exists() && f.length() > 0) install(a, f);
                    else toast(a, "Download gagal. Coba lagi nanti.");
                }
            };
            ContextCompat.registerReceiver(a, rcv, new IntentFilter(DownloadManager.ACTION_DOWNLOAD_COMPLETE),
                    ContextCompat.RECEIVER_EXPORTED);
        } catch (Exception e) {
            // Fall back to the browser if DownloadManager is unavailable.
            a.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
        }
    }

    private static void install(Activity a, File f) {
        if (!a.getPackageManager().canRequestPackageInstalls()) {
            pending = f;
            toast(a, "Izinkan \"Instal aplikasi tidak dikenal\" untuk Mandarin Practice, lalu kembali ke aplikasi.");
            a.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + a.getPackageName())));
            return;
        }
        pending = null;
        Uri u = FileProvider.getUriForFile(a, a.getPackageName() + ".fileprovider", f);
        Intent i = new Intent(Intent.ACTION_VIEW)
                .setDataAndType(u, "application/vnd.android.package-archive")
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
        a.startActivity(i);
    }

    static void resumePendingInstall(Activity a) {
        if (pending != null && pending.exists() && a.getPackageManager().canRequestPackageInstalls()) install(a, pending);
    }
}
