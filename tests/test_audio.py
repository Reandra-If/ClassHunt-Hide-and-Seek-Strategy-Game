import contextlib
import io
import os
import sys
import unittest
import wave
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests import test_bagian1 as bagian1
from models.enums import RankTier
from models.matching_models import RankSystem
from services.audio import FOLDER_MUSIK, LAGU, PengelolaMusik, _PemutarKosong


class PemutarPalsu:
    nama = "palsu"
    bisa_volume = True

    def __init__(self):
        self.log = []

    def putar(self, path, volume):
        self.log.append(("putar", path.name, round(volume, 3)))

    def efek(self, path, volume):
        self.log.append(("efek", path.name))

    def henti(self):
        self.log.append(("henti",))

    def atur_volume(self, volume):
        self.log.append(("volume", round(volume, 3)))

    def tutup(self):
        self.log.append(("tutup",))


class TestPengelolaMusik(unittest.TestCase):
    def setUp(self):
        self.pemutar = PemutarPalsu()
        self.musik = PengelolaMusik(self.pemutar, volume=0.5)

    def test_file_lagu_ada_dan_cukup_panjang(self):
        for nama, (berkas, _) in LAGU.items():
            with wave.open(str(FOLDER_MUSIK / berkas)) as w:
                self.assertEqual(w.getsampwidth(), 2, nama)
                self.assertGreater(w.getnframes() / w.getframerate(), 20, nama)

    def test_lagu_sama_tidak_diulang_dari_awal(self):
        self.musik.putar("lobby")
        self.musik.putar("lobby")
        self.assertEqual(self.pemutar.log, [("putar", "lobby_theme.wav", 0.5)])

    def test_ganti_lagu_dan_volume_relatif(self):
        self.musik.putar("lobby")
        self.musik.putar("game")
        self.assertEqual(self.pemutar.log[-1], ("putar", "game_theme.wav", round(0.5 * LAGU["game"][1], 3)))

    def test_putar_none_menghentikan(self):
        self.musik.putar("game")
        self.musik.putar(None)
        self.assertEqual(self.pemutar.log[-1], ("henti",))
        self.musik.putar(None)
        self.assertEqual(self.pemutar.log.count(("henti",)), 1)

    def test_toggle_membisukan_dan_melanjutkan_lagu_halaman_saat_ini(self):
        dipanggil = []
        self.musik.tambah_pendengar(lambda: dipanggil.append(self.musik.aktif))
        self.musik.putar("game")
        self.assertFalse(self.musik.toggle())
        self.assertEqual(self.pemutar.log[-1], ("henti",))
        self.musik.putar("lobby")  # pindah halaman saat dibisukan: tetap diam
        self.assertEqual(self.pemutar.log[-1], ("henti",))
        self.assertTrue(self.musik.toggle())
        self.assertEqual(self.pemutar.log[-1], ("putar", "lobby_theme.wav", 0.5))
        self.assertEqual(dipanggil, [False, True])

    def test_atur_volume_membatasi_rentang_dan_menerapkan_ke_lagu_aktif(self):
        self.musik.putar("lobby")
        self.musik.atur_volume(2)
        self.assertEqual(self.musik.volume, 1.0)
        self.assertEqual(self.pemutar.log[-1], ("volume", 1.0))
        self.musik.atur_volume(-1)
        self.assertEqual(self.musik.volume, 0.0)

    def test_file_hilang_dan_pemutar_error_tidak_menjatuhkan_game(self):
        kosong = PengelolaMusik(self.pemutar, folder="/folder/tidak/ada")
        kosong.putar("lobby")
        self.assertEqual(self.pemutar.log, [])

        class Rusak(PemutarPalsu):
            def putar(self, path, volume):
                raise RuntimeError("perangkat audio tidak ada")

        rusak = PengelolaMusik(Rusak())
        rusak.putar("lobby")
        rusak.putar("game")
        rusak.tutup()

    def test_pemutar_kosong_ditandai_tidak_tersedia(self):
        self.assertTrue(self.musik.tersedia)
        self.assertFalse(PengelolaMusik(_PemutarKosong("x")).tersedia)

    def test_pemutar_pygame_sungguhan_dengan_driver_audio_palsu(self):
        try:
            import pygame  # noqa: F401
        except ImportError:
            self.skipTest("pygame belum terpasang")
        sebelumnya = os.environ.get("SDL_AUDIODRIVER")
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        self.addCleanup(lambda: os.environ.pop("SDL_AUDIODRIVER", None) if sebelumnya is None
                        else os.environ.__setitem__("SDL_AUDIODRIVER", sebelumnya))
        from services.audio import _PemutarPygame

        musik = PengelolaMusik(_PemutarPygame())
        self.addCleanup(musik.tutup)
        musik.putar("lobby")
        self.assertTrue(pygame.mixer.music.get_busy())
        musik.toggle()
        self.assertFalse(pygame.mixer.music.get_busy())


