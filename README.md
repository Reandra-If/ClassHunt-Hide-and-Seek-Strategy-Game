# ClassHunt: Hide and Seek

Game petak umpet bertema sekolah dengan people matching, dibuat dengan Python (OOP), CustomTkinter, dan pandas. Game berjalan lokal tanpa server; lawan dan rekan adalah bot dari `data/pemain.json`.

## Menjalankan

Jalankan dari folder proyek (Windows):

```bash
py -m pip install -r requirements.txt
py run_gui.py
```

| Perintah | Fungsi |
|---|---|
| `py run_gui.py` | Game versi GUI |
| `py main.py` | Simulasi versi konsol |
| `py data_awal.py` | Membuat data awal yang belum ada (`--reset` untuk membuat ulang) |
| `py -m unittest discover -s tests -v` | Tes otomatis (tes GUI dilewati bila tidak ada layar) |

## Cara bermain

Satu match berisi 6 pemain: 1 hunter dan 5 survivor, dengan batas 600 detik per map.

- **Survivor** menyalakan generator, lalu kabur lewat pintu keluar. Survivor menang bila 3 orang berhasil kabur.
- **Hunter** memukul survivor yang bersebelahan (tidak diagonal). Survivor dengan HP 0 ditancap, dan mati bila tidak diselamatkan dalam 60 detik.
- **Semak bergaris hijau** menyembunyikan survivor dari hunter yang jauh, tetapi tidak melindungi dari pukulan jarak dekat.

| Tombol | Fungsi |
|---|---|
| W A S D | Bergerak |
| 1 2 3 | Skill |
| Q E R | Item |
| M | Musik nyala/mati |

## Fitur

- Login dan daftar akun, room, serta matchmaking dengan selisih tier maksimal 1.
- Peran hunter diundi, maksimal 3 kali dalam 10 match terakhir.
- Satu session terdiri dari 3 map, dipilih dari 5 map.
- Rank (Bronze sampai Diamond), koin, XP, dan riwayat session.
- Toko berisi 6 item yang bisa ditingkatkan sampai level 3.

## Struktur folder

| Folder/file | Isi |
|---|---|
| `models/` | Pemain, map, skill, item, rank, dan session |
| `services/` | Match, matchmaking, akun, penyimpanan, toko, dan audio |
| `gui/` | Halaman CustomTkinter |
| `assets/` | Musik dan efek suara |
| `data/` | Data pemain, riwayat match, dan log (berubah saat game dimainkan) |
| `tests/` | Tes otomatis |
