# 字路 Zìlù · Jalan Hanzi menuju TOCFL

Nama aplikasi: **字路 Zìlù** ("jalan huruf"): belajar hanzi selangkah demi selangkah sampai TOCFL A2–B1.

Aplikasi belajar bahasa Mandarin tradisional (Taiwan) untuk persiapan **TOCFL A2–B1**, plus jalur kosakata kerja **QC baja & teknik sipil**.

**Download APK Android terbaru:**
https://github.com/romeoarp/Mandarin-Learning/releases/latest/download/TOCFL-Harian.apk

## Isi aplikasi

- 937 kosakata dalam level (A2, B1, dan jalur QC baja), latihan sampai khatam, dan pengulangan berjarak
- Listening: percakapan, pilih respons, dengar kalimat/kata, dan Dengar cerita 4 level
- Mock test TOCFL 12 soal dengan pembahasan
- Grammar dan urutan kata (26 poin)
- Arti per kata dan per huruf, urutan goresan (筆順), dan latihan menulis
- Mode tanpa suara

## Struktur repo

| Folder | Isi |
|---|---|
| `web/` | Aplikasinya: `index.html` dan data goresan `strokes/`. Bisa dibuka langsung di browser. |
| `android/` | Proyek Android yang menjalankan `web/` di dalam WebView, dengan suara dari TextToSpeech Android dan update otomatis. |
| `source/` | Sumber untuk membangun ulang `web/index.html`: daftar kata, soal, grammar, kamus kecil, dan skrip `build/build.py`. |
| `.github/workflows/` | GitHub Actions yang membangun dan menerbitkan APK. |

## Cara kerja rilis otomatis

1. Setiap push ke `main` yang mengubah `web/` atau `android/` menjalankan workflow **Android APK**.
2. Workflow menyalin `web/` ke assets Android, membangun APK, lalu menerbitkan **GitHub Release** `v1.0.<nomor build>` dengan file `TOCFL-Harian.apk`.
3. Saat dibuka, aplikasi di HP mengecek rilis terbaru. Kalau ada versi baru, aplikasi menawarkan **Update**, mengunduh APK, lalu membuka layar pemasangan Android.
4. Pull request juga dibangun (APK disimpan sebagai artifact), tapi tidak diterbitkan.

Workflow juga bisa dijalankan manual dari tab **Actions → Android APK → Run workflow**.

## Kunci tanda tangan (wajib supaya update bisa dipasang)

Android hanya mau memasang update kalau APK baru ditandatangani dengan kunci yang **sama** dengan versi yang sudah terpasang. Simpan kuncimu di GitHub Secrets (**Settings → Secrets and variables → Actions → New repository secret**):

| Secret | Isi |
|---|---|
| `KEYSTORE_BASE64` | isi file `.jks` dalam base64 (`base64 -w0 release.jks`) |
| `KEYSTORE_PASSWORD` | password keystore |
| `KEY_ALIAS` | alias kunci |
| `KEY_PASSWORD` | password kunci |

Kalau secret belum diisi, workflow tetap jalan dengan kunci sementara dan memberi peringatan. Tapi setiap rilis akan punya kunci berbeda, jadi update tidak bisa dipasang tanpa uninstall (dan progres di HP ikut terhapus).

Buat kunci sendiri dengan:

```bash
keytool -genkeypair -v -keystore release.jks -alias tocfl -keyalg RSA -keysize 2048 -validity 10000
```

Simpan file `.jks` dan password-nya di tempat aman. Jangan masukkan ke repo; `.gitignore` sudah menolak `*.jks`.

## Memasang di HP

1. Buka link download di atas di HP Android (Android 8 ke atas).
2. Izinkan browser memasang aplikasi dari sumber tidak dikenal kalau diminta.
3. Untuk suara Mandarin Taiwan: **Setelan → Text-to-speech → Google → pasang bahasa Chinese (Taiwan)**.

Catatan untuk versi Android:
- Progres disimpan di HP itu saja (tidak tersinkron dengan versi di Claude).
- Fitur yang memakai Claude (ngobrol dan penilaian cerita) dan tombol mic tidak tersedia di APK.
- Font hanzi dimuat dari internet; tanpa internet aplikasi memakai font bawaan HP.

## Membangun ulang `web/index.html`

```bash
cd source
npm install                      # kamus CC-CEDICT (paket hanzi) dan data goresan hanzi-writer-data
pip install -r requirements.txt  # pypinyin, jieba, opencc
python3 build/build.py           # menulis ../web/index.html dan ../web/strokes/
```

Kosakata ada di `source/src.html` (blok `RAW`), `source/build/vocab2.txt`, dan `source/build/vocabqc.txt`. Soal listening, bacaan, dan cerita ada di `source/build/mock.py`; grammar di `source/build/grammar.py`.

## Lisensi data pihak ketiga

- Urutan goresan: [Hanzi Writer](https://github.com/chanind/hanzi-writer) (MIT) dan [hanzi-writer-data](https://github.com/chanind/hanzi-writer-data) (Arphic Public License), berbasis Make Me a Hanzi. Urutan mengikuti standar Tiongkok daratan; sebagian kecil huruf berbeda dari standar Taiwan.
- Kamus cadangan: [CC-CEDICT](https://cc-cedict.org/) (CC BY-SA 4.0).
