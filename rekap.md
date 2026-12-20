# Rekap Bagian 1: User Masuk sampai Match (versi final yang sudah diuji)

Proyek: Hide and Seek (game + people matching), Python OOP.
Cakupan: bagian Reandra (login, room, matchmaking, role, GUI awal).
Status Bagian 1: **sudah diimplementasikan dan diuji**. Detail uji Bagian 1 ada di bagian 7. Fitur setelah Bagian 1 dirangkum di bagian 9.

Cara menjalankan dari root proyek di PowerShell atau CMD

| Perintah | Fungsi |
|---|---|
| `py -m pip install -r requirements.txt` | Memasang `customtkinter` dan `pandas` |
| `py run_gui.py` | Menjalankan GUI (login, lobby, match, toko) |
| `py main.py` | Menjalankan simulasi versi konsol |
| `py -m unittest discover -s tests -v` | Menjalankan tes otomatis (tes GUI dilewati bila tidak ada layar) |

---

## 1. Aturan yang disepakati dan sudah berjalan

| No | Aturan | Di mana diterapkan |
|---|---|---|
| 1 | Satu rank per akun, dipakai untuk survivor dan hunter | `RankSystem` |
| 2 | Selisih tier **terendah ke tertinggi** dalam satu room ≤ 1, untuk mabar maupun solo | `Room.can_accept` |
| 3 | Gabungan 6 pemain dalam satu match juga selisih tier ≤ 1 | `Matchmaker._find_match_entries` |
| 4 | Semua anggota satu room selalu masuk match yang sama (tidak dipecah) | `Matchmaker` (room diperlakukan sebagai satu paket) |
| 5 | Match = tepat 6 pemain: 1 hunter dan 5 survivor | `Matchmaker.TARGET_PLAYERS`, `Match` |
| 6 | Hunter diundi acak di belakang layar, peluang sama rata di antara yang boleh | `role_picker.pick_hunter` (`rng.choice`) |
| 7 | Maksimal **3 kali hunter dalam 10 match terakhir** per pemain | `MAX_HUNTER`, `HUNTER_WINDOW` |
| 8 | Pemain kena batas disaring **sebelum** undian, tanpa kocok ulang, dicatat di log | `pick_hunter`, `log_role.txt` |
| 9 | Jika keenam pemain kena batas, pilih yang hunter-nya paling sedikit, dicatat di log | `pick_hunter` (fallback) |
| 10 | Login hanya dengan nickname yang sudah terdaftar (tanpa password, tanpa pendaftaran). Tidak peka huruf besar-kecil | `App.handle_login` |
| 11 | Pemain yang menekan "Cari Match" **pasti ikut** match yang ditampilkan | `process_queue(must_include=...)` (perbaikan, lihat bagian 5) |

Matchmaking membandingkan **tier** (Bronze sampai Diamond). Setiap tier memuat 10 poin rank.

---

## 2. Perubahan per file pada Bagian 1

### 2.1 Diganti atau ditambah di file lama

| File | Perubahan |
|---|---|
| `models/matching_models.py` | **Tambah** konstanta `HUNTER_WINDOW = 10`, `MAX_HUNTER = 3`. **`RoomPlayer`**: atribut `recent_roles`, `_normalize_role`, `hunter_count()`, `record_role()`. **`Room`**: `lowest_rank_level`, `can_accept()`, `is_rank_valid()`. **Diganti**: `add_member` kini memakai `can_accept` |
| `services/matchmaker.py` | **Diganti**: `process_queue` lama (ambil 6 pemain pertama) menjadi pencarian backtracking. **Tambah**: `_find_match_entries`, `cancel_matching`, `last_matched_players`, `last_role_logs`, parameter `must_include`, `seed`, `game_map`, `on_log`. `start_matching` menolak room kosong, room yang sudah ada di antrean, dan room dengan selisih rank tidak sah |
| `services/game_match.py` | **Tambah** parameter opsional `hunter_name` dan `on_log`. Tanpa `hunter_name`, perilaku sama persis seperti sebelumnya, sehingga `data_awal.py` tidak terpengaruh |
| `services/storage.py` | **Tambah**: `ROLE_TXT`, field opsional `riwayat_role` di `pemain.json`, `get_all_players`, `find_player_by_nickname`, `save_all_players`, `write_role_log`, `read_role_log`. File lama tanpa field itu tetap terbaca |
| `main.py` (konsol) | Pemain di luar room host mengantre sebagai room solo (bot), `record_role` dan `write_role_log` dipanggil setelah match. Dua baris `.skill = ...` di `terapkan_skill_ke_match` dihapus (lihat bagian 6) |

