# Laporan V7: perbaikan wajah Rezal dari basis v5.1

## Ringkasan tugas

- Basis identitas: `assets/decoded/models/wajah-rezal-v5-1.glb`. V6 hanya dipakai sebagai referensi ide part mata dan kacamata, bukan basis mesh.
- Target: `TARGET_VERSION=v7`, `ROUNDS=3`, fokus mempertahankan kelembutan dan siluet v5.1 sambil memperbaiki mata, alis, rambut, hidung, bibir, dan pipi.
- Builder yang dipakai: `scripts/build_v7.py`. Semua render QA memakai Three.js lewat `scripts/render_contact.mjs`.
- Hasil akhir: `output/wajah-rezal-v7.glb` (6.298 MB, di bawah batas 9 MB).
- Render final: `output/contact-sheet-v7.png` (salinan dari `output/round-3-contact.png`).
- Angka teknis ada di `output/statistik-v7.json`, tetapi angka bukan bukti kemiripan. Bukti penilaian adalah perbandingan visual lawan stiker asli.

## Putaran 1: mata muncul, tetapi kelopak dan warna part masih rusak

File render: `output/round-1-contact.png`.

Yang terlihat di contact sheet:

- Bola mata, iris, pupil, dan kilau sudah keluar dari balik kulit. Pupil bergerak di panel `Mata kanan atas` dan `Mata kiri bawah`.
- Namun kelopak dan beberapa part mata memakai material `kulit` yang berwarna cokelat kemerahan. Akibatnya di panel depan dekat dan panel `Kedip` muncul bercak dan blok merah kecokelatan seperti luka atau kacamata merah di sekitar mata. Ini merusak seluruh kesan wajah.
- Alis terlalu tebal, gelap, dan melengkung seperti garis spidol tebal. Belum terbaca sebagai massa clay lembut.
- Kulit sangat oranye dan mengilap seperti plastik. Pipi bawah dan rahang terlihat terlalu lebar dan bulat sampai wajah membaca sebagai bola telur, bukan wajah chubby v5.1.
- Bibir tampak pipih dengan warna pucat dan garis gelap. Pada panel `Mulut buka`, rongga mulut hanya menampakkan bintik putih dan merah kecil, tidak terbuka seperti mulut.
- Rambut sangat hitam dan mengilap dengan tendril runcing di atas. Belum ada highlight abu hangat yang terbaca.
- Kacamata sudah membungkus wajah dan lensa cukup bening, tetapi frame masih terasa seragam dan tipis.

Kritik putaran 1: arah part mata sudah benar, tetapi kualitas material dan proporsi wajah belum layak. Aku tidak melanjutkan dengan menempel part baru di atas masalah ini. Perbaikan berikutnya harus membenahi material kelopak, warna kulit dan rambut, ketebalan alis, serta bentuk bibir dan rongga mulut.

## Putaran 2: mata dan kacamata membaik, mulut buka dan wajah masih gagal

File render: `output/round-2-contact.png`.

Perubahan dari putaran 1:

- Kelopak atas dan bawah sekarang memakai material putih dengan vertex color kulit, jadi bercak merah hilang. Iris diberi gradasi cokelat, sclera memakai material putih, alis mulai dibentuk sebagai massa clay.
- Kacamata dibuat lebih membulat dengan lensa hampir transparan. Frame masih tipis dan ada refleksi abu-abu aneh di sudut lensa.
- Rambut diberi warna arang hangat dan highlight, tetapi material kepala masih terlalu mengilap sehingga rambut terbaca seperti plastik hitam.

Kritik brutal putaran 2:

- Kulit masih oranye dan sangat halus seperti manekin. Pipi dan rahang bawah masih terlalu lebar dan bulat, sehingga siluet wajah menjauh dari kelembutan v5.1 yang lebih ramping di rahang.
- Alis masih terlalu tebal, gelap, dan berbentuk busur seragam. Belum ada kesan clay lembut dengan ujung menipis.
- Mata sudah hidup, tetapi kelopak atas terlalu tinggi sehingga tatapan masih agak melotot. Warna iris masih terlalu gelap.
- Bibir pucat dengan garis mulut gelap yang keras. Sudut mulut tampak seperti goresan, bukan menyatu ke pipi.
- Panel `Mulut buka` rusak: rongga mulut tertarik ke belakang dan tertutup kulit serta bibir bawah yang hilang di balik dagu. Yang terlihat hanya dua noda gigi dan satu titik merah. Panel ini gagal.
- Panel `Kedip` menutup pupil, tetapi kelopak tampak sebagai dua bongkahan kulit dengan tepi cangkang yang jelas. Tidak menyatu dengan wajah.
- Hidung lebih lebar dan bulat, tetapi belum punya cuping yang jelas dari tiga perempat. Kumis hampir tidak terbaca.
- Telinga masih menampilkan garis kontur berlapis seperti peta topografi karena kontras warna terlalu kuat.

Kritik putaran 2: ini belum bisa disebut mirip. Secara teknis ada kemajuan pada mata dan kacamata, tetapi `Mulut buka` justru memburuk dan wajah masih terasa sebagai karakter 3D generik berwarna oranye.

## Putaran 3: perbaikan material, proporsi, bibir, dan morph

File render: `output/round-3-contact.png` dan `output/contact-sheet-v7.png`.

Perubahan dari putaran 2:

- Material kepala dan kulit dinaikkan kekasarannya menjadi matte seperti clay. Warna kulit digeser lebih kalem dan diberi variasi halus, blush pipi dan bayangan soket dikurangi.
- Pelebaran pipi dan rahang dikurangi dari 3.8 persen menjadi 2.4 persen, dagu diangkat lebih sedikit, sehingga siluet lebih dekat ke v5.1. Hidung diberi cuping tambahan.
- Alis ditipiskan, warnanya dibuat cokelat hangat, dan ujungnya menipis. Kelopak atas diturunkan untuk menutup sebagian atas iris, sclera diberi vertex color bayangan, iris dibuat lebih hangat dan terbaca.
- Tepi kelopak atas dan bawah dibuat masuk ke kulit. Pada panel `Kedip`, kelopak menutup penuh tanpa pupil terlihat dan tanpa sliver putih di sudut mata.
- Lensa dibuat transparan penuh agar tidak ada artefak refleksi palsu. Frame dipertebal sedikit dan sudutnya dibuat lebih membulat.
- Bibir diberi warna rose-brown yang lebih hangat, tepinya memudar ke kulit, garis mulut ditipiskan dan dipendekkan. Bibir atas, bibir bawah, garis mulut, dan kumis sekarang punya morph sendiri yang mengikuti `Senyum`.
- Rongga mulut, gigi atas, dan lidah disusun ulang. `MulutDalam` dipindah ke bawah `Kepala` agar tidak ikut terdorong mundur saat `Rahang` berputar. Bibir bawah turun lewat morph `MulutBuka`, sehingga mulut terbuka menampilkan deretan gigi atas dan bibir bawah yang utuh.
- Pada tengah putaran 3 ditemukan bug penting: array morph part berbentuk grid belum di-reshape menjadi daftar vertex, sehingga hanya sebagian kecil vertex bibir yang bergerak. Bug diperbaiki sebelum render final putaran 3.
- Puncak rambut dihaluskan dengan smoothing terbatas pada area rambut agar tendril tajam berkurang.

Kritik visual putaran 3:

Yang membaik:

- Mata sekarang paling sehat dibanding v5.1 dan v6: iris cokelat terbaca, ada kilau, kelopak atas menutup sedikit iris, pupil bergerak di dalam bukaan, dan `Kedip` menutup penuh.
- Kacamata membulat dan proporsional, bridge duduk di hidung, bingkai tidak mendominasi pipi, dan lensa tidak lagi meninggalkan artefak.
- Kulit dan rambut tidak lagi mengilap seperti plastik. Warna kulit lebih wajar, rambut punya volume lebih tinggi dengan highlight abu hangat.
- Alis jauh lebih baik daripada garis spidol v5.1 maupun balok v6, meski belum identik dengan stiker.
- Bibir lebih berisi dan menyatu ke pipi. `Senyum` mengangkat sudut bibir dengan wajar. `Mulut buka` akhirnya berfungsi: gigi atas terlihat, bibir bawah turun utuh, tidak ada lagi noda gigi mengambang.
- Panel `Tanpa kacamata` bersih, tidak ada part mata rusak atau lubang.

