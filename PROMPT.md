# Tugas agent: perbaiki wajah 3D Rezal

Kamu bekerja di GitHub Actions. Variabel tugas ada di environment: TARGET_VERSION, ROUNDS, FOCUS. Baca AGENTS.md, README.md, reference/laporan-v5-1.md, reference/laporan-v6.md, dan reference/resep-gemini-neon-v6.md dulu.

## Titik mulai

Jalankan `python3 scripts/decode_assets.py` bila aset belum ter-decode. Aset hasil decode ada di assets/decoded/.

Basis identitas wajib GLB v5.1 di assets/decoded/models/wajah-rezal-v5-1.glb. Alasannya brutal dan sederhana: v6 sudah dinilai manusia lebih parah secara keseluruhan. V5.1 siluet, pipi, dan kelembutan clay-nya lebih dekat ke stiker. V6 hanya boleh kamu pelajari untuk mata yang tidak lagi titik dan kacamata yang lebih membulat. Jangan menyalin alis balok, hairline patchy, hidung moncong, bibir garis berlapis, dan pipi datar dari v6.

Target kemiripan adalah stiker asli di assets/decoded/input/. Depan adalah patokan utama, kiri dan kanan untuk kedalaman, ei untuk mulut terbuka ringan.

## Yang harus diperbaiki dari v5.1

1. Mata: bukaan lebih besar dan hidup, iris cokelat jelas terbaca, kelopak atas menutup sebagian kecil iris, tatapan tidak kosong dan tidak melotot. Pupil tetap bergerak di dalam bukaan dan kedip menutup penuh.
2. Alis: massa clay lembut, tebal, relatif lurus, ujung menipis. Bukan garis spidol v5.1, bukan balok hitam v6.
3. Kacamata: membulat, proporsional, frame tipis, rim bawah tidak mendominasi pipi, bridge duduk di hidung, temple sampai telinga. Mata harus menang dari frame.
4. Rambut: volume quiff lebih tinggi, helai besar terbaca, highlight abu hangat mengikuti arah sapuan, hairline memberi dahi lega. Bukan topi hitam solid, bukan patch kulit di sisi telinga.
5. Hidung: lebih lebar dan bulat, cuping terbaca dari depan dan tiga perempat, tetapi menyatu dengan wajah. Lubang hidung jangan jadi dua titik hitam mencolok.
6. Bibir dan mulut: bibir berisi, senyum lembut, sudut mulut menyatu ke pipi. Kumis tipis alami. Bukan garis pipih, bukan garis berlapis.
7. Pipi, rahang, dagu: pertahankan kelembutan dan kechubby-an v5.1. Hilangkan garis cekung pipi dan bercak dagu tanpa membuat wajah datar.

## Cara kerja wajib

- Minimal ROUNDS putaran, dan ROUNDS tidak boleh kurang dari 3. Satu putaran berarti ubah, render, lihat contact sheet, kritik, lalu putuskan perbaikan berikutnya.
- Render tiap putaran memakai `node scripts/render_contact.mjs --glb <file.glb> --out output/round-<n>-contact.png --label <label>`.
- Lihat gambar contact sheet tiap putaran dengan kemampuan vision kamu. Bandingkan panel stiker asli, v5.1, dan hasilmu. Tulis kritik brutal per putaran di output/laporan-<target>.md, termasuk bagian yang masih membaca sebagai orang lain.
- Buat overlay atau perbandingan berdampingan depan dengan framing yang sama. Angka landmark boleh membantu, tetapi tidak boleh jadi bukti kemiripan.
- Bila satu putaran membuat wajah lebih asing, mundur ke putaran sebelumnya dan ganti pendekatan. Jangan menumpuk part tempelan.
- Kamu boleh menulis script Python baru di scripts/ atau output/ untuk mengubah mesh dan part. Blender tersedia untuk mesh, rig, dan export. Render penilaian tetap Three.js.
- Pertahankan morph Senyum, MulutBuka, Kedip dan node kontrol pupil, kelopak, alis, kacamata, rahang, mulut dalam. Cek dengan `python3 scripts/inspect_glb.py <file.glb>`.

## Output wajib

Tulis semua hasil ke folder output/:

- `output/wajah-rezal-<target>.glb`
- `output/contact-sheet-<target>.png` dari render terakhir
- `output/round-1-contact.png` sampai putaran terakhir
- `output/laporan-<target>.md` berisi kritik tiap putaran, yang membaik, yang masih belum mirip, dan risiko yang tersisa
- `output/statistik-<target>.json` berisi ukuran file, jumlah mesh, node, morph, dan checksum GLB

Target ukuran GLB di bawah 9 MB supaya layak web.

Di akhir, jalankan `python3 scripts/verify_output.py` dan perbaiki sampai lolos. Jangan commit dan jangan membuat pull request sendiri, workflow yang mengurus itu sesudah kamu selesai. Jangan menyatakan hasil sudah mirip. Tulis penilaian jujurmu dan serahkan gerbang akhir ke manusia.
