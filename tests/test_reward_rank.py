import contextlib
import io
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from models.enums import RankTier, State
from models.item_models import KatalogItem, Perisai
from models.map_models import KatalogMap
from models.matching_models import RankSystem
from models.reward_models import BonusSession, PerformaPemain, RewardHunter, RewardSurvivor
from models.session_models import HasilMap
from services import storage
from services.game_match import Match
from services.session_manager import SessionManager, proses_hasil_match
from services.toko import beli_item, upgrade_item
from tests import test_bagian1 as bagian1
from tests.test_map_session import match_uji


class TestRewardDanRank(unittest.TestCase):
    def test_reward_survivor_untuk_setiap_kontribusi(self):
        kalkulator = RewardSurvivor()
        for perf, nilai in (
            (PerformaPemain(generator=2), 40),
            (PerformaPemain(penyelamatan=2), 60),
            (PerformaPemain(kabur=True), 60),
            (PerformaPemain(skill=8, item=4), 100),
        ):
            with self.subTest(performa=perf):
                h = kalkulator.hitung(False, 100, perf)
                self.assertEqual((h.poin_rank, h.koin, h.xp), (-1, 30 + nilai, 40 + nilai))
        h = kalkulator.hitung(False, 100, PerformaPemain(tumbang=True))
        self.assertEqual((h.poin_rank, h.koin, h.xp), (-2, 30, 40))

    def test_reward_hunter_untuk_tangkapan_dan_tanpa_kontribusi(self):
        kalkulator = RewardHunter()
        for tangkapan, poin in ((0, -2), (1, -2), (2, -1)):
            with self.subTest(tangkapan=tangkapan):
                h = kalkulator.hitung(False, 120, PerformaPemain(tangkapan=tangkapan))
                self.assertEqual((h.poin_rank, h.koin, h.xp),
                                 (poin, 30 + 25 * tangkapan, 40 + 25 * tangkapan))

    def test_bonus_rank_karena_durasi_dan_performa_utama(self):
        h = RewardHunter()
        s = RewardSurvivor()
        for kalkulator, perf in (
            (h, PerformaPemain(tangkapan=3)),
            (s, PerformaPemain(kabur=True)),
            (s, PerformaPemain(generator=1)),
        ):
            with self.subTest(performa=perf):
                self.assertEqual(kalkulator.hitung(True, 600, perf).poin_rank, 3)
                self.assertEqual(kalkulator.hitung(True, 601, perf).poin_rank, 2)
        dasar = h.hitung(True, 601, PerformaPemain())
        self.assertEqual((dasar.poin_rank, dasar.koin, dasar.xp), (1, 100, 100))
        self.assertEqual(h.hitung(True, 600, PerformaPemain()).poin_rank, 2)

    def test_bonus_session_berdasarkan_jumlah_kemenangan(self):
        for menang, nilai in enumerate((100, 150, 200, 300)):
            h = BonusSession.hitung(menang)
            self.assertEqual((h.poin_rank, h.koin, h.xp), (0, nilai, nilai))

    def test_rank_default_dan_poin_melintasi_tier(self):
        rank = RankSystem(RankTier.SILVER, 9)
        rank.add_win()
        self.assertEqual((rank.tier, rank.stars, rank.poin_total()), (RankTier.GOLD, 0, 20))
        rank.add_loss()
        self.assertEqual((rank.tier, rank.stars), (RankTier.SILVER, 9))
        rank.add_win(3)
        self.assertEqual((rank.tier, rank.stars), (RankTier.GOLD, 2))
        rank.add_loss(4)
        self.assertEqual((rank.tier, rank.stars), (RankTier.SILVER, 8))
        rank.add_loss(50)
        rank.add_loss()
        self.assertEqual((rank.tier, rank.stars), (RankTier.BRONZE, 0))
        rank.add_win(55)
        self.assertEqual((rank.tier, rank.stars), (RankTier.DIAMOND, 9))


