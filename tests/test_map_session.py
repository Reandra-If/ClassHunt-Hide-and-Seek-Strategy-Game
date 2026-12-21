import unittest

from models.enums import State
from models.map_models import GameMap, Generator, KatalogMap
from models.session_models import RotasiMap
from services.game_match import Match


def match_uji(peran="SURVIVOR", peta=None, inventaris=None):
    if peta is None:
        peta = GameMap("Arena Uji", 8, 8)
        peta.impale_points = [(6, 6)]
        peta.generators = [Generator(0, 7)]
    nama = "A" if peran == "HUNTER" else "B"
    return Match(list("ABCDEF"), peta, seed=0, hunter_name="A", controlled_name=nama,
                 item_user=inventaris, verbose=False, on_log=lambda _: None)


class TestRotasiDanMap(unittest.TestCase):
    def test_spawn_survivor_cukup_jauh_dari_hunter_di_semua_map(self):
        for nama in (*KatalogMap.ROTASI, "Pabrik Tua"):
            peta = KatalogMap.buat(nama)
            for posisi in peta.spawn_hider:
                self.assertGreaterEqual(peta.jarak_jalur(posisi, peta.spawn_seeker),
                                        GameMap.MIN_JARAK_SPAWN, f"{nama} {posisi}")

    def test_layout_dengan_spawn_survivor_terlalu_dekat_ditolak(self):
        with self.assertRaises(ValueError):
            GameMap.dari_layout("Dekat", "uji", """
##########
#hhhhhS..#
#.G....I.#
#.....E..#
##########
""")

    def test_lima_session_dan_rotasi_berulang_tanpa_map_ganda(self):
        maps = list(KatalogMap.ROTASI)
        rotasi = RotasiMap()
        urutan = ((0, 1, 2), (3, 4, 0), (1, 2, 3), (4, 0, 1), (2, 3, 4))
        for indeks in urutan * 2:
            hasil = rotasi.pilih()
            self.assertEqual(hasil, [maps[i] for i in indeks])
            self.assertEqual(len(set(hasil)), 3)

    def test_keenam_map_memiliki_titik_penting_yang_terjangkau(self):
        ukuran = set()
        for nama in (*KatalogMap.ROTASI, "Pabrik Tua"):
            with self.subTest(nama=nama):
                peta = KatalogMap.buat(nama)
                self.assertTrue(peta.validasi())
                self.assertTrue(peta.obstacles)
                self.assertTrue(peta.hiding_spots)
                ukuran.add((peta.width, peta.height))
                m = match_uji(peta=peta)
                self.assertEqual(m.hunter.posisi, peta.spawn_seeker)
                self.assertEqual(len({s.posisi for s in m.survivors}), 5)
                self.assertTrue(all(s.posisi in peta.spawn_hider for s in m.survivors))
                for tujuan in [peta.exit_pos, *peta.impale_points, *peta.spawn_hider,
                               *((g.x, g.y) for g in peta.generators)]:
                    posisi = peta.spawn_seeker
                    for _ in range(peta.width * peta.height):
                        self.assertTrue(peta.bisa_dilalui(*posisi))
                        if posisi == tujuan:
                            break
                        posisi = peta.langkah_berikutnya(posisi, tujuan)
                    self.assertEqual(posisi, tujuan)
        self.assertEqual(len(ukuran), 6)

    def test_layout_dengan_titik_terisolasi_ditolak(self):
        with self.assertRaisesRegex(ValueError, "terhalang"):
            GameMap.dari_layout("Terisolasi", "", "S#E\n.#I\nh#G\nh#.\nh##\nh##\nh##")


