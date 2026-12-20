# Rezal Face 3D Agent Lab

Repo publik khusus eksperimen memperbaiki asset wajah 3D clay Rezal memakai GitHub Actions, OpenCode agent, dan DeepSeek V4.1 Flash 1214 lewat API.

## Keadaan sekarang, jujur saja

- Stiker clay asli adalah target kemiripan: depan, kiri, kanan, dan ekspresi ei.
- V5.1 adalah basis identitas yang lebih dekat. Siluet dan kelembutan pipinya lebih benar, tetapi matanya kecil seperti titik, alisnya tipis melengkung, kacamatanya besar dan kotak, rambutnya hitam solid seperti topi.
- V6 dinilai Rezal lebih parah secara keseluruhan. Mata dan kacamatanya membaik secara teknis, tetapi alisnya jadi balok hitam, hairline-nya patchy, hidungnya terbaca seperti moncong, bibirnya garis berlapis, pipinya datar.
- Tugas agent adalah mulai dari v5.1, mempertahankan kelembutannya, dan memperbaiki mata, alis, kacamata, rambut, hidung, bibir, dan pipi tanpa mengulang kegagalan v6.

## Cara menjalankan

Workflow hanya bisa dijalankan manual dari tab Actions, nama workflow-nya "Agent perbaiki wajah". Tidak ada trigger dari pull request, issue, atau komentar orang asing.

Sebelum menjalankan, tambahkan secret di Settings, Secrets and variables, Actions:

- `DEEPSEEK_API_KEY` untuk jalur resmi DeepSeek. Ini jalur default dan yang direkomendasikan. Model OpenCode-nya `deepseek/deepseek-flash`. Nama API `deepseek-flash` melayani DeepSeek V4.1 Flash 1214 dan menerima teks serta gambar.
- `OPENCODE_API_KEY` hanya bila kamu memilih provider OpenCode berbayar. Pilihan model gratis `opencode/deepseek-v4.1-flash-free` juga tersedia sebagai input, tetapi jalur gratis ini pernah timeout dua kali dan tidak dijamin stabil.

Jangan pernah menulis API key ke file, prompt, commit, atau log. Workflow gagal cepat dengan pesan jelas bila secret yang dibutuhkan belum ada.

Input workflow:

- `target_version`: nama versi hasil, misalnya `v7`.
- `rounds`: jumlah putaran render dan kritik, minimal 3.
- `focus`: catatan fokus tambahan dari kamu.
- `provider`: `deepseek-api`, `opencode-paid`, atau `opencode-free`.

Hasil agent masuk ke branch `agent/<target_version>-<run_id>` lalu dibuatkan pull request ke `main`. Tidak ada merge otomatis. Kamu dan Muse tetap menilai kemiripannya dari contact sheet sebelum hasil diterima.

## Biaya

Runner GitHub Actions standar di repo publik gratis. Biaya yang mungkin keluar adalah token model.

Harga DeepSeek API untuk `deepseek-flash` yang tercatat pada Desember 2026: input sekitar 0,15 dolar per 1 juta token di luar jam sibuk dan 0,30 dolar saat jam sibuk, output sekitar 0,60 dolar per 1 juta token di luar jam sibuk dan 1,20 dolar saat jam sibuk. Harga bisa berubah, cek halaman harga DeepSeek sebelum menjalankan run besar. Satu run agent panjang bisa memakai banyak token karena membaca file, render berulang, dan melihat gambar, jadi tetapkan saldo dan batasmu sendiri di akun DeepSeek. Workflow ini tidak menjalankan apa pun sampai kamu menekannya manual.

## Isi repo

- `assets/encoded/`: stiker, GLB v5.1, GLB v6, dan contact sheet dalam bentuk gzip lalu base64.
- `assets/manifest.json`: daftar aset, ukuran, dan checksum SHA-256 file aslinya.
- `scripts/decode_assets.py`: decode aset ke `assets/decoded/` dan verifikasi checksum.
- `scripts/render_contact.mjs` dan `scripts/contact.html`: render QA Three.js headless dan contact sheet.
- `scripts/inspect_glb.py`: cek node, morph, mesh, dan ukuran GLB.
- `scripts/verify_output.py`: gerbang output sebelum commit dan PR.
- `reference/`: laporan v5.1, laporan v6, resep Gemini Neon, statistik, dan script build lama sebagai referensi parameter.
- `PROMPT.md`: tugas brutal untuk agent.
- `AGENTS.md`: aturan kerja agent di repo ini.

Kenapa asetnya base64? Jalur push yang dipakai Muse untuk membuat repo ini hanya menerima file teks UTF-8, sedangkan GLB dan PNG adalah binary. Supaya repo tetap bisa langsung dipakai agent tanpa menunggu upload manual, aset binary dikompresi gzip lalu di-encode base64 dan diverifikasi checksum saat decode. Hasil decode tidak di-commit. Output baru dari agent di-commit sebagai binary biasa oleh workflow.

Basis mentah Hunyuan 20 MB tidak disertakan. Agent mulai dari GLB v5.1 yang sudah jadi dan mengubah part serta mesh-nya, bukan membangun ulang dari basis mentah.

## Aturan visual

- Render QA memakai Three.js. Blender hanya untuk mesh, rig, dan export, bukan untuk render penilaian.
- Morph `Senyum`, `MulutBuka`, dan `Kedip` wajib dipertahankan.
- Node kontrol pupil, kelopak, alis, kacamata, rahang, dan mulut dalam wajib dipertahankan atau diganti dengan struktur yang setara dan terdokumentasi.
- Kemiripan dinilai dari render lawan stiker asli, bukan dari angka landmark saja.