@unittest.skipUnless(bagian1._layar_tersedia(), "GUI dilewati: customtkinter / layar tidak tersedia")
class TestMusikDiGUI(bagian1.DataSementara):
    def test_musik_mengikuti_halaman_dan_tombol_m(self):
        from gui.app import App

        pemutar = PemutarPalsu()
        app = App(musik=PengelolaMusik(pemutar))
        self.addCleanup(app.destroy)
        self.assertEqual(pemutar.log, [("putar", "login_theme.wav", 0.5)])
        app.update()
        tombol = app.frames["login"].login_btn
        tombol._canvas.event_generate("<ButtonPress-1>")
        self.assertEqual(pemutar.log[-1], ("efek", "klik.wav"))
        tombol.configure(state="disabled")
        jumlah = len(pemutar.log)
        tombol._canvas.event_generate("<ButtonPress-1>")
        self.assertEqual(len(pemutar.log), jumlah)  # tombol mati tidak berbunyi
        tombol.configure(state="normal")
        pemutar.log.clear()
        self.assertTrue(app.handle_login("Putri", "ClassHunt1*")[0])
        for p in app.all_players:
            p.rank_system = RankSystem(RankTier.SILVER, 5)

        app.show_frame("lobby")
        app.show_frame("toko")
        app.show_frame("lobby")
        self.assertEqual(pemutar.log, [("putar", "lobby_theme.wav", 0.5)])  # tidak diulang antar lobby/toko

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(app.handle_start_search()[0])
        self.assertEqual(pemutar.log[-1][:2], ("putar", "game_theme.wav"))
        pemutar.log.clear()
        for tombol in "wasd123qer":
            app.handle_key_press(SimpleNamespace(keysym=tombol))
        self.assertNotIn(("efek", "klik.wav"), pemutar.log)  # tombol permainan senyap
        self.assertEqual(app.handle_key_press(SimpleNamespace(keysym="m")), "break")
        self.assertEqual(pemutar.log[-1], ("henti",))
        self.assertIn(("efek", "klik.wav"), pemutar.log)
        self.assertEqual(app.frames["match"].tombol_musik.cget("text"), "Musik: Mati")
        app.handle_key_press(SimpleNamespace(keysym="m"))
        self.assertEqual(pemutar.log[-1][:2], ("putar", "game_theme.wav"))
        self.assertEqual(app.frames["match"].tombol_musik.cget("text"), "Musik: Hidup")

        app.show_frame("pengaturan")
        app.update()
        app.frames["pengaturan"].tombol_musik.invoke()
        self.assertEqual(pemutar.log[-1], ("henti",))
        app.show_frame("login")
        self.assertEqual(pemutar.log[-1], ("henti",))  # tetap diam saat musik dimatikan


@unittest.skipUnless(bagian1._layar_tersedia(), "GUI dilewati: customtkinter / layar tidak tersedia")
class TestBunyiKoinToko(bagian1.DataSementara):
    def test_koin_hanya_berbunyi_saat_pembelian_berhasil(self):
        from gui.app import App

        pemutar = PemutarPalsu()
        app = App(musik=PengelolaMusik(pemutar))
        self.addCleanup(app.destroy)
        self.assertTrue(app.handle_login("Putri", "ClassHunt1*")[0])
        app.current_user.koin = 1000
        app.show_frame("toko")
        toko = app.frames["toko"]
        pemutar.log.clear()
        toko.baris["Perisai"][1].invoke()  # beli
        self.assertEqual(pemutar.log, [("efek", "koin.wav")])
        pemutar.log.clear()
        toko.baris["Perisai"][1].invoke()  # upgrade
        self.assertEqual(pemutar.log, [("efek", "koin.wav")])
        app.current_user.koin = 0
        pemutar.log.clear()
        self.assertFalse(app.handle_buy_item("Palang Pintu")[0])  # koin kurang: gagal
        toko._transaksi("Palang Pintu")
        self.assertEqual(pemutar.log, [])

    def test_berkas_koin_ada_dan_valid(self):
        with wave.open(str(FOLDER_MUSIK / "koin.wav")) as w:
            self.assertGreater(w.getnframes(), 0)


if __name__ == "__main__":
    unittest.main()