class TestKontrol(unittest.TestCase):
    def setUp(self):
        self.match = match_uji()
        self.user = self.match.controlled_player
        self.user.x, self.user.y = 3, 3
        self.match.hunter.stunned_ticks = self.match.TIME_LIMIT
        for p in self.match.survivors:
            if p is not self.user:
                p.state = State.DEAD

    def test_wasd_peka_arah_dan_menerima_huruf_besar_kecil(self):
        for tombol, posisi in (("w", (3, 2)), ("A", (2, 2)), ("s", (2, 3)), ("D", (3, 3))):
            self.assertTrue(self.match.antre_gerak(tombol))
            self.match.step()
            self.assertEqual(self.user.posisi, posisi)
        self.assertFalse(self.match.antre_gerak("X"))

    def test_antrean_dibatasi_dan_arah_terbaru_menang(self):
        for _ in range(20):
            self.match.antre_gerak("D")
        self.match.antre_gerak("W")
        self.assertEqual(len(self.user._antrean), self.user.batas_antrean)
        self.match.step()
        self.assertEqual(self.user.posisi, (4, 3))
        self.match.step()
        self.assertEqual(self.user.posisi, (4, 2))
        self.match.step()
        self.assertEqual(self.user.posisi, (4, 2))

    def test_dinding_dan_batas_menahan_pemain(self):
        self.user.x, self.user.y = 0, 0
        self.match.map.obstacles = {(1, 0)}
        for tombol in "WAD":
            self.match.antre_gerak(tombol)
            self.match.step()
            self.assertEqual(self.user.posisi, (0, 0))
        self.match.antre_gerak("S")
        self.match.step()
        self.assertEqual(self.user.posisi, (0, 1))

    def test_antrean_dikonsumsi_sesuai_kecepatan_survivor_dan_hunter(self):
        for _ in range(2):
            self.match.antre_gerak("D")
        self.match.step()
        self.assertEqual(self.user.posisi, (4, 3))
        self.assertTrue(self.match.gunakan_skill(0)[0])
        for _ in range(3):
            self.match.antre_gerak("D")
        self.match.step()
        self.assertEqual(self.user.posisi, (6, 3))
        self.match.step()
        self.assertEqual(self.user.posisi, (7, 3))

        match = match_uji("HUNTER")
        hunter = match.hunter
        hunter.x, hunter.y = 0, 5
        for s in match.survivors:
            s.stunned_ticks = 10
        for _ in range(4):
            match.antre_gerak("D")
        match.step()
        self.assertEqual(hunter.posisi, (2, 5))
        self.assertTrue(match.gunakan_skill(0)[0])
        for _ in range(4):
            match.antre_gerak("D")
        match.step()
        self.assertEqual(hunter.posisi, (6, 5))

    def test_skill_manual_gagal_syarat_sukses_lalu_kena_cooldown(self):
        ok, pesan = self.match.gunakan_skill(1)
        self.assertFalse(ok)
        self.assertIn("Syarat", pesan)
        self.assertTrue(self.user.skills[1].ready)
        target = next(p for p in self.match.survivors if p is not self.user)
        target.state = State.FREE
        target.x, target.y = 3, 4
        target.hp = 30
        self.assertTrue(self.match.gunakan_skill(1)[0])
        self.assertGreater(target.hp, 30)
        ok, pesan = self.match.gunakan_skill(1)
        self.assertFalse(ok)
        self.assertIn("cooldown", pesan)
        self.assertEqual(self.match.performa_semua()[self.user.name].skill, 1)

    def test_survivor_memperbaiki_menyelamatkan_dan_kabur_di_petak(self):
        peta = self.match.map
        gen = peta.generators[0]
        self.user.x, self.user.y = gen.x, gen.y
        gen.needed = 1
        self.match.step()
        self.assertTrue(gen.done)
        teman = next(p for p in self.match.survivors if p is not self.user)
        teman.x, teman.y = 0, 6
        teman.state, teman.impale_timer = State.IMPALED, 10
        self.match.step()
        self.assertEqual(teman.state, State.FREE)
        self.user.x, self.user.y = peta.exit_pos
        self.match.step()
        perf = self.match.performa_semua()[self.user.name]
        self.assertEqual((perf.generator, perf.penyelamatan, perf.kabur), (1, 1, True))
        self.assertIsNone(self.match.winner)
        self.assertFalse(self.match.antre_gerak("A"))

    def test_kontrol_dan_skill_diabaikan_setelah_match_berakhir(self):
        self.match.time = 599
        self.match.step()
        self.assertEqual(self.match.winner, "HUNTER")
        self.assertFalse(self.match.antre_gerak("W"))
        self.assertFalse(self.match.gunakan_skill(0)[0])


class TestBot(unittest.TestCase):
    def test_bot_memutar_lewat_bukaan_dinding(self):
        m = match_uji("HUNTER")
        m.map.obstacles = {(2, y) for y in range(7)}
        s = m.survivors[0]
        s.x, s.y = 1, 1
        m.map.generators = [Generator(4, 1)]
        for _ in range(16):
            s.act(m)
            self.assertTrue(m.map.bisa_dilalui(*s.posisi))
        self.assertEqual(s.posisi, (4, 1))

    def test_hunter_abaikan_survivor_tersembunyi_kecuali_bersebelahan(self):
        m = match_uji()
        m.map.hiding_spots = {(2, 0)}
        m.map.generators = [Generator(0, 6)]
        for s in m.survivors:
            if s is not m.controlled_player:
                s.state = State.DEAD
        s = m.controlled_player
        s.x, s.y = 2, 0
        m.hunter.x, m.hunter.y = 0, 0
        m.hunter.act(m)
        self.assertEqual(m.hunter.posisi, (0, 2))
        self.assertEqual(s.hp, 100)
        m.map.generators[0].progress = m.map.generators[0].needed
        m.map.exit_pos = (0, 7)
        m.hunter.act(m)
        self.assertEqual(m.hunter.posisi, (0, 4))
        m.hunter.x, m.hunter.y = 1, 0
        m.hunter.act(m)
        self.assertEqual(s.hp, 75)

    def test_hunter_memukul_saat_melewati_semak(self):
        m = match_uji()
        m.map.hiding_spots = {(2, 0)}
        s = m.controlled_player
        for lain in m.survivors:
            if lain is not s:
                lain.state = State.DEAD
        s.x, s.y = 2, 0
        m.hunter.x, m.hunter.y = 0, 1
        m.hunter.move_toward(m, 4, 1, 4)
        self.assertEqual(s.hp, 75)

    def test_hunter_bot_akhirnya_menancap_survivor_yang_diam_di_semak(self):
        for nama in (*KatalogMap.ROTASI, "Pabrik Tua"):
            for kandidat in sorted(KatalogMap.buat(nama).hiding_spots):
                peta = KatalogMap.buat(nama)
                m = Match(list("ABCDEF"), peta, seed=0, hunter_name="A", controlled_name="B",
                          verbose=False, on_log=lambda _: None)
                s = m.controlled_player
                for lain in m.survivors:
                    if lain is not s:
                        lain.state = State.DEAD
                s.x, s.y = kandidat
                for _ in range(Match.TIME_LIMIT):
                    if s.state != State.FREE or m.winner:
                        break
                    m.step()
                self.assertEqual(s.state, State.IMPALED, f"{nama} semak {kandidat}")
                self.assertIn(s.posisi, peta.impale_points)

    def test_pemain_yang_berkontribusi_mendapat_kredit_generator_selesai(self):
        m = match_uji()
        gen = m.map.generators[0]
        gen.needed = 2
        s1, s2 = m.survivors[:2]
        s1.perbaiki(gen, m)
        self.assertEqual(s1.stat.generator, 0)
        s2.perbaiki(gen, m)
        self.assertEqual((s1.stat.generator, s2.stat.generator), (1, 1))


if __name__ == "__main__":
    unittest.main()
