from __future__ import annotations

import copy
import unittest

from migrasi_pemain import migrasi_data_pemain
from services.auth_service import (
    PASSWORD_DUMMY_DEFAULT,
    TIER_RANK,
    AkunTidakDitemukanError,
    AuthService,
    PasswordSalahError,
    PasswordTidakValidError,
    UsernameSudahDigunakanError,
    VerifikasiResetGagalError,
    hash_password,
    validasi_password,
    verifikasi_password,
)
from services.matchmaker_optimizer import saring_kandidat_matchmaker


class _MemoryStore:
    def __init__(self, awal: list[dict] | None = None) -> None:
        self.data = copy.deepcopy(awal) if awal is not None else []

    def muat(self) -> list[dict]:
        return copy.deepcopy(self.data)

    def simpan(self, baru: list[dict]) -> None:
        self.data = copy.deepcopy(baru)


class TestAuthService(unittest.TestCase):
    def setUp(self) -> None:
        self.store = _MemoryStore(
            [
                {
                    "nickname": "Raka",
                    "rank": "Gold",
                    "poin_rank": 4,
                    "koin": 250,
                    "xp": 120,
                    "menang": 3,
                    "kalah": 1,
                    "inventaris": {"Perisai": 1},
                    "riwayat_peran": ["SURVIVOR"],
                }
            ]
        )
        self.auth = AuthService(self.store.muat, self.store.simpan, field_username="nickname")

    def test_aturan_password(self) -> None:
        self.assertEqual(validasi_password("Reandra1234*"), [])
        self.assertEqual(validasi_password("Abc 123*"), [])
        self.assertTrue(validasi_password("Re1*"))          # < 8
        self.assertTrue(validasi_password("reandra1234*"))  # tanpa huruf besar
        self.assertTrue(validasi_password("Reandra****"))   # tanpa angka
        self.assertTrue(validasi_password("Reandra1234"))   # tanpa karakter khusus
        self.assertTrue(validasi_password("Abcdefg 1"))     # spasi saja bukan simbol

    def test_hash_dan_verifikasi(self) -> None:
        h1 = hash_password("Reandra1234*")
        h2 = hash_password("Reandra1234*")
        self.assertNotEqual(h1, h2)  # salt berbeda
        self.assertTrue(verifikasi_password("Reandra1234*", h1))
        self.assertFalse(verifikasi_password("reandra1234*", h1))
        self.assertFalse(verifikasi_password("x", "hash_rusak"))

    def test_daftar_case_sensitive_dan_email_sama(self) -> None:
        self.auth.daftar("Reandra", "sama@mail.com", "Reandra1234*", "Reandra1234*")
        self.auth.daftar("reandra", "sama@mail.com", "Reandra1234*", "Reandra1234*")
        with self.assertRaises(UsernameSudahDigunakanError):
            self.auth.daftar("Reandra", "lain@mail.com", "Reandra1234*", "Reandra1234*")

    def test_akun_lama_pakai_dummy_dan_progres_utuh(self) -> None:
        akun = self.auth.login("Raka", PASSWORD_DUMMY_DEFAULT)
        self.assertEqual(akun["koin"], 250)
        self.assertEqual(akun["inventaris"], {"Perisai": 1})
        self.assertEqual(akun["email"], "raka@classhunt.local")

    def test_login_gagal(self) -> None:
        with self.assertRaises(AkunTidakDitemukanError):
            self.auth.login("raka", PASSWORD_DUMMY_DEFAULT)
        with self.assertRaises(PasswordSalahError):
            self.auth.login("Raka", "Salah123*")

    def test_reset_dan_ubah_password_lokal(self) -> None:
        self.auth.daftar("Budi Santoso", "budi@mail.com", "Budi1234!", "Budi1234!")
        with self.assertRaises(VerifikasiResetGagalError):
            self.auth.cek_reset_password("budi santoso", "budi@mail.com")
        with self.assertRaises(VerifikasiResetGagalError):
            self.auth.cek_reset_password("Budi Santoso", "salah@mail.com")

        self.auth.reset_password("Budi Santoso", "BUDI@mail.com", "Baru1234@", "Baru1234@")
        self.assertIsNotNone(self.auth.login("Budi Santoso", "Baru1234@"))
        with self.assertRaises(PasswordSalahError):
            self.auth.login("Budi Santoso", "Budi1234!")

        with self.assertRaises(PasswordTidakValidError):
            self.auth.ubah_password("Budi Santoso", "Baru1234@", "lemah", "lemah")
        self.auth.ubah_password("Budi Santoso", "Baru1234@", "Final123#", "Final123#")
        self.assertIsNotNone(self.auth.login("Budi Santoso", "Final123#"))

    def test_pencarian_undang_beda_kapital(self) -> None:
        self.assertIsNotNone(self.auth.cari_pemain_persis("Raka"))
        self.assertIsNone(self.auth.cari_pemain_persis("raka"))
        self.assertTrue(self.auth.ada_hanya_beda_kapital("raka"))

    def test_migrasi_50_per_rank_dan_idempotent(self) -> None:
        awal = [{"nickname": "Raka", "rank": "Gold", "poin_rank": 5, "koin": 500}]
        hasil, laporan = migrasi_data_pemain(awal, min_per_rank=50)
        self.assertEqual(laporan["total_pemain"], 250)
        for tier in TIER_RANK:
            self.assertEqual(laporan["total_per_tier"][tier], 50)
        raka = next(p for p in hasil if p["nickname"] == "Raka")
        self.assertEqual(raka["koin"], 500)
        self.assertEqual(raka["email"], "raka@classhunt.local")
        self.assertTrue(verifikasi_password(PASSWORD_DUMMY_DEFAULT, raka["password_hash"]))

        # Idempotent: dijalankan kedua kali tidak menambah duplikat
        hasil2, laporan2 = migrasi_data_pemain(hasil, min_per_rank=50)
        self.assertEqual(len(hasil2), 250)
        self.assertEqual(laporan2["pemain_baru_ditambahkan"], 0)

    def test_optimasi_matchmaker(self) -> None:
        target = {"tiers": [2], "n": 1, "bot": False}
        antrean = [target]
        for t in range(5):
            for i in range(50):
                antrean.append({"tiers": [t], "n": 1, "bot": True, "id": f"{t}-{i}"})
        saring = saring_kandidat_matchmaker(
            antrean,
            target,
            ambil_tiers=lambda r: r["tiers"],
            ambil_jumlah_pemain=lambda r: r["n"],
            adalah_solo_bot=lambda r: r["bot"],
            maks_solo_per_tier=6,
        )
        # 1 target + maks 6 bot x 3 tier valid (Silver, Gold, Platinum) = 19
        self.assertEqual(len(saring), 19)
        for r in saring:
            self.assertTrue(all(1 <= t <= 3 for t in r["tiers"]))


if __name__ == "__main__":
    unittest.main()