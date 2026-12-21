import json
import unittest

from migrasi_pemain import migrasi_data_pemain
from services import storage
from services.akun import buat_auth_service
from services.auth_service import PASSWORD_DUMMY_DEFAULT, AkunTidakDitemukanError
from tests.test_bagian1 import DataSementara


class TestIntegrasiAkun(DataSementara):
    def buat(self):
        host, lain = storage.load_players()
        semua = [host] + lain
        return semua, buat_auth_service(semua, host.nickname)

    def test_daftar_tersimpan_dan_bertahan_setelah_disimpan_game(self):
        semua, auth = self.buat()
        auth.daftar("Budi Santoso", "budi@mail.com", "Budi1234!", "Budi1234!")
        auth.daftar("budi santoso", "budi@mail.com", "Budi1234!", "Budi1234!")
        storage.save_all_players(semua, semua[0].nickname)
        _, auth2 = self.buat()
        self.assertEqual(auth2.login("Budi Santoso", "Budi1234!")["tier"], "BRONZE")
        with self.assertRaises(AkunTidakDitemukanError):
            auth2.login("BUDI SANTOSO", "Budi1234!")

    def test_akun_lama_login_dengan_password_dummy(self):
        _, auth = self.buat()
        auth.login("Putri", PASSWORD_DUMMY_DEFAULT)
        host, _ = storage.load_players()
        self.assertTrue(host.password_hash)
        self.assertNotIn("password_hash", storage.read_players_summary()["host"])

    def test_migrasi_format_game(self):
        with open(storage.PEMAIN_JSON, encoding="utf-8") as f:
            data = json.load(f)
        data["pemain"][0].update(riwayat_role=["H"], total_kalah=3, item={"Perisai": 1})
        hasil, laporan = migrasi_data_pemain(data)
        self.assertEqual(laporan["total_pemain"], 250)
        self.assertIn("password_hash", hasil["host"])
        for bot in hasil["pemain"][len(data["pemain"]):]:
            self.assertFalse(bot.get("riwayat_role") or bot.get("total_kalah") or bot.get("item"))

    def test_nama_berspasi_dihitung_terpisah(self):
        storage.write_skill_log([
            "[001s] [SKILL] Aditya Pratama mengaktifkan Dash!",
            "[002s] [SKILL] Aditya Pratama (Hunter) mengaktifkan Dash!",
            "[003s] [SKILL] Aditya Saputra menjadi transparan!",
        ], overwrite=True)
        top = storage.summarize_skill_logs()["pemain_paling_sering_skill"]
        self.assertEqual(top, {"nickname": "Aditya Pratama", "jumlah": 2})


if __name__ == "__main__":
    unittest.main()
