import contextlib
import io
import time
import unittest
from types import SimpleNamespace

import customtkinter as ctk

from tests import test_bagian1 as bagian1
from models.enums import RankTier
from models.map_models import KatalogMap
from models.matching_models import RankSystem
from services import storage


@unittest.skipUnless(bagian1._layar_tersedia(), "GUI dilewati: customtkinter / layar tidak tersedia")
class TestPengaturanDanRiwayat(bagian1.DataSementara):
    def _app(self):
        from gui.app import App

        app = App()
        self.addCleanup(app.destroy)
        self.assertTrue(app.handle_login("Putri", "ClassHunt1*")[0])
        for p in app.all_players:
            p.rank_system = RankSystem(RankTier.SILVER, 5)
        app.show_frame("lobby")
        app.update()
        return app

    @staticmethod
    def _tunggu_antrean(app):
        """Next map memakai animasi pop-up antrean; tunggu sampai halaman match tampil lagi."""
        app.update()  # popup baru tampil setelah satu putaran event
        batas = time.monotonic() + 15
        while app.popup_antrean.winfo_ismapped() and time.monotonic() < batas:
            app.update()
            time.sleep(0.01)
        app.update()

    def _mainkan_satu_session(self, app):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(app.handle_start_search()[0])
            halaman = app.frames["match"]
            for i in range(3):
                app.active_match.time = 599
                halaman._skip_to_end()
                if i < 2:
                    halaman.next_btn.invoke()
                    self._tunggu_antrean(app)

    def test_session_selesai_masuk_riwayat_dan_tersimpan(self):
        app = self._app()
        self.assertEqual(app.current_user.riwayat_sesi, [])
        self._mainkan_satu_session(app)
        riwayat = storage.load_players()[0].riwayat_sesi
        self.assertEqual(len(riwayat), 1)
        sesi = riwayat[0]
        self.assertEqual((sesi["nomor"], sesi["maps"]), (1, list(KatalogMap.ROTASI)[:3]))
        self.assertEqual(len(sesi["hasil"]), 3)
        self.assertEqual(sesi["kemenangan"], sum(h["menang"] for h in sesi["hasil"]))

    def test_riwayat_lama_tanpa_field_tetap_terbaca(self):
        self.assertEqual(storage.load_players()[0].riwayat_sesi, [])

    def test_kartu_profil_membuka_halaman_riwayat_satu_kali(self):
        app = self._app()
        self._mainkan_satu_session(app)
        app.show_frame("lobby")
        app.update()
        lobby = app.frames["lobby"]
        dibuka = []
        lobby.on_open_riwayat = lambda: dibuka.append(1)
        for widget in (lobby.profile_title._label, lobby.profile_ava, lobby.profile_detail._label):
            dibuka.clear()
            widget.event_generate("<ButtonRelease-1>")
            self.assertEqual(len(dibuka), 1, widget)  # satu klik = satu pembukaan
        lobby.on_open_riwayat = lambda: app.show_frame("riwayat")
        lobby.profile_title._label.event_generate("<ButtonRelease-1>")
        app.update()
        self.assertEqual(app.current_page, "riwayat")
        self.assertEqual([w for w in app.winfo_children() if isinstance(w, ctk.CTkToplevel)], [])
        halaman = app.frames["riwayat"]
        self.assertIn("1 session selesai", halaman.subjudul.cget("text"))
        self.assertGreaterEqual(len(halaman.daftar.winfo_children()), 1)

    def test_lobby_hanya_punya_satu_tombol_pengaturan(self):
        app = self._app()
        lobby = app.frames["lobby"]
        self.assertEqual(lobby.tombol_pengaturan.cget("text"), "⚙  Pengaturan")
        self.assertFalse(hasattr(lobby, "tombol_musik"))

    def test_ganti_username(self):
        app = self._app()
        user = app.current_user
        for baru, ok in (("", False), ("Putri", False), ("Hana", False), ("x" * 25, False), ("  Putri Baru ", True)):
            self.assertEqual(app.handle_ganti_username(baru)[0], ok, baru)
        self.assertEqual(user.nickname, "Putri Baru")
        self.assertIn("Putri Baru", [p.nickname for p in storage.get_all_players()])
        self.assertNotIn("Putri", [p.nickname for p in storage.get_all_players()])
        app.handle_logout()
        self.assertTrue(app.handle_login("Putri Baru", "ClassHunt1*")[0])
        self.assertFalse(app.handle_login("Putri", "ClassHunt1*")[0])

    def test_halaman_pengaturan_dan_kembali_ke_lobby(self):
        app = self._app()
        lobby = app.frames["lobby"]
        lobby.tombol_pengaturan.invoke()
        app.update()
        self.assertEqual(app.current_page, "pengaturan")
        self.assertEqual([w for w in app.winfo_children() if isinstance(w, ctk.CTkToplevel)], [])  # bukan jendela baru
        hal = app.frames["pengaturan"]
        self.assertEqual(hal.ent_username.get(), "Putri")
        self.assertEqual(hal.ent_email.get(), app.current_user.email)
        self.assertEqual(hal.ent_email.cget("state"), "disabled")

        hal.ent_username.delete(0, "end")
        hal.ent_username.insert(0, "Hana")
        hal._simpan_username()
        self.assertTrue(hal.lbl_username.cget("text").startswith("✖"))
        self.assertEqual(app.current_user.nickname, "Putri")
        hal.ent_username.delete(0, "end")
        hal.ent_username.insert(0, "Putri Baru")
        hal._simpan_username()
        self.assertTrue(hal.lbl_username.cget("text").startswith("✔"))

        hal.ent_lama.insert(0, "salah")
        hal.ent_baru.insert(0, "Baru1234*")
        hal.ent_konfirmasi.insert(0, "Baru1234*")
        hal._simpan_password()
        self.assertTrue(hal.lbl_password.cget("text").startswith("✖"))
        hal.ent_lama.delete(0, "end")
        hal.ent_lama.insert(0, "ClassHunt1*")
        hal._simpan_password()
        self.assertTrue(hal.lbl_password.cget("text").startswith("✔"))
        self.assertEqual(hal.ent_lama.get(), "")

        tombol_kembali = next(w for w in _semua(hal) if isinstance(w, ctk.CTkButton) and "Kembali" in w.cget("text"))
        tombol_kembali.invoke()
        self.assertEqual(app.current_page, "lobby")
        self.assertEqual(lobby.profile_title.cget("text"), "Pemain: Putri Baru")

        lobby.tombol_pengaturan.invoke()
        hal.tombol_logout.invoke()
        self.assertIsNone(app.current_user)
        self.assertEqual(app.current_page, "login")
        self.assertTrue(app.handle_login("Putri Baru", "Baru1234*")[0])

    def test_bilah_gulir_tidak_berbunyi_klik(self):
        from services.audio import PengelolaMusik
        from tests.test_audio import PemutarPalsu
        from gui.app import App

        pemutar = PemutarPalsu()
        app = App(musik=PengelolaMusik(pemutar))
        self.addCleanup(app.destroy)
        self.assertTrue(app.handle_login("Putri", "ClassHunt1*")[0])
        app.show_frame("riwayat")
        app.update()
        pemutar.log.clear()
        gulir = app.frames["riwayat"].daftar._scrollbar
        gulir._canvas.event_generate("<ButtonPress-1>")
        self.assertEqual(pemutar.log, [])


def _semua(widget):
    for anak in widget.winfo_children():
        yield anak
        yield from _semua(anak)


if __name__ == "__main__":
    unittest.main()