class TestToko(unittest.TestCase):
    def test_beli_harga_dan_penolakan(self):
        p = bagian1.P("Pemain")
        self.assertFalse(beli_item(p, "Perisai")[0])
        p.koin = 300
        self.assertTrue(beli_item(p, "Perisai")[0])
        self.assertFalse(beli_item(p, "Perisai")[0])
        self.assertFalse(beli_item(p, "Item Tidak Ada")[0])
        self.assertEqual((p.koin, p.inventaris), (150, {"Perisai": 0}))

    def test_upgrade_bertahap_dan_batas_level(self):
        p = bagian1.P("Pemain")
        p.koin = 749
        self.assertFalse(upgrade_item(p, "Perisai")[0])
        self.assertTrue(beli_item(p, "Perisai")[0])
        self.assertTrue(upgrade_item(p, "Perisai")[0])
        self.assertEqual((p.koin, p.inventaris["Perisai"]), (499, 1))
        self.assertTrue(upgrade_item(p, "Perisai")[0])
        self.assertEqual((p.koin, p.inventaris["Perisai"]), (299, 2))
        self.assertFalse(upgrade_item(p, "Perisai")[0])
        p.koin += 1
        self.assertTrue(upgrade_item(p, "Perisai")[0])
        self.assertEqual((p.koin, p.inventaris["Perisai"]), (0, 3))
        self.assertFalse(upgrade_item(p, "Perisai")[0])

    def test_cooldown_berdasarkan_level_dan_map_specialty(self):
        for nama, item in KatalogItem.SEMUA.items():
            for level in range(4):
                with self.subTest(nama=nama, level=level):
                    self.assertEqual(item(level).cooldown, item.COOLDOWN - 3 * level)
                    self.assertEqual(item(level, item.MAP_SPECIALTY).cooldown, item.COOLDOWN - 3 * level - 5)
        self.assertEqual(Perisai.cooldown_di(20), 5)


class TestEfekItem(unittest.TestCase):
    def test_perisai_menahan_pukulan_selama_empat_tick(self):
        m = match_uji(inventaris={"Perisai": 0})
        s = m.controlled_player
        m.hunter.stunned_ticks = 10
        self.assertTrue(m.gunakan_item(0)[0])
        for _ in range(4):
            s.take_hit()
            self.assertEqual(s.hp, 100)
            m.step()
        s.take_hit()
        self.assertEqual(s.hp, 75)
        self.assertFalse(m.gunakan_item(0)[0])

    def test_kit_medis_memulihkan_hp_sendiri_dan_gagal_saat_penuh(self):
        m = match_uji(inventaris={"Kit Medis": 0})
        s = m.controlled_player
        self.assertFalse(m.gunakan_item(0)[0])
        self.assertTrue(s.items[0].ready)
        s.hp = 40
        self.assertTrue(m.gunakan_item(0)[0])
        self.assertEqual(s.hp, 90)
        self.assertEqual(s.stat.item, 1)
        self.assertIn("[ITEM] B memakai Kit Medis", m.logs[-1])
        self.assertFalse(m.gunakan_item(0)[0])

    def test_jebakan_dipicu_saat_langkah_hunter_dan_stun_tiga_tick(self):
        m = match_uji(inventaris={"Jebakan": 0})
        s = m.controlled_player
        s.x, s.y = 3, 3
        m.hunter.x, m.hunter.y = 2, 3
        for bot in m.survivors:
            if bot is not s:
                bot.state = State.DEAD
        self.assertTrue(m.gunakan_item(0)[0])
        s.x = 4
        m.step()
        self.assertEqual(m.hunter.posisi, (3, 3))
        self.assertEqual(m.hunter.stunned_ticks, 3)
        self.assertFalse(m.jebakan)
        for _ in range(3):
            m.step()
            self.assertEqual(m.hunter.posisi, (3, 3))
        self.assertEqual(m.hunter.stunned_ticks, 0)

    def test_kompas_menampakkan_survivor_tersembunyi_empat_tick(self):
        m = match_uji("HUNTER", inventaris={"Kompas Detektor": 0})
        s = m.survivors[0]
        s.x, s.y = 0, 0
        m.map.hiding_spots = {(0, 0)}
        s.stunned_ticks = 20
        self.assertFalse(m.hunter.terlihat(s, m.map))
        self.assertTrue(m.gunakan_item(0)[0])
        for _ in range(4):
            self.assertTrue(m.hunter.terlihat(s, m.map))
            m.step()
        self.assertFalse(m.hunter.terlihat(s, m.map))

    def test_sarung_tangan_memperkuat_satu_pukulan_dan_mencatat_tangkapan(self):
        m = match_uji("HUNTER", inventaris={"Sarung Tangan Besi": 0})
        s = m.survivors[0]
        s.x, s.y = m.hunter.posisi
        s.stunned_ticks = 10
        for bot in m.survivors:
            bot.stunned_ticks = 10
        self.assertTrue(m.gunakan_item(0)[0])
        m.step()
        self.assertEqual(s.hp, 25)
        self.assertFalse(m.hunter.pukulan_kuat)
        m.step()
        m.step()
        self.assertEqual(s.state, State.IMPALED)
        self.assertEqual(m.performa_semua()[m.hunter.name].tangkapan, 1)

    def test_palang_mencegah_kabur_selama_lima_belas_tick(self):
        m = match_uji("HUNTER", inventaris={"Palang Pintu": 0})
        for gen in m.map.generators:
            gen.progress = gen.needed
        s = m.survivors[0]
        s.x, s.y = m.map.exit_pos
        self.assertTrue(m.gunakan_item(0)[0])
        for _ in range(15):
            self.assertFalse(m.pintu_terbuka)
            m.step()
            self.assertEqual(s.state, State.FREE)
        self.assertTrue(m.pintu_terbuka)
        m.step()
        self.assertEqual(s.state, State.ESCAPED)

    def test_item_tidak_tersedia_bagi_bot_atau_peran_lain(self):
        inventaris = {nama: 0 for nama in KatalogItem.SEMUA}
        m = match_uji("HUNTER", inventaris=inventaris)
        self.assertEqual(len(m.hunter.items), 3)
        self.assertTrue(all(item.PERAN == "HUNTER" for item in m.hunter.items))
        self.assertTrue(all(not s.items for s in m.survivors))
        self.assertFalse(Perisai().use(m.hunter, m))
        self.assertFalse(Perisai().use(m.survivors[0], m))


