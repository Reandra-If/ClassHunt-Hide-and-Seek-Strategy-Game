# Rencana Fitur: Map & Rotasi Session, Kontrol WASD, Reward & Rank, dan Item

Status: **rencana, belum diimplementasi**. Disusun dari pembacaan seluruh kode di `hide_and_seek_game/` dan keputusan desain yang sudah disepakati.

## 1. Tujuan

1. Lima map unik dan rotasi session (3 map per session, tanpa map ganda dalam satu session).
2. Kontrol pergerakan user dengan keyboard WASD, termasuk batas map dan tabrakan dengan dinding.
3. Reward (koin dan XP) serta rank berbasis poin, selaras dengan matchmaking.
4. Koin dipakai untuk membeli item dan menaikkan level item. Item adalah barang aktif yang dipakai sendiri saat match.

Syarat: prinsip OOP tetap terjaga (enkapsulasi, pewarisan dan polimorfisme bila relevan, pemisahan `models`, `services`, `gui`) dan fitur yang sudah berjalan tidak rusak.

## 2. Keadaan kode saat ini

- **Map**: baru satu map, `Pabrik Tua` (20x20, tanpa dinding), dibuat oleh `make_factory_map()`. `Match` memakai `game_map` bila diberikan.
- **Pergerakan**: semua entitas adalah bot dan bergerak lewat `move_toward` tanpa cek tabrakan. User hanya menonton.
- **Reward**: belum ada. **Rank**: `RankSystem` memakai bintang 0–9 per tier (+1 saat menang, −1 saat kalah), dan matchmaking membandingkan tier.
- **Item**: kelas `Item` di `models/matching_models.py` belum pernah dipakai. `upgrade(coins)` miliknya juga belum pernah dipanggil.
- **Data**: `pemain.json` berisi `nickname`, `tier`, `stars`, `riwayat_role`. `riwayat_match.csv` berisi `match_id`, `map`, `hunter`, `pemenang`, `durasi_detik`, `survivor_kabur`.
- **Tempo GUI**: 1 tick = 40 ms, sehingga satu map selesai paling lama 12 detik.

## 3. Keputusan desain yang sudah disepakati

| Topik | Keputusan |
|---|---|
| Poin rank | Bintang 0–9 menjadi poin rank (10 poin per tier). `add_win(poin=1)` dan `add_loss(poin=1)` tetap memberi +1/−1 bila tanpa argumen, sehingga tes lama, data lama, dan matchmaking tidak berubah. |
| Susunan pemain | Setiap map adalah match baru: matchmaking ulang (enam pemain boleh berbeda) dan hunter diundi ulang per map. Aturan maksimal 3 kali hunter dalam 10 match tetap berlaku. |
| Durasi map | `TIME_LIMIT` naik dari 300 ke 600 detik. GUI menjalankan 1 tick per detik (1000 ms), jadi satu map paling lama 600 detik. |
| Skill user | Manual lewat tombol `1`, `2`, `3`. Syarat aktif sama dengan bot, dan bila syarat gagal cooldown tidak terpakai. Bot tetap memakai skill otomatis. |
| Item | Barang aktif yang dipakai sendiri saat match lewat tombol `Q`, `E`, `R`. Bisa diupgrade bertingkat sampai level 3. |
| Map lama | `Pabrik Tua` tetap ada sebagai map ke-6 dengan struktur grid baru, dipakai `main.py` dan `data_awal.py`, di luar rotasi. |
| Istilah | Kode dan data tetap memakai `HUNTER` dan `SURVIVOR`, karena tes dan format data menggunakannya. |

## 4. Map dan rotasi session

### 4.1 Lima map baru

| No | Nama | Tema |
|---|---|---|
| 1 | Ruang Kelas Utama | Meja dan lemari sebagai penghalang |
| 2 | Perpustakaan Sekolah | Rak buku berderet |
| 3 | Laboratorium Komputer | Meja panjang dan kabel |
| 4 | Lapangan & Koridor | Area terbuka dengan koridor sempit |
| 5 | Kantin & Taman Belakang | Meja kantin dan tanaman |

Setiap map punya nama, tema, ukuran grid, dinding, hiding spot, titik tancap, generator, pintu keluar, spawn hunter (1 titik), dan spawn survivor (minimal 5 titik). Ukuran grid berbeda-beda antar map, sekitar 18–24 kolom dan 12–16 baris. Layout ditulis sebagai teks ASCII agar mudah diperiksa, dengan simbol: `#` dinding, `H` hiding spot, `G` generator, `I` titik tancap, `E` pintu keluar, `S` spawn hunter, `h` spawn survivor, dan `.` lantai.