### 2.2 File baru

| File | Isi |
|---|---|
| `services/role_picker.py` | `pick_hunter(players, rng)`: saring, undian, fallback, dan kembalikan hunter beserta baris log |
| `gui/app.py` | `class App(CTk)`: pemilik data (pemain, room, matchmaker), pengatur halaman, handler login/room/match |
| `gui/login_page.py` | Halaman login |
| `gui/lobby_page.py` | Halaman lobby dan room |
| `gui/match_page.py` | Halaman jalannya match dan hasil |
| `run_gui.py` | Pintu masuk GUI |
| `requirements.txt` | `customtkinter>=5.2.0`, `pandas>=2.0.0` |
| `tests/test_bagian1.py` | 29 tes otomatis |
| `data/log_role.txt` | Dibuat otomatis: catatan keputusan role |
| `rekap.md` | Dokumen ini |

### 2.3 Tidak diubah (identik dengan aslinya)

`models/entities.py`, `models/skills.py`, `models/map_models.py`, `models/enums.py`, `data_awal.py`.

---

## 3. Metode yang dipilih dan alasannya

### 3.1 Cek rank dengan rentang min-max
- **Metode:** setelah pemain hipotetis masuk, hitung `max(tier) - min(tier)`, terima bila ≤ 1.
- **Alasan:** hasilnya tidak bergantung urutan masuk. Metode lama membandingkan dengan rank tertinggi saja, sehingga Silver dan Platinum bisa lolos satu room.

### 3.2 Matchmaker dengan backtracking
- **Metode:** cari kumpulan room yang totalnya tepat 6 orang dan rentang tier gabungannya ≤ 1. Room yang paling lama menunggu dicoba lebih dulu. Ada pemangkasan: berhenti bila sisa pemain di antrean tidak cukup untuk menggenapi 6.
- **Alasan:** karena party tidak boleh dipecah, ini masalah mengisi 6 slot dengan paket berukuran berbeda. Pengambilan serakah (greedy) bisa gagal, misalnya mengambil 4 lalu 3 padahal ada room berisi 2. Antrean kecil, jadi backtracking cepat dan pasti benar.
- **Bukti:** 1500 antrean acak dibandingkan dengan pencarian brute force, tidak ada yang meleset.

### 3.3 `must_include`: pemain wajib ikut (perbaikan bug)
- **Metode:** pencarian dimulai dari room si pemain yang sudah dipilih, lalu backtracking mengisi sisanya.
- **Alasan:** tanpa ini, bot-bot lain bisa membentuk match sendiri dan GUI menampilkan match yang tidak memuat pemain yang login.

### 3.4 Undian hunter: saring dulu, lalu `random.choice`
- **Metode:** (1) hitung `hunter_count()` dari 10 match terakhir, (2) pemain dengan hitungan ≥ 3 dikeluarkan dari calon, (3) `rng.choice` di antara calon, (4) bila calon kosong pilih yang hitungannya paling kecil (seri diundi), (5) tulis log.
- **Alasan:** undian selesai dalam satu lemparan sehingga tidak ada kocok ulang dan tidak ada jeda. `random.Random(seed)` membuat hasil bisa diuji dan diulang.
- **Catatan:** dengan peluang rata-rata 1/6, batas 3 dari 10 cukup sering aktif. Dalam simulasi 4000 match, sekitar 77% match memiliki minimal satu pemain yang dilewati, jadi `log_role.txt` akan ramai.

