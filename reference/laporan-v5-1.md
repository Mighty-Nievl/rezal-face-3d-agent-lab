# Laporan asset wajah Rezal v5.1

## Keputusan Rezal

Rezal memilih persis: "Perbaiki lagi sampai lebih mirip". Kemiripan belum dinyatakan diterima. Mata Rezal tetap gerbang akhir.

## Basis dan file

- Basis tetap Hunyuan3D-2mv dari stiker depan, kiri, dan kanan. Generate Kaggle ulang tidak dilakukan karena siluet basis masih bisa diselamatkan dan cacat utama v5 ada pada proporsi fitur, part terpisah, dan warna.
- GLB: `wajah-rezal-v5-1.glb`
- Ukuran: 6.771.352 byte, sekitar 6,5 MiB.
- Mesh kepala: 62.470 vertex dan 124.998 face.
- Total geometri: 22 mesh.
- Morph: Senyum, MulutBuka, Kedip.
- Rig: hierarki node Kepala, Rahang, MataKiri, MataKanan, PupilKiri, PupilKanan, MulutDalam, dan node part. Bukan armature skinning.

## Ukuran landmark yang dipakai

- Stiker depan: lebar kepala terhadap tinggi sekitar 0,741. Mulut berada sekitar 0,77 tinggi kepala dari atas.
- V5 lama: mulut sekitar 0,83 tinggi kepala dari atas, sehingga wajah bawah terasa panjang.
- Siluet mesh mentah pada beberapa tinggi sebenarnya sudah dekat atau sedikit lebih lebar dari stiker. Karena itu perbaikan difokuskan pada kompresi wajah bawah, pipi dan rahang, serta posisi fitur, bukan melebarkan seluruh kepala secara membabi buta.

## Perbaikan tiga putaran visual

1. Putaran 1: wajah bawah dipendekkan, pipi dan rahang dilebarkan, dagu dibulatkan, hidung dilebarkan, mata ditenggelamkan, alis ditebalkan, kacamata dibulatkan dan ditipiskan, bibir diperlebar dan diisi, rambut diberi highlight, rambut belakang diturunkan, warna vertex dihaluskan. Kritik: mata terlalu tertutup, alis terlalu seperti balok, ada garis kulit di pelipis, highlight belakang terlalu diagonal.
2. Putaran 2: mata dimajukan dan iris diperbesar, kelopak hanya menutup bagian atas, alis dilunakkan, rambut samping diperkuat, kumis dan janggut dikurangi. Kritik: mata masih kecil, alis masih keras, garis pelipis belum bersih, kacamata agak kecil.
3. Putaran 3: pelipis dipaksa menjadi rambut samping, mata diperbesar dan diturunkan sedikit, alis diturunkan dan dilunakkan warnanya, kacamata diperlebar, dagu dibersihkan dari bercak gelap. Hasil ini yang dipasang ke prototype.

## Bukti visual

- `contact-sheet-v5-1-round1.png`
- `contact-sheet-v5-1-round2.png`
- `contact-sheet-v5-1-v1.png`: stiker asli, v5 lama depan, v5.1 depan, tiga perempat, samping, belakang, Senyum, Mulut buka, Kedip, mata kanan atas, mata kiri bawah.

## Kritik brutal v5.1 lawan v5 dan stiker

Yang membaik:
- Wajah lebih pendek, pipi dan rahang lebih penuh, dagu lebih bulat. Kesan panjang kurus v5 berkurang jelas.
- Kacamata lebih membulat, lebih tipis, lebih lebar, dan temple menyambung lebih rapi ke telinga.
- Bibir lebih lebar dan berisi, tidak lagi sekadar garis tipis. Mulut buka tetap menampilkan rongga, gigi, dan lidah.
- Mata tidak lagi melotot seperti v5. Iris lebih besar relatif terhadap putih mata dan arah pupil terbaca.
- Alis lebih tebal dan lebih rendah daripada garis tube v5.
- Pita cokelat horizontal di belakang kepala hilang. Rambut belakang turun lebih natural.
- Bercak pipi dan pelipis lebih halus. Garis kulit pelipis pada putaran awal sudah jauh berkurang.
- Hidung sedikit lebih lebar dan terbaca lebih baik dari depan.

Yang masih belum mirip:
- Mata masih agak kecil dan sedikit kartun. Putih mata belum selembut stiker dan kelopak masih terasa seperti part tempelan dari jarak dekat.
- Alis masih lebih keras dan lebih gelap daripada alis clay stiker, walau sudah tidak setipis v5.
- Rambut masih terlalu hitam solid di bagian atas. Highlight helai ada, tetapi belum selembut dan sedetail stiker.
- Hidung masih lebih sempit daripada stiker, terutama cuping dan jembatan bawah.
- Bibir sudah berisi, tetapi sudut mulut dan transisi ke pipi masih kurang lembut. Kumis masih terbaca sebagai garis tipis.
- Dari samping, wajah masih agak datar dan bibir sedikit menonjol. Kacamata tidak melayang parah, tetapi temple masih sederhana.
- Pipi sudah lebih penuh, tetapi belum selembut dan sechubby stiker asli.
- Rig node cukup untuk prototype, belum rig wajah produksi untuk lip sync halus.

## Verifikasi

Contact sheet Three.js membuktikan depan, tiga perempat, samping, belakang, Senyum, Mulut buka, Kedip, mata kanan atas, dan mata kiri bawah. Verifikasi artifact dan responsif dicatat dari hasil builder dan inspeksi terpisah pada laporan akhir koordinator.
