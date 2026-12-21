# Mandarin Practice · TOCFL A2–B1

Latihan Mandarin tradisional Taiwan untuk TOCFL A2–B1.

Aplikasi belajar bahasa Mandarin tradisional (Taiwan) untuk persiapan **TOCFL A2–B1**, plus jalur kosakata kerja **QC baja & teknik sipil**.

**Download APK Android terbaru:**
https://github.com/romeoarp/Mandarin-Learning/releases/latest/download/TOCFL-Harian.apk

## Isi aplikasi

- **Belajar**: 7.400+ kata dari daftar resmi TOCFL 2023, dibagi per level (Novice, A1, A2, B1, B2, C1–C2), plus jalur kosakata kerja QC baja (tombol switch TOCFL ⇄ Kerja). Latihan sampai khatam dan pengulangan berjarak.
- **Buku**: 時代華語 1 dan 2 (Modern Chinese 1–2), kata per pelajaran.
- **Catatan** (di tab Kamus): catatan kelas per pertemuan. Kata dari dosen dicari dengan hanzi, pinyin (tanpa nada pun bisa), atau arti, lalu dicatat beserta artinya dalam Bahasa Indonesia dan contoh kalimat. Kata yang belum ada di aplikasi bisa ditulis sendiri. Semua kata catatan bisa dilatih dengan mode latihan yang sama dan ikut pengulangan berjarak.
- **Latihan**: kuis, kartu (flashcard), cocokkan, isi kata, ketik pinyin, dikte hanzi, menulis dengan urutan goresan; grammar; listening, cerita, dan ngobrol.
- **Tes**: mock test TOCFL Band A, B, C, dan CAT (adaptif). Listening, membaca, atau keduanya; 35 soal dan 60 menit per bagian (atau versi singkat); skor dengan skala TOCFL dan perkiraan level.
- **Kamus**: cari dengan hanzi, pinyin, atau arti; kamus lengkap CC-CEDICT offline; 214 radikal dengan arti dan daftar huruf; daftar semua kata.
- Tampilan gelap, menit belajar per hari, mode tanpa suara, semua jalan offline (font dan data ada di dalam aplikasi).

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
| `KEY_ALIAS` | alias kunci (opsional, bawaan `tocfl`) |
| `KEY_PASSWORD` | password kunci (opsional, bawaan sama dengan `KEYSTORE_PASSWORD`) |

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
python3 build/build.py           # menulis ../web/ (index.html, strokes/, dict/, fonts/); font sumber diunduh sekali ke build/fonts_src/
```

Kosakata buatan sendiri ada di `source/src.html` (blok `RAW`); daftar resmi TOCFL, arti bahasa Indonesia, buku, dan radikal ada di `source/build/data/`. Kata baru selalu ditambahkan di akhir supaya progres tersimpan tidak bergeser. Soal listening, bacaan, dan cerita ada di `source/build/mock.py`; grammar di `source/build/grammar.py`.

## Lisensi data pihak ketiga

- Daftar kata TOCFL 2023 (華語文能力測驗詞語表, SC-TOP) dan contoh kalimat TBCL (國家教育研究院), dalam format CSV dari [ivankra/tocfl](https://github.com/ivankra/tocfl).
- Arti bahasa Inggris dan kamus lengkap: [CC-CEDICT](https://cc-cedict.org/) (CC BY-SA 4.0).
- Urutan goresan: [Hanzi Writer](https://github.com/chanind/hanzi-writer) (MIT) dan [hanzi-writer-data](https://github.com/chanind/hanzi-writer-data) (Arphic Public License), berbasis Make Me a Hanzi. Radikal per huruf dari [Make Me a Hanzi](https://github.com/skishore/makemeahanzi) (LGPL). Urutan goresan mengikuti standar Tiongkok daratan; sebagian kecil huruf berbeda dari standar Taiwan.
- Font: Noto Sans TC dan Noto Serif TC (SIL OFL 1.1), LXGW WenKai TC (SIL OFL 1.1), Plus Jakarta Sans (SIL OFL 1.1). Font disubset ke huruf yang dipakai aplikasi.
- Daftar kata per pelajaran disusun dari indeks kosakata buku 時代華語 1 (正中書局). Teks dialog dan isi buku tidak disalin; arti dan contoh kalimat dibuat sendiri.