### 3.5 Riwayat role disimpan di objek pemain
- **Metode:** list maksimal 10 elemen ("H" atau "S"); tiap match selesai ditambah satu, yang tertua dibuang.
- **Alasan:** riwayat milik pemain, bukan milik match. Disimpan sebagai field opsional `riwayat_role` di `pemain.json`, jadi tidak perlu migrasi data.

### 3.6 Match digerakkan per tick lewat `after()`
- **Metode:** halaman match memanggil `match.step()` lewat `after()` setiap detik. Tombol "Percepat ke Hasil" menjalankan sisa tick sekaligus.
- **Alasan:** `Match.step()` sudah ada dan ringan. Tutorial CustomTkinter ("Long Tasks without Freezing") menyarankan `after()` untuk pembaruan berkala dan thread untuk pekerjaan berat. Thread tidak diperlukan dan `after()` lebih aman karena hanya main thread yang menyentuh widget.

### 3.7 Struktur GUI
- **Metode:** `App` memegang seluruh data. Halaman hanya menerima **callback** dari `App`. Semua halaman dibuat sekali, disembunyikan dengan `grid_remove()`, dan `on_show()` memperbarui isinya.
- **Alasan:** mengikuti tutorial "Structure an App with Classes" dan "Multiple Pages". Tidak ada import melingkar, dan halaman baru (peta, papan rank) bisa ditambah tanpa membongkar yang ada.

---

## 4. Alur lengkap (GUI)

1. **Login:** nickname dicek ke `pemain.json`. Tidak terdaftar atau kosong: border merah dan pesan error.
2. **Lobby:** tampil tier, poin rank, koin, XP, jumlah menang/kalah, hitungan hunter, item, dan daftar map session. Aturan rank dicek saat menambahkan teman dari dropdown.
3. **Cari Match:** app menyiapkan map aktif dan memasukkan room pemain ke antrean. Pemain terdaftar lain mengantre sebagai room solo. Matchmaker mencari kombinasi 6 pemain yang **memuat room pemain**.
4. **Role:** `pick_hunter` menentukan hunter. Keputusan dicatat di log.
5. **Match:** canvas menampilkan peta dan posisi pemain. HUD menampilkan waktu, kondisi karakter, skill, dan item. Gunakan WASD untuk gerak, 1/2/3 untuk skill, dan Q/E/R untuk item.
6. **Selesai:** reward, rank, dan peran keenam pemain disimpan. Pengguna dapat lanjut ke map berikutnya atau kembali ke lobby untuk membuka toko. Map ketiga menampilkan bonus dan ringkasan session.

Bila tidak ada kombinasi yang cocok, pemain mendapat pesan jelas dan tetap di lobby.

---

## 5. Bug yang ditemukan dan sudah diperbaiki

| Bug | Penyebab | Perbaikan | Bukti |
|---|---|---|---|
| Saat Nabil (Platinum) login, GUI menyatakan "Match ditemukan" dan banner menulis "PERAN KAMU: SURVIVOR", padahal match-nya Putri, Bob, Charlie, Eve, Frank, Reandra | `handle_start_search` tidak mengecek apakah pemain ikut. Bot lain membentuk match sendiri | Parameter `must_include`, plus pengecekan ulang `current_user in matched_players` | Tes regresi gagal di kode lama dan lulus di kode baru. Dengan data contoh, Platinum + Gold hanya 4 pemain, jadi Nabil memang belum bisa mendapat match dan kini diberi pesan yang jelas |
| Room dibawa ke match berikutnya meski rank anggota berubah. Contoh: Silver 0★ kalah turun Bronze, Gold 9★ menang naik Platinum, selisih jadi 3 tier. Room itu tidak pernah bisa match dan pesannya tidak menjelaskan | Rank tiap anggota berubah sendiri-sendiri setelah match | `Room.is_rank_valid()`. `start_matching` menolak room tidak sah. GUI menampilkan peringatan di lobby dan pesan jelas saat Cari Match | Tes `test_room_dengan_selisih_rank_tidak_sah_diberi_pesan_jelas` |
| Tampilan: "Rentang Tier: 2–2" memakai angka | Menampilkan nilai enum | Menampilkan nama tier (contoh: `SILVER–GOLD`) | Tangkapan layar |
| Tampilan: daftar survivor di halaman match terpotong | `wraplength` terlalu lebar | Diperkecil menjadi 400 | Tangkapan layar |