Aturan yang dijamin dan diuji: spawn, generator, pintu keluar, dan titik tancap berada di dalam grid, bukan di dinding, dan semuanya dapat dijangkau dari spawn hunter.

### 4.2 Rotasi

Satu session terdiri dari 3 map. Map yang belum dipakai di session sebelumnya didahulukan, sehingga hasilnya:

| Session | Map |
|---|---|
| 1 | 1, 2, 3 |
| 2 | 4, 5, 1 |
| 3 | 2, 3, 4 |
| 4 | 5, 1, 2 |
| 5 | 3, 4, 5 |
| 6 dan seterusnya | mengulang pola yang sama |

Label yang tampil mengikuti pola `Session #1 — Map 2/3: Perpustakaan Sekolah`.

Progress session disimpan per pemain, sehingga session bisa dilanjutkan setelah aplikasi ditutup. Pemain lain (bot) tidak menjalani session sendiri.

## 5. Kontrol WASD, tabrakan, dan skill manual

- Tombol `W`, `A`, `S`, `D` menggerakkan karakter user satu kotak per langkah: atas, kiri, bawah, kanan. Huruf kecil, huruf kapital, dan Caps Lock semuanya diterima.
- **Antrean gerak**: setiap penekanan tombol memasukkan satu langkah ke antrean. Tiap tick karakter memakai langkah sebanyak kecepatannya (1 untuk survivor, 2 untuk hunter, dan dua kali lipat itu saat Speed Boost atau Dash aktif). Menekan tombol lama-lama membuat karakter terus bergerak.
- **Tabrakan**: langkah hanya berhasil bila petak tujuan berada di dalam grid dan bukan dinding. Langkah yang terblokir tidak memindahkan karakter.
- **Bot**: bot juga tidak bisa menembus dinding. Bot mencari jalur dengan BFS (pencarian jalur terpendek pada grid) yang hasilnya disimpan dalam cache, sehingga bot tidak menempel di dinding.
- **Hiding spot**: survivor yang berdiri di hiding spot diabaikan hunter bot, kecuali hunter berada tepat di sebelahnya. Saat tidak ada survivor yang terlihat, hunter bot menuju generator yang belum selesai, atau ke pintu keluar bila semua generator selesai.
- **Aksi di petak**: karakter user tetap melakukan aksi yang berlaku di petaknya, yaitu memperbaiki generator, menolong survivor yang ditancapkan, kabur lewat pintu keluar, dan (bagi hunter) memukul survivor yang bersebelahan.
- **Skill manual**: tombol `1`, `2`, `3` mengaktifkan skill sesuai urutan di HUD. Bila gagal, HUD menampilkan alasannya (cooldown belum selesai atau syarat tidak terpenuhi).
- **Fokus**: saat masuk halaman match, fokus diatur otomatis sehingga tombol langsung bekerja tanpa klik. Penekanan tombol diabaikan setelah map selesai.
- **Rendering**: canvas menggambar grid, dinding, hiding spot, generator (beserta kemajuan), titik tancap, pintu keluar, survivor lain, hunter, dan karakter user. Karakter user diberi penanda `KAMU`.

Kalau user tumbang atau sudah kabur, map tetap berlanjut dengan bot sampai selesai, dan tombol "Percepat ke Hasil" tetap tersedia.

## 6. Reward dan rank

### 6.1 Aturan per map

| Kejadian | Poin rank | Koin | XP |
|---|---|---|---|
| Menang | +1 | 100 | 100 |
| Kalah | −1 | 30 | 40 |
| Menang dengan durasi ≤ 600 detik | +1 | | |
| Menang dengan performa utama | +1 | | |
| Kalah tanpa kontribusi | −1 | | |
| Survivor: per generator yang selesai dikerjakan | | +20 | +20 |
| Survivor: per penyelamatan | | +30 | +30 |
| Survivor: kabur | | +60 | +60 |
| Hunter: per survivor yang ditangkap | | +25 | +25 |
| Per skill atau item yang berhasil dipakai (maksimal 10) | | +10 | +10 |

