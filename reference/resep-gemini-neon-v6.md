# Resep Gemini Neon untuk wajah v6

Sumber: konsultasi Gemini akun Fitrian Anna, model Neon, mode Tugas, 19 Desember 2026. Percakapan: https://gemini.google.com/app/06f39faeadaa6497

Gemini melihat gambar perbandingan stiker asli, v5, v5.1 dan stiker depan, kiri, kanan.

## Akar masalah menurut Gemini

Pipeline vertex colour proyeksi dari basis Hunyuan3D-2mv ikut memanggang bayangan kacamata lama, kumis, dan janggut ke kulit berdensitas rendah. Mesh kepala mengompres volume dahi dan rambut.

## Landmark relatif lebar wajah W

W adalah lebar maksimal wajah pada level mata, tidak termasuk telinga. Y 0 adalah ujung bawah dagu. Tinggi total kepala 1,32 sampai 1,38 W.

- Puncak rambut Y 1,32 sampai 1,38 W, lebar siluet atas 1,12 sampai 1,18 W, tinggi massa rambut 0,32 sampai 0,36 W.
- Hairline tengah Y 0,98 sampai 1,02 W, lebar dahi terbuka 0,72 sampai 0,78 W, dahi bebas minimal 0,22 W di atas alis.
- Pusat alis Y 0,72 sampai 0,75 W, lebar 0,27 sampai 0,30 W per sisi, gap tengah 0,15 sampai 0,17 W, tinggi 0,050 sampai 0,062 W.
- Kacamata Y 0,46 sampai 0,69 W, total depan 0,98 sampai 1,04 W, lensa 0,38 sampai 0,40 W, tinggi bukaan 0,21 sampai 0,23 W, rim 0,018 sampai 0,024 W.
- Pusat pupil Y 0,59 sampai 0,61 W, IPD 0,42 sampai 0,45 W, bukaan mata 0,21 sampai 0,23 W per sisi, tinggi bukaan 0,095 sampai 0,110 W.
- Iris diameter 0,095 sampai 0,105 W, pupil 0,042 sampai 0,048 W, kelopak atas menutup 15 sampai 20 persen iris.
- Dasar hidung Y 0,39 sampai 0,41 W, ujung Y sekitar 0,46 W, lebar cuping 0,26 sampai 0,29 W, proyeksi ujung 0,14 sampai 0,17 W dari bidang mata.
- Garis mulut Y 0,24 sampai 0,26 W, lebar 0,37 sampai 0,40 W, tinggi total bibir 0,10 sampai 0,12 W.
- Lebar pipi bawah 0,86 sampai 0,90 W, rahang 0,76 sampai 0,82 W, permukaan cembung tanpa cekungan.
- Dagu radius bawah sekitar 0,22 sampai 0,26 W.
- Telinga Y 0,37 sampai 0,64 W, keluar 0,07 sampai 0,09 W per sisi, tinggi 0,26 sampai 0,28 W.

## Mata

Bukaan almond oval, sudut luar sedikit lebih tinggi. Kelopak atas menutup 15 sampai 20 persen iris. Tepi bawah iris menyentuh kelopak bawah tanpa celah sklera. Tambahkan lipatan kelopak, ketebalan tepi, bantalan kelopak bawah, sklera putih hangat, iris cokelat gelap hangat, kornea transparan, dan catchlight kanan atas plus pantulan sekunder kiri bawah.

## Alis

Trapesium lembut, sisi bawah relatif lurus, sisi atas naik landai 6 sampai 8 derajat, puncak di 65 sampai 70 persen panjang, ekor menipis. Massa clay bervolume, warna cokelat arang hangat, bukan hitam pekat, bukan tube.

## Kacamata

Soft squircle atau rounded trapezoid. Sudut bawah jauh lebih membulat daripada sudut atas. Pupil pada 55 sampai 58 persen tinggi lensa dari dasar. Rim atas di bawah alis, rim bawah sejajar ujung hidung. Jarak frame dari kornea 0,04 sampai 0,06 W. Bridge saddle atau keyhole, nose pad kecil, temple ramping ke belakang dan turun di balik telinga. Frame dark espresso, lensa sangat transparan atau kosong.

## Rambut

Bangun ulang sebagai mesh terpisah dari clumps atau ribbon yang di-sculpt halus. Massa atas 0,32 sampai 0,36 W. Belahan alami sisi kanan viewer sekitar X 0,22 sampai 0,25 W. Quiff 6 sampai 8 helai besar mengalir C lembut, lebar pangkal 0,09 sampai 0,14 W, ujung lancip, celah bayangan antar helai. Samping 3 sampai 4 helai lebih pendek dengan ujung mencuat. Sideburn merapat dan berakhir lancip di depan telinga. Hairline kubah bergelombang lembut. Warna charcoal hangat, roughness 0,42 sampai 0,50, highlight punggung helai terbaca, hindari hitam pekat.

## Hidung, bibir, kulit

Hidung bulat penuh, cuping tebal, lubang hidung cekungan cokelat terakota gelap. Bibir atas Cupid bow lembut, bibir bawah lebih tebal dan cerah, sudut naik halus. Kumis dan janggut sebagai goresan tekstur halus, bukan blok vertex colour. Pipi dan rahang cembung mulus tanpa pinch.

Gemini menyarankan UV 2048 dan material clay PBR, kulit sawo matang hangat, highlight, blush halus, bayangan terakota, roughness 0,54 sampai 0,60, sheen lembut, micro bump rendah, pencahayaan studio tiga titik dan ACES.

## QA

1. Blockout siluet clay polos, overlay depan dan tiga perempat dengan kamera focal panjang, deviasi kontur dan pupil kurang dari 3 persen W.
2. Mata, kelopak, alis, kacamata, cek samping dan belakang untuk clipping temple dan rambut.
3. Retopo, UV, tekstur, cek seam, bercak dagu, highlight rambut di Three.js.
4. Morph Kedip, Senyum, MulutBuka dan kombinasi, nol intersection bibir, gigi, kelopak, kacamata.

## Tiga bukti wajib

1. Render tanpa kacamata dan albedo datar bersih, tidak ada kacamata ganda atau bercak proyeksi.
2. Overlay depan membuktikan bukaan mata, iris, rim bawah kacamata, dan alis berimpit referensi, catchlight tajam, kelopak menutup 15 sampai 20 persen iris.
3. Dahi terbuka minimal 0,22 W, quiff 0,32 sampai 0,36 W, belahan dan 6 sampai 8 helai besar terbaca, tidak ada crushed black rata.