---

## 6. Catatan untuk koordinasi tim

| Hal | Catatan |
|---|---|
| **Perubahan di wilayah Nabil** | Di `main.py`, `terapkan_skill_ke_match` semula menimpa method `skill(cls)` milik Hunter dan Survivor dengan objek Skill (`TypeError: 'DashSkill' object is not callable`). Dua baris `.skill = ...` dihapus. Skill dari CSV tetap terpasang lewat `.skills`, yang dipakai `entities.py`. Mohon Nabil mengecek |
| **Hunter selalu menang** | Riwayat CSV dan simulasi sebelumnya menunjukkan 0 survivor kabur. Ini keseimbangan match, bukan bagian 1, dan belum ada pemiliknya |
| **`RankSystem` di Diamond** | Bintang bisa naik tanpa batas karena tidak ada batas atas. Tidak diubah |
| **`skill karakter.csv`** | Tidak dibaca kode, formatnya rusak. Wilayah Nabil |
| **`Season`, 3 map per season** | Belum terhubung ke match. Wilayah pemegang bagian map |
| **Titik temu antar bagian** | `Match(player_names, game_map, hunter_name, on_log)` dan cara skill dipasang perlu disepakati bertiga sebelum digabung |
| **Data di folder `data/`** | Dibiarkan seperti yang diunggah (sudah pernah dijalankan: rank berubah, riwayat 15 baris, `log_role.txt` berisi beberapa sesi). Hapus `riwayat_role` dan isi log bila ingin data bersih |

---

## 7. Hasil uji Bagian 1

**29 tes otomatis lulus** (`tests/test_bagian1.py`). Tanpa layar, 23 tes jalan dan 6 tes GUI dilewati. Semua tes yang menyentuh data memakai folder sementara, jadi `data/` tidak pernah tertimpa.

| Kelompok | Yang diuji |
|---|---|
| Aturan room | Silver + Platinum ditolak; Bronze, Silver lalu Gold ditolak; urutan masuk tidak berpengaruh; nickname kembar dan room penuh ditolak; `is_rank_valid` berubah setelah rank update |
| Matchmaker | 4+2, 3+2+1, 3 Bronze + 3 Silver, dan room 6 jadi match; 4+3 dan 3 Bronze + 3 Gold tidak; room tidak dipotong; room terpakai keluar antrean; 400 antrean acak dibandingkan brute force (semua match sah, party utuh) |
| `must_include` | Tanpa opsi, bot bisa bermain tanpa pemain (perilaku lama); dengan opsi, pemain selalu ikut, party utuh, room tidak sah ditolak |
| Role | Pemain 3/10 tidak pernah jadi hunter (300 undian); semua kena batas, pilih yang paling sedikit; peluang sama rata (6000 undian); jendela 10 match bergeser; 500 match berurutan tanpa pelanggaran batas |
| Penyimpanan | File lama tanpa `riwayat_role` terbaca; riwayat tersimpan dan terbaca ulang; log role ditulis; pencarian nickname tidak peka huruf |
| GUI (CustomTkinter 6.0.0) | Login; Nabil tidak mendapat match palsu; semua pemain contoh selalu ikut match yang ditampilkan; room ditolak bila selisih > 1; pesan jelas untuk room tidak sah; siklus penuh sampai data tersimpan (tepat 1 hunter per match) |

