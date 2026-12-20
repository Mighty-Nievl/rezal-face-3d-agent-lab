# Laporan asset wajah Rezal v6

## Keputusan Rezal
Rezal berkata persis "perbaiki total mas". Kemiripan belum dinyatakan diterima. Mata Rezal tetap gerbang akhir.

## Basis dan file
- Basis tengkorak Hunyuan3D-2mv dari stiker depan, kiri, kanan. Generate Kaggle ulang tidak dilakukan karena siluet tengkorak masih bisa dipakai; yang dibuang dan dibangun ulang adalah part identitas.
- GLB: `wajah-rezal-v6.glb`, 7.135.480 byte, sekitar 6,8 MiB.
- Mesh kepala: 58.971 vertex, 117.998 face.
- Morph: Senyum, MulutBuka, Kedip.
- Rig hierarki node Kepala, Rahang, MataKiri/Kanan, PupilKiri/Kanan, MulutDalam, dan part terpisah. Bukan armature skinning.
- Landmark: `landmark-v6.json`, overlay `landmark-v6-overlay.png`.

## Landmark kunci
Stiker bbox 493x664 px. Mata di 0,535 tinggi kepala, iris 0,085 lebar kepala, alis 0,482, kacamata total 0,805 lebar kepala, hidung 0,223 lebar kepala, mulut 0,821 tinggi kepala dan 0,345 lebar kepala. V5.1 menekan fitur terlalu ke atas dan iris terlalu kecil. V6 memindahkan mata ke y -0,07, alis ke sekitar y 0,08, lensa ke y -0,15, hidung tip y -0,385, mulut y -0,65 dalam ruang mesh.

## Putaran visual
1. Putaran 1: mata/alis/kacamata membaik, tetapi hair locks tube menjadi band bertumpuk, wajah panjang, hidung dan bibir slab.
2. Putaran 2: locks diagonal lebih tipis, tetapi scalp skin patch muncul dan locks masih seperti tali.
3. Putaran 3: locks rapat menjadi beanie bergaris, ditolak.
4. Putaran 4: locks tube dibuang, hanya tips; tips masih seperti cacing.
5. Putaran 5: semua tube locks dibuang, geometri rambut Hunyuan plus vertex colour dipakai.
6. Putaran 6: hairline dan rambut samping diperkuat. Hasil ini dipasang ke prototype.

Bukti: `contact-sheet-v6-round1.png` sampai `contact-sheet-v6-round6.png`, final `contact-sheet-v6-v1.png`.

## Kritik brutal v6 lawan stiker dan v5.1
Yang membaik jelas:
- Mata tidak lagi titik. Iris cokelat besar terbaca, tatapan hidup, pupil bergerak, kedip menutup.
- Alis massa clay tebal dan lebih lurus, bukan garis spidol.
- Kacamata lebih lebar, pendek, membulat, tipis, mata tidak kalah oleh frame.
- Proporsi fitur kembali ke landmark stiker, dahi lebih lega.
- Hidung terbaca lebar, bibir lebih berisi daripada v5.1.
- Rambut tidak lagi topi hitam polos v5.1 dan tidak jadi beanie tube putaran awal.

Yang masih belum mirip:
- Rambut masih kurang volume dan highlight helai besar stiker belum tercapai; hairline masih agak lurus dan ada patch kulit di sisi atas telinga.
- Alis masih agak keras dan gelap.
- Hidung masih terasa part tempelan dari dekat, lubang hidung terlalu terbaca.
- Bibir masih garis horizontal berlapis, sudut senyum kurang lembut, kumis kurang natural.
- Pipi dan rahang belum selembut dan sechubby stiker; kulit masih ada variasi bercak halus.
- Dari samping wajah masih agak datar dan bibir menonjol.
- Rig node cukup prototype, belum rig produksi lip sync halus.

## Verifikasi
Contact sheet Three.js membuktikan stiker, v5.1, v6 depan, depan dekat, tiga perempat, samping, belakang, Senyum, Mulut buka, Kedip, mata kanan-atas, mata kiri-bawah. Verifikasi artifact, interaksi, responsif, drag, zoom, pinch dicatat dari builder dan inspeksi terpisah pada laporan akhir koordinator. Rasa drag/pinch HP asli Rezal tetap celah sampai ia mencoba sendiri.

## Resep Gemini Neon
Resep lengkap di `resep-gemini-neon-v6.md` dibaca dan dipakai sebagai patokan tambahan, tetap dibuktikan overlay stiker asli. Putaran 7 mencoba clump rambut ellipsoid dan ditolak karena highlight terbaca seperti tongkat. Putaran 8 mempertahankan albedo kulit bersih tanpa proyeksi depan dan kelopak menutup iris atas, tanpa clump tube/ellipsoid. Contact sheet final memuat panel Tanpa kacamata untuk membuktikan tidak ada kacamata ganda. Overlay landmark ada di `landmark-v6-overlay.png`.