- **Performa utama**: survivor kabur atau menyumbang minimal 1 generator; hunter menangkap minimal 3 survivor.
- **Tanpa kontribusi**: survivor tanpa generator dan tumbang (ditancapkan atau mati) di akhir map; hunter menangkap 1 survivor atau tidak sama sekali.
- **Menangkap**: survivor ditancapkan akibat pukulan hunter.
- Poin rank per map dibatasi antara −2 dan +3.

### 6.2 Bonus session

| Kejadian | Koin | XP |
|---|---|---|
| Menyelesaikan 3 map | +100 | +100 |
| Per kemenangan dalam session | +50 | +50 |
| Menang 3 map | +50 | +50 |

Bonus rank hanya berasal dari hasil tiap map.

### 6.3 Tampilan

- **Lobby**: tier, poin rank, koin, XP, dan total menang/kalah.
- **Akhir map**: rincian reward, perubahan poin rank, dan notifikasi bila tier naik atau turun.
- **Akhir session**: ringkasan hasil 3 map, jumlah kemenangan, bonus session, dan rank awal dibanding rank akhir.

## 7. Item

### 7.1 Daftar item

| Item | Peran | Efek | Cooldown | Harga | Map specialty |
|---|---|---|---|---|---|
| Perisai | Survivor | Kebal pukulan hunter selama 4 tick | 25 | 150 | Ruang Kelas Utama |
| Kit Medis | Survivor | Memulihkan 50 HP diri sendiri | 30 | 150 | Kantin & Taman Belakang |
| Jebakan | Survivor | Hunter yang menginjaknya ter-stun 3 tick | 35 | 250 | Laboratorium Komputer |
| Kompas Detektor | Hunter | Membongkar hiding spot selama 4 tick | 30 | 150 | Perpustakaan Sekolah |
| Sarung Tangan Besi | Hunter | Pukulan berikutnya memberi 75 damage (biasanya 25) | 35 | 250 | Lapangan & Koridor |
| Palang Pintu | Hunter | Pintu keluar terkunci selama 15 tick | 45 | 300 | Perpustakaan Sekolah |

- Item hanya bisa dipakai sesuai peran. Bila syarat pemakaian gagal (misalnya Kit Medis saat HP penuh), cooldown tidak terpakai.
- Upgrade bertingkat sampai level 3 dengan harga 100, 200, lalu 300 koin.
- Tiap level mengurangi cooldown 3 tick. Di map specialty milik item, cooldown berkurang 5 tick lagi. Cooldown minimum 5 tick.
- Semua item yang dimiliki untuk peran yang sedang dimainkan aktif saat match, maksimal 3 buah.
- Bot tidak berbelanja dan tidak memakai item, sehingga item hanya berlaku pada karakter yang dikontrol user.
- Pakaian item dicatat di log dengan penanda `[ITEM]`. Penanda ini tidak dibaca oleh statistik skill, yang hanya memilih baris `[SKILL]`.

### 7.2 Toko

Halaman toko diakses dari lobby dan menampilkan saldo koin serta daftar semua item: nama, peran, efek, cooldown, harga, map specialty, dan status (belum dimiliki, atau level berapa). Tiap item punya tombol **Beli** atau **Upgrade**. Pembelian ditolak bila koin kurang atau item sudah dimiliki; upgrade ditolak bila level sudah maksimum.

## 8. Perubahan per file

### 8.1 File baru

| File | Isi |
|---|---|
| `models/session_models.py` | `RotasiMap` (memilih 3 map dan mengatur urutan prioritas) dan `GameSession` (nomor session, daftar 3 map, indeks map aktif, hasil per map, label). |
| `models/reward_models.py` | `PerformaPemain`, `RewardResult`, kelas abstrak `KalkulatorReward` dengan turunan `RewardSurvivor` dan `RewardHunter`, serta `BonusSession`. |
| `models/item_models.py` | `Item` sebagai turunan `Skill` (memakai `ready`, `tick`, dan `use` yang sudah ada), enam turunan sesuai efek, `KatalogItem`, harga beli dan upgrade, serta cooldown menurut level dan map. |
| `services/session_manager.py` | `SessionManager` (mulai atau lanjut session, mencatat hasil map, menutup session dengan bonus) dan `proses_hasil_match()` yang dipakai GUI maupun CLI. |
| `services/toko.py` | `beli_item()` dan `upgrade_item()`. |
| `gui/toko_page.py` | Halaman toko. |
| `tests/test_map_session.py` | Tes rotasi, validasi map, WASD, dan hiding spot. |
| `tests/test_reward_rank.py` | Tes reward, rank, toko, efek item, dan penyimpanan. |