Yang masih belum mirip dan masih membaca sebagai orang lain:

- Wajah secara keseluruhan masih terasa sebagai avatar 3D generik, belum seperti Rezal di stiker. Bentuk wajah masih terlalu lonjong dan halus seperti telur, sementara stiker punya pipi chubby, rahang lembut, dan dagu yang lebih berkarakter.
- Hidung masih terlalu mulus dan sederhana. Cuping dan ujungnya belum menangkap bentuk hidung stiker, terutama dari tiga perempat.
- Alis masih berbentuk busur rapi yang seragam. Stiker punya alis lebih tebal berdaging dengan arah helai dan bentuk yang lebih alami.
- Mata sudah hidup, tetapi bentuk kelopak dan kelengketan sudut mata belum persis seperti stiker. Lower lid masih terlihat seperti lipatan cangkang tipis.
- Rambut masih memiliki ujung runcing dan tendril di atas. Sapuan quiff belum membentuk belahan dan gelombang besar seperti stiker, dan hairline masih terlalu rapi seperti topi.
- Bibir masih terasa datar dan digambar. Garis mulut masih terlihat sebagai garis gelap tipis, bukan celah alami. Pada panel `Mulut buka`, sudut rongga gelap masih tajam dan gigi terlihat seperti satu blok kotak, belum gigi individual yang natural. Lidah hampir tidak terlihat.
- Kumis tipis masih nyaris tak terbaca. Stubble dagu sangat samar.
- Kulit masih sangat halus tanpa pori atau tekstur clay yang kaya. Telinga masih punya garis kontur berlapis.
- Kacamata dari tiga perempat dan samping masih terlihat sedikit mengambang di pelipis dan frame belum punya karakter tortoise atau penebalan bagian atas seperti stiker.
- Proporsi wajah, dahi, dagu, dan lebar pipi belum lahir dari pengukuran ulang yang presisi; perbaikan bersifat kualitatif dan masih jauh dari kemiripan wajah nyata.

## Risiko yang tersisa

- `MulutDalam` sekarang menjadi anak `Kepala`, bukan anak `Rahang` seperti v5.1. Node kontrolnya tetap ada dan morph `MulutBuka` berfungsi, tetapi pipeline lain yang mengandalkan rotasi `Rahang` untuk menggerakkan rongga mulut perlu meninjau ulang relasi ini.
- Morph `Senyum`, `MulutBuka`, dan `Kedip` pada kepala masih berupa deformasi buatan, bukan rig otot wajah. Gerakan ekstrem di luar nilai panel QA berpotensi membuat bibir atau rongga mulut menembus kulit.
- Kelopak `Kedip` bergantung pada nilai scale dan position absolut yang disetel di `scripts/contact.html`. Jika nilai itu diubah, kelopak bisa tidak menutup penuh.
- Bagian dalam mulut dan gigi adalah mesh sederhana. Dari sudut dekat atau sudut samping ekstrem, kedalaman rongga mulut masih bisa terlihat dangkal.
- Lensa kacamata dibuat transparan penuh untuk menghindari artefak render. Di mesin atau lingkungan dengan renderer berbeda, tampilannya bisa berbeda dari contact sheet.
- Semua material memakai vertex color dan base color sederhana tanpa tekstur gambar. Hasil bisa tampak berbeda di lighting lain.

## Kesimpulan jujur

V7 berhasil memperbaiki banyak cacat teknis v5.1: mata tidak lagi berupa titik atau tenggelam di belakang kulit, iris dan pupil terbaca, alis bukan garis spidol, kacamata lebih membulat, rambut lebih bervolume, bibir lebih lembut, dan morph `Senyum`, `MulutBuka`, serta `Kedip` berfungsi. Namun secara visual wajah v7 belum mirip wajah Rezal di stiker. Ini masih wajah karakter 3D lain dengan atribut yang mendekati. Aku tidak menyatakan hasil ini sudah mirip. Penilaian akhir tetap diserahkan ke manusia, dan gerbang akhir adalah perbandingan visual manusia terhadap stiker asli.