class TestPenyimpanan(bagian1.DataSementara):
    def test_field_baru_dan_lama_dapat_dibaca_ulang(self):
        host, bots = storage.load_players()
        self.assertEqual((host.koin, host.xp, host.total_menang, host.total_kalah), (0, 0, 0, 0))
        self.assertEqual((host.sesi, host.inventaris, host.riwayat_map), (None, {}, {}))
        sesi = SessionManager.mulai_atau_lanjut(host)
        nama = sesi.map_aktif
        SessionManager.catat_hasil_map(host, HasilMap(nama, "HUNTER", True, 2, 100, 100))
        host.koin, host.xp, host.total_menang, host.total_kalah = 230, 420, 2, 1
        host.riwayat_map[nama] = 3
        host.inventaris["Perisai"] = 2
        storage.save_players(host, bots)
        with storage.PEMAIN_JSON.open(encoding="utf-8") as f:
            self.assertEqual(json.load(f)["host"]["sesi"]["indeks"], 1)
        loaded, _ = storage.load_players()
        self.assertEqual(storage._to_dict(loaded), storage._to_dict(host))
        self.assertEqual(SessionManager.mulai_atau_lanjut(loaded).label,
                         "Session #1 — Map 2/3: Perpustakaan Sekolah")

    def test_csv_lama_baru_dan_match_tanpa_session(self):
        storage.RIWAYAT_CSV.write_text(
            "match_id,map,hunter,pemenang,durasi_detik,survivor_kabur\n"
            "1,Pabrik Tua,A,HUNTER,300,0\n",
            encoding="utf-8",
        )
        m = match_uji()
        m.winner = "HUNTER"
        storage.add_history(m, session_id=3, map_index=2)
        storage.add_history(m)
        riwayat = storage.read_history()
        self.assertEqual(riwayat["session_id"].tolist(), [0, 3, 0])
        self.assertEqual(riwayat["map_index"].tolist(), [0, 2, 0])

    def test_log_item_tersimpan_dan_tidak_dihitung_sebagai_skill(self):
        storage.write_log([
            "[001s] [ITEM] Putri memakai Perisai!",
            "[002s] [SKILL] Putri menyenter Hunter!",
        ])
        self.assertIn("[ITEM]", storage.SKILL_TXT.read_text(encoding="utf-8"))
        self.assertEqual(storage.summarize_skill_logs()["total_penggunaan_skill"], 1)
        self.assertEqual(storage.read_log(), ["[002s] [SKILL] Putri menyenter Hunter!"])

    def test_tiga_map_memberi_bonus_sekali_dan_hanya_user_punya_session(self):
        for i in range(3):
            host, bots = storage.load_players()
            sesi = SessionManager.mulai_atau_lanjut(host)
            self.assertEqual((sesi.nomor, sesi.indeks), (1, i))
            peserta = [host, *bots[i:i + 5]]
            m = Match(
                [p.nickname for p in peserta], KatalogMap.buat(sesi.map_aktif),
                hunter_name=host.nickname, controlled_name=host.nickname, verbose=False,
            )
            m.winner, m.time = "HUNTER", 600
            hasil = proses_hasil_match(m, peserta, [host, *bots], host.nickname, pemain_session=host)
            self.assertEqual(hasil.pemain[host.nickname].reward.poin_rank, 2)
            self.assertEqual(hasil.bonus_session.koin if hasil.bonus_session else 0, 300 if i == 2 else 0)
        host, bots = storage.load_players()
        self.assertTrue(host.sesi.selesai)
        self.assertEqual((host.koin, host.xp, host.total_menang), (600, 600, 3))
        self.assertTrue(all(p.sesi is None for p in bots))
        self.assertEqual(SessionManager.mulai_atau_lanjut(host).nomor, 2)
        self.assertEqual(storage.read_history()["map_index"].tolist(), [1, 2, 3])

    def test_penyimpanan_gagal_bisa_diulang_tanpa_reward_ganda(self):
        host, bots = storage.load_players()
        sesi = SessionManager.mulai_atau_lanjut(host)
        peserta = [host, *bots[:5]]
        m = Match([p.nickname for p in peserta], KatalogMap.buat(sesi.map_aktif),
                  hunter_name=host.nickname, verbose=False)
        m.winner = "HUNTER"
        with patch.object(storage, "save_all_players", side_effect=OSError("penulisan gagal")):
            with self.assertRaises(OSError):
                proses_hasil_match(m, peserta, [host, *bots], host.nickname, pemain_session=host)
        self.assertEqual((host.koin, host.sesi.indeks, host.recent_roles), (0, 0, []))
        proses_hasil_match(m, peserta, [host, *bots], host.nickname, pemain_session=host)
        self.assertEqual((host.koin, host.sesi.indeks, host.recent_roles), (100, 1, ["H"]))