### 8.2 File yang diubah

| File | Perubahan |
|---|---|
| `models/map_models.py` | Grid berisi `obstacles`, `hiding_spots`, `spawn_seeker`, dan `spawn_hider`; `bisa_dilalui()`, `langkah_berikutnya()` (BFS dengan cache), dan `validasi()`. Pembaca layout ASCII, lima fungsi pembuat map baru, `KatalogMap`, dan `make_factory_map()` yang dibangun ulang. |
| `models/entities.py` | `StatPerforma` (generator, penyelamatan, kabur, tangkapan, skill). `SurvivorKontrol` dan `HunterKontrol` sebagai turunan yang mengganti `act()`. `move_toward` memakai peta untuk cek tabrakan. Hunter bot mengabaikan survivor yang tersembunyi. Pukulan dan penyelamatan dijadikan method bersama. Efek item pada entitas. |
| `models/enums.py` | Enum `Arah` (W, A, S, D menjadi `dx` dan `dy`). |
| `models/skills.py` | Mencatat penggunaan skill yang berhasil. Pesan log tidak berubah. |
| `models/matching_models.py` | `add_win(poin=1)`, `add_loss(poin=1)`, `poin_total()`. `RoomPlayer` menambah `koin`, `xp`, `total_menang`, `total_kalah`, `riwayat_map`, `sesi`, dan `inventaris`. Kelas `Item` lama diganti kelas baru di `models/item_models.py`; `Character` tetap ada. |
| `services/game_match.py` | `TIME_LIMIT` menjadi 600. Parameter `controlled_name` (nama pemain yang dikontrol user) dan `item_user` (item milik pemain itu). Posisi awal diambil dari peta. Method `antre_gerak()`, `gunakan_skill()`, `gunakan_item()`, dan `performa_semua()`. Timer durasi efek item. |
| `services/matchmaker.py` | `process_queue` menerima dan meneruskan `controlled_name` dan `item_user`. |
| `services/storage.py` | Field baru dibaca dengan nilai bawaan agar `pemain.json` lama tetap terbaca. `riwayat_match.csv` mendapat kolom `session_id` dan `map_index`. |
| `gui/app.py` | Penanganan tombol (`KeyPress`) di jendela utama untuk W/A/S/D, 1/2/3, dan Q/E/R. Handler gerak, skill, item, map berikutnya, serta beli dan upgrade item. `handle_match_finished` diperluas. Jendela diperbesar. |
| `gui/match_page.py` | Canvas, HUD (session, petunjuk tombol, status skill dan item), ringkasan akhir map dan session, serta tombol lanjut. Interval tick menjadi 1000 ms. Fokus diatur saat halaman tampil. |
| `gui/lobby_page.py` | Tier, poin rank, koin, XP, daftar item, tombol "Toko Item", serta daftar 3 map session dengan map aktif ditandai. |
| `main.py` | Memakai `proses_hasil_match()` dan mencetak reward serta perubahan rank. Tanpa session dan tanpa toko. |
| `data_awal.py` | Mengisi kolom `session_id` dan `map_index` dengan 0 pada riwayat awal, karena riwayat itu di luar session. |
| `AGENTS.md` | Diperbarui: file baru, arsitektur, dan tempo tick. |

## 9. Alur di GUI

1. **Cari Match**: session baru dibuat bila belum ada, lalu matchmaking dijalankan pada map aktif session itu.
2. **Selama map**: W/A/S/D untuk gerak, 1/2/3 untuk skill, Q/E/R untuk item.
3. **Akhir map**: rank, reward, dan role disimpan untuk keenam pemain. Bila masih ada map berikutnya, tombol "Lanjut ke Map berikutnya" muncul.
4. **Akhir map ketiga**: ringkasan session dan bonus session, lalu tombol "Kembali ke Lobby".
5. **Toko**: dibuka dari lobby kapan saja di antara match.

## 10. Penyimpanan data