Batasan uji: GUI hanya diuji di CustomTkinter 6.0.0, padahal `requirements.txt` mengizinkan 5.2.0 ke atas. `entry.set()` (baru di 6.0) tidak dipakai.

---

## 8. Asumsi (mohon dikoreksi bila salah)

1. "10 match" berarti 10 match **terakhir yang dimainkan pemain itu**, bukan per hari atau per season.
2. Antrean diisi pemain lain dari `pemain.json` sebagai bot karena belum ada server online.
3. Batas "3 dari 10" adalah plafon yang diubah lewat konstanta, bukan jaminan minimal jadi hunter.
4. Bila tidak ada kombinasi yang cocok, pemain tinggal di lobby dan mencoba lagi (belum ada waktu tunggu atau pelonggaran rank).
5. Dengan data contoh, pemain Platinum (Nabil) belum bisa mendapat match karena rentang Platinum + Gold hanya berisi 4 pemain. Menambah pemain contoh di rentang itu akan mengatasinya.

## 9. Map, session, kontrol, reward, dan toko

- Session memuat tiga map unik dari katalog lima map. Dua map yang tersisa diprioritaskan pada session berikutnya. Matchmaking dan undian hunter berjalan lagi pada setiap map. Pabrik Tua dipakai simulasi konsol dan data awal.
- Map berupa grid dengan dinding dan titik penting yang dapat dijangkau dari spawn hunter. Pemain memasukkan langkah dengan WASD, sedangkan bot memakai BFS. Hunter bot mengabaikan survivor di tempat sembunyi sampai bersebelahan.
- Setiap tick berlangsung satu detik, dengan batas 600 detik per map. Bonus rank durasi berlaku untuk kemenangan pada detik ke-600. Setiap survivor yang menyumbang progres mendapat kredit saat generator itu selesai.
- Toko menjual enam item sesuai peran. Item dibeli pada level 0, lalu dapat ditingkatkan ke level 3. Level dan map specialty mengurangi cooldown. Pemakaian item dicatat dengan penanda `[ITEM]` di log penggunaan, sedangkan statistik skill membaca penanda `[SKILL]`.
- `pemain.json` menyimpan saldo, XP, rekap menang/kalah, inventaris, dan kemajuan session. Berkas lama terbaca dengan nilai awal untuk field tambahan. Riwayat CSV menambahkan nomor session dan indeks map, keduanya bernilai 0 untuk simulasi konsol dan data awal.
- `tests/test_map_session.py` mencakup rotasi, layout, gerak, hiding spot, dan skill manual. `tests/test_reward_rank.py` mencakup reward, rank, toko, efek item, dan penyimpanan melalui direktori sementara.

## 10. Musik latar

- Dua lagu tema orisinal (disintesis lewat kode, bebas hak cipta) disimpan di `assets/musik/`: `lobby_theme.wav` (hangat, C mayor, 96 BPM) dipakai di lobby dan toko, `game_theme.wav` (tegang, D minor, 126 BPM) dipakai saat pertandingan. Halaman login tanpa musik. Keduanya dirancang agar loop mulus.
- `services/audio.py` (`PengelolaMusik`) memutar lagu berulang dan memilih pemutar otomatis: pygame (`pip install pygame-ce`, ada volume dan fade), lalu `winsound` di Windows, lalu diam. Tanpa pemutar, game tetap berjalan normal dan tombol musik menampilkan "Musik: tidak ada".
- Tombol **Musik** ada di header lobby, match, dan toko. Saat pertandingan, tombol **M** menyalakan atau mematikan musik. Mematikan musik berlaku sampai game ditutup.
- `CLASSHUNT_MUSIK=off` mematikan musik sepenuhnya; tes memakainya agar tidak bersuara. `python assets/musik/buat_musik.py` (butuh numpy) membuat ulang kedua lagu.
- `tests/test_audio.py` mencakup logika pemutaran, tombol M, perpindahan halaman, dan pemutar pygame dengan driver audio palsu.