@unittest.skipUnless(bagian1._layar_tersedia(), "GUI dilewati: customtkinter / layar tidak tersedia")
class TestGUIFitur(bagian1.DataSementara):
    def test_alur_toko_tombol_item_dan_lanjut_tiga_map(self):
        from gui.app import App

        app = App()
        self.addCleanup(app.destroy)
        self.assertTrue(app.handle_login("Putri", "ClassHunt1*")[0])
        for p in app.all_players:
            p.rank_system = RankSystem(RankTier.SILVER, 5)
        app.current_user.koin = 500
        app.show_frame("toko")
        toko = app.frames["toko"]
        toko.baris["Perisai"][1].invoke()
        toko.baris["Palang Pintu"][1].invoke()
        self.assertEqual(app.current_user.inventaris, {"Perisai": 0, "Palang Pintu": 0})
        self.assertEqual(app.current_user.koin, 50)
        app.show_frame("lobby")

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(app.handle_start_search()[0])
            halaman = app.frames["match"]
            for i, nama in enumerate(list(KatalogMap.ROTASI)[:3], 1):
                match = app.active_match
                self.assertEqual(match.map.name, nama)
                self.assertEqual(halaman.session_label.cget("text"), f"Session #1 — Map {i}/3: {nama}")
                self.assertEqual(app.handle_key_press(SimpleNamespace(keysym="q")), "break")
                self.assertEqual(match.controlled_player.stat.item, 1)
                match.time = 599
                halaman._skip_to_end()
                if i < 3:
                    self.assertTrue(halaman.next_btn.grid_info())
                    halaman.next_btn.invoke()
                    app.update()
                    while app.popup_antrean.winfo_ismapped():  # tunggu animasi antrean selesai
                        app.update()
        self.assertIn("Session #1 selesai", halaman.result_label.cget("text"))
        self.assertFalse(halaman.next_btn.grid_info())
        self.assertTrue(storage.load_players()[0].sesi.selesai)


if __name__ == "__main__":
    unittest.main()