| Berkas | Perubahan |
|---|---|
| `data/pemain.json` | Field baru untuk tiap pemain: `koin`, `xp`, `total_menang`, `total_kalah`, `riwayat_map` (jumlah main per map), `sesi` (nomor session, daftar map, indeks, hasil per map, urutan rotasi), dan `item` (nama item ke level). File tanpa field baru tetap terbaca dengan nilai awal. |
| `data/riwayat_match.csv` | Kolom baru `session_id` dan `map_index`. Baris lama tetap terbaca; baris di luar session (CLI dan data awal) bernilai 0. |

Tidak ada berkas data baru, jadi pengalihan folder sementara pada tes tidak perlu berubah.

## 11. Tes

Tes lama (29 tes) harus tetap lulus tanpa diubah. Tes baru memakai `DataSementara`, sehingga `data/` asli tidak tersentuh.

| Kelompok | Yang diuji |
|---|---|
| Rotasi | Lima session pertama menghasilkan daftar map sesuai tabel 4.2; tidak ada map ganda dalam satu session; rotasi berlanjut dengan pola yang sama. |
| Map | Pada keenam map, semua titik kunci berada di dalam grid, bukan di dinding, dan dapat dijangkau dari spawn hunter. |
| WASD | Arah tiap tombol benar; karakter berhenti di batas grid; karakter berhenti di depan dinding; bot mencari jalur melewati dinding. |
| Hiding spot | Survivor di hiding spot diabaikan hunter bot; tetap dikejar bila hunter bersebelahan. |
| Skill manual | Berhasil, gagal karena syarat, dan gagal karena cooldown. |
| Reward | Nilai tiap baris pada tabel 6.1 dan 6.2; batas poin rank −2 sampai +3. |
| Rank | `add_win()` dan `add_loss()` tanpa argumen masih memberi +1/−1; kenaikan dan penurunan tier. |
| Toko | Koin berkurang saat beli; beli ditolak bila koin kurang atau item sudah dimiliki; harga upgrade 100, 200, 300; upgrade ditolak di level 3; cooldown menurut menurut level dan berkurang lagi di map specialty. |
| Efek item | Satu tes per item pada tabel 7.1; item ditolak untuk peran yang salah; cooldown mencegah pemakaian ulang. |
| Penyimpanan | Simpan dan baca ulang semua field baru; file lama tanpa field baru tetap terbaca; baris CSV lama tetap terbaca dan baris baru memuat kolom session. |

Setelah implementasi, aplikasi GUI dijalankan lewat `run_gui.py` dan CLI lewat `main.py` untuk memastikan keduanya tidak error. Seluruh tes dijalankan dengan `py -m unittest discover -s tests -v`.

## 12. Risiko dan hal yang tetap dijaga

- **Keseimbangan game tidak berubah**: hunter masih diunggulkan. Dinding dan hiding spot dapat mengubah hasil simulasi dibanding sebelumnya.
- **Data awal berubah**: `py data_awal.py --reset` menghasilkan riwayat yang berbeda karena map dan batas waktunya berubah.
- **`rekap.md` menjadi usang**: bagian tick 40 ms dan jumlah 29 tes tidak lagi sesuai.
- **Pesan dan format yang dijaga**: format baris log `[{waktu:03d}s] [SKILL] <nama> ...` dan kata kunci pesan skill di `models/skills.py` tidak boleh berubah, karena `services/storage.py` membacanya kembali. Pesan kesalahan yang diperiksa tes lama ("kombinasi" dan "lebih dari 1 tier") juga tetap.
- **Baris akhiran**: tiap file mempertahankan jenis baris akhiran (CRLF atau LF) yang dipakainya sekarang.

## 13. Butir yang masih menunggu keputusan

1. **Aturan menang ≤ 600 detik**: karena batas waktu map juga 600 detik, bonus +1 ini berlaku untuk setiap kemenangan, termasuk hunter yang menang karena waktu habis. Bila kemenangan karena waktu habis tidak boleh mendapat bonus, aturannya diubah menjadi durasi < 600.
2. **Tempo gerakan**: dengan 1 tick per detik, survivor bergerak 1 kotak per detik dan hunter 2 kotak. Bila terasa lambat, konstanta `TICKS_PER_DETIK` dapat diubah menjadi 2 atau 4 (500 atau 250 ms per tick), tetapi durasi skill, stun, dan tancap dalam detik nyata ikut memendek.
3. **`rekap.md`**: perlu ditambahkan bagian ringkas untuk fitur ini atau tidak.
4. **Harga item, harga upgrade, dan nilai reward** pada tabel 6.1, 6.2, dan 7.1.
