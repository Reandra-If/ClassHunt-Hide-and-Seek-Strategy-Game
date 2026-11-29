import contextlib
import io
import itertools
import json
import os
import random
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from models.enums import RankTier
from models.matching_models import HUNTER_WINDOW, MAX_HUNTER, RankSystem, Room, RoomPlayer
from services import storage
from services.matchmaker import Matchmaker
from services.role_picker import pick_hunter


def P(nama, tier="SILVER", bintang=1, roles=None):
    return RoomPlayer(nama, RankSystem(RankTier[tier], bintang), recent_roles=roles)


def room_dari(spec, awalan="r"):
    """spec = [(jumlah_anggota, tier), ...] -> list Room dengan nickname unik."""
    hasil = []
    for k, (jumlah, tier) in enumerate(spec):
        room = Room(P(f"{awalan}{k}_0", tier))
        for j in range(1, jumlah):
            assert room.add_member(P(f"{awalan}{k}_{j}", tier))
        hasil.append(room)
    return hasil


def jalankan(rooms, **kw):
    mm = Matchmaker()
    with contextlib.redirect_stdout(io.StringIO()):
        for r in rooms:
            mm.start_matching(r)
        match = mm.process_queue(verbose=True, **kw)
    return mm, match


class TestRoomRules(unittest.TestCase):
    def test_silver_dan_platinum_ditolak(self):
        self.assertFalse(Room(P("R", "SILVER")).add_member(P("N", "PLATINUM")))

    def test_selisih_dihitung_dari_semua_anggota_bukan_urutan(self):
        r = Room(P("B", "BRONZE")); r.add_member(P("S", "SILVER"))
        self.assertFalse(r.add_member(P("G", "GOLD")))
        r = Room(P("S", "SILVER")); r.add_member(P("G", "GOLD"))
        self.assertFalse(r.add_member(P("B", "BRONZE")))

    def test_nickname_kembar_dan_room_penuh_ditolak(self):
        r = Room(P("A", "GOLD"))
        self.assertFalse(r.add_member(P("a", "GOLD")))
        for i in range(5):
            self.assertTrue(r.add_member(P(f"P{i}", "GOLD")))
        self.assertFalse(r.add_member(P("X", "GOLD")))

    def test_is_rank_valid_berubah_setelah_rank_update(self):
        a, b = P("A", "SILVER", 0), P("B", "GOLD", 9)
        room = Room(a); room.add_member(b)
        self.assertTrue(room.is_rank_valid())
        a.rank_system.add_loss(); b.rank_system.add_win()      # A turun Bronze, B naik Platinum
        self.assertFalse(room.is_rank_valid())


class TestMatchmaker(unittest.TestCase):
    def test_kombinasi_yang_sah(self):
        for spec in ([(4, "SILVER"), (2, "SILVER")],
                     [(3, "SILVER"), (2, "SILVER"), (1, "SILVER")],
                     [(3, "BRONZE"), (3, "SILVER")],
                     [(6, "GOLD")]):
            _, m = jalankan(room_dari(spec))
            self.assertIsNotNone(m, spec)

    def test_kombinasi_yang_tidak_sah(self):
        mm, m = jalankan(room_dari([(4, "SILVER"), (3, "SILVER")]))
        self.assertIsNone(m)
        self.assertEqual(len(mm.queue), 2)            # tidak ada room yang dipotong / dibuang
        _, m = jalankan(room_dari([(3, "BRONZE"), (3, "GOLD")]))
        self.assertIsNone(m)                          # selisih 2 tier

    def test_room_terpakai_keluar_antrean_sisanya_tetap(self):
        mm, m = jalankan(room_dari([(2, "SILVER")] * 4))
        self.assertIsNotNone(m)
        self.assertEqual(len(mm.queue), 1)

    def test_room_dengan_selisih_rank_tidak_sah_ditolak_masuk_antrean(self):
        a, b = P("A", "SILVER", 0), P("B", "GOLD", 9)
        room = Room(a); room.add_member(b)
        a.rank_system.add_loss(); b.rank_system.add_win()
        mm = Matchmaker()
        with contextlib.redirect_stdout(io.StringIO()):
            mm.start_matching(room)
        self.assertEqual(mm.queue, [])

    def test_acak_dibandingkan_brute_force(self):
        tiers = ["BRONZE", "SILVER", "GOLD", "PLATINUM"]
        for seed in range(400):
            rr = random.Random(seed)
            n = rr.randint(2, 9)
            spec = [(rr.choice([1, 1, 1, 2, 2, 3, 4, 5]), rr.choice(tiers)) for _ in range(n)]
            mm, m = jalankan(room_dari(spec))
            ada = any(
                sum(spec[i][0] for i in comb) == 6
                and max(RankTier[spec[i][1]].value for i in comb) - min(RankTier[spec[i][1]].value for i in comb) <= 1
                for k in range(1, n + 1) for comb in itertools.combinations(range(n), k)
            )
            self.assertEqual(ada, m is not None, f"seed={seed} spec={spec}")
            if m is not None:
                nama = [p.nickname for p in mm.last_matched_players]
                lv = [p.rank_level for p in mm.last_matched_players]
                self.assertEqual(len(set(nama)), 6)
                self.assertLessEqual(max(lv) - min(lv), 1)
                for k, (jumlah, _) in enumerate(spec):      # room tidak terpecah
                    ikut = [f"r{k}_{j}" in nama for j in range(jumlah)]
                    self.assertTrue(all(ikut) or not any(ikut), f"room {k} terpecah, seed={seed}")


class TestMustInclude(unittest.TestCase):
    """Regresi bug: pemain yang menekan Cari Match harus ikut match, bukan match bot lawan bot."""

    def setUp(self):
        self.platinum = Room(P("Nabil", "PLATINUM"))
        self.lain = room_dari([(1, "GOLD")] * 3 + [(1, "BRONZE")] * 3 + [(1, "SILVER")] * 3, "x")

    def test_tanpa_must_include_bot_bisa_bermain_tanpa_pemain(self):
        mm, m = jalankan([self.platinum] + self.lain)
        self.assertIsNotNone(m)                                   # perilaku lama (penyebab bug)
        self.assertNotIn("Nabil", [p.nickname for p in mm.last_matched_players])

    def test_dengan_must_include_tidak_ada_match_bila_room_tidak_cocok(self):
        mm, m = jalankan([self.platinum] + self.lain, must_include=self.platinum)
        self.assertIsNone(m)
        self.assertEqual(mm.last_matched_players, [])

    def test_dengan_must_include_pemain_selalu_ikut(self):
        host = Room(P("Putri", "SILVER"))
        mm, m = jalankan([host] + room_dari([(1, "SILVER")] * 3 + [(1, "BRONZE")] * 3, "y"), must_include=host)
        self.assertIsNotNone(m)
        self.assertIn("Putri", [p.nickname for p in mm.last_matched_players])
        self.assertEqual(len(mm.last_matched_players), 6)

    def test_must_include_menjaga_party_tetap_utuh(self):
        party = room_dari([(3, "SILVER")], "pt")[0]
        mm, m = jalankan([party] + room_dari([(2, "SILVER"), (1, "SILVER"), (1, "GOLD")], "z"), must_include=party)
        self.assertIsNotNone(m)
        nama = [p.nickname for p in mm.last_matched_players]
        self.assertTrue(all(f"pt0_{j}" in nama for j in range(3)))

    def test_must_include_room_tidak_sah_ditolak(self):
        a, b = P("A", "SILVER", 0), P("B", "GOLD", 9)
        room = Room(a); room.add_member(b)
        a.rank_system.add_loss(); b.rank_system.add_win()
        mm = Matchmaker()
        mm.queue.append({"room": room, "joined_time": 0})        # dipaksa masuk antrean
        self.assertIsNone(mm._find_match_entries(room))


class TestRolePicker(unittest.TestCase):
    def test_pemain_kena_batas_tidak_pernah_jadi_hunter(self):
        ps = [P(f"P{i}") for i in range(6)]
        ps[2] = P("Capped", roles=["H", "H", "H"] + ["S"] * 7)
        for s in range(300):
            hunter, logs = pick_hunter(ps, random.Random(s))
            self.assertNotEqual(hunter.nickname, "Capped")
        self.assertTrue(any("Capped" in l and "dilewati" in l for l in logs))

    def test_semua_kena_batas_pilih_yang_paling_sedikit(self):
        ps = [P(f"A{i}", roles=["H"] * (3 + i % 2) + ["S"] * 6) for i in range(6)]
        hunter, logs = pick_hunter(ps, random.Random(0))
        self.assertEqual(hunter.hunter_count(), 3)
        self.assertTrue(any("Fallback" in l for l in logs))

    def test_peluang_sama_rata(self):
        ps = [P(f"E{i}") for i in range(6)]
        frek = {}
        for s in range(6000):
            h, _ = pick_hunter(ps, random.Random(s))
            frek[h.nickname] = frek.get(h.nickname, 0) + 1
        self.assertEqual(len(frek), 6)
        for v in frek.values():
            self.assertTrue(0.14 < v / 6000 < 0.19)

    def test_jendela_10_match_bergeser(self):
        p = P("W")
        for _ in range(3): p.record_role("H")
        for _ in range(HUNTER_WINDOW): p.record_role("S")
        self.assertEqual(p.hunter_count(), 0)
        self.assertEqual(len(p.recent_roles), HUNTER_WINDOW)

    def test_batas_tidak_pernah_dilanggar_dalam_match_berurutan(self):
        rng = random.Random(7)
        semua = [P(f"P{i:02d}") for i in range(12)]
        for _ in range(500):
            pool = rng.sample(semua, 6)
            mm = Matchmaker()
            with contextlib.redirect_stdout(io.StringIO()):
                r = Room(pool[0]); r.add_member(pool[1]); mm.start_matching(r)
                for p in pool[2:]:
                    mm.start_matching(Room(p))
                m = mm.process_queue(seed=rng.random())
            for p in mm.last_matched_players:
                p.record_role("H" if p.nickname == m.hunter.name else "S")
            self.assertTrue(all(p.hunter_count() <= MAX_HUNTER for p in semua))


DATA_UJI = {
    "host": {"nickname": "Putri", "tier": "SILVER", "stars": 8},     # sengaja tanpa riwayat_role (file lama)
    "pemain": [
        {"nickname": "Bob", "tier": "BRONZE", "stars": 4},
        {"nickname": "Charlie", "tier": "BRONZE", "stars": 9},
        {"nickname": "Diana", "tier": "GOLD", "stars": 8},
        {"nickname": "Eve", "tier": "BRONZE", "stars": 6},
        {"nickname": "Frank", "tier": "BRONZE", "stars": 3},
        {"nickname": "Reandra", "tier": "SILVER", "stars": 7},
        {"nickname": "Nabil", "tier": "PLATINUM", "stars": 0},
        {"nickname": "Gina", "tier": "SILVER", "stars": 6},
        {"nickname": "Hana", "tier": "SILVER", "stars": 6},
        {"nickname": "Ivan", "tier": "GOLD", "stars": 1},
        {"nickname": "Joko", "tier": "GOLD", "stars": 3},
    ],
}


class DataSementara(unittest.TestCase):
    """Mengarahkan semua path storage ke folder sementara supaya data/ asli aman."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self._asli = {k: getattr(storage, k) for k in ("DATA", "PEMAIN_JSON", "SKILL_TXT", "LOG_TXT", "ROLE_TXT", "RIWAYAT_CSV")}
        storage.DATA = storage.Path(self.tmp)
        storage.PEMAIN_JSON = storage.DATA / "pemain.json"
        storage.SKILL_TXT = storage.LOG_TXT = storage.DATA / "log_skill.txt"
        storage.ROLE_TXT = storage.DATA / "log_role.txt"
        storage.RIWAYAT_CSV = storage.DATA / "riwayat_match.csv"
        with open(storage.PEMAIN_JSON, "w", encoding="utf-8") as f:
            json.dump(DATA_UJI, f)

    def tearDown(self):
        for k, v in self._asli.items():
            setattr(storage, k, v)
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestStorage(DataSementara):
    def test_file_lama_tanpa_riwayat_role_terbaca(self):
        host, lain = storage.load_players()
        self.assertEqual(host.recent_roles, [])
        self.assertEqual(len(lain), 11)

    def test_riwayat_role_tersimpan_dan_terbaca_ulang(self):
        host, lain = storage.load_players()
        host.record_role("H"); host.record_role("S")
        storage.save_players(host, lain)
        host2, _ = storage.load_players()
        self.assertEqual(host2.recent_roles, ["H", "S"])

    def test_log_role_ditulis(self):
        self.assertEqual(storage.write_role_log(["[ROLE] tes"]), 1)
        with open(storage.ROLE_TXT, encoding="utf-8") as f:
            self.assertIn("[ROLE] tes", f.read())

    def test_cari_nickname_tidak_peka_huruf(self):
        self.assertEqual(storage.find_player_by_nickname("  nabil ").nickname, "Nabil")
        self.assertIsNone(storage.find_player_by_nickname("Zzz"))
        self.assertIsNone(storage.find_player_by_nickname(""))


def _layar_tersedia():
    try:
        import customtkinter  # noqa: F401
        import tkinter
        tkinter.Tk().destroy()
        return True
    except Exception:
        return False


@unittest.skipUnless(_layar_tersedia(), "GUI dilewati: customtkinter / layar tidak tersedia")
class TestGUI(DataSementara):
    def setUp(self):
        super().setUp()
        from gui.app import App
        self.app = App()

    def tearDown(self):
        self.app.destroy()
        super().tearDown()

    def cari(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return self.app.handle_start_search()

    def test_login(self):
        self.assertFalse(self.app.handle_login("Zzz")[0])
        self.assertFalse(self.app.handle_login("   ")[0])
        self.assertTrue(self.app.handle_login("putri")[0])

    def test_bug_pemain_tanpa_lawan_cocok_tidak_dapat_match_palsu(self):
        self.app.handle_login("Nabil")                 # Platinum: hanya 4 pemain Platinum/Gold
        ok, pesan = self.cari()
        self.assertFalse(ok)
        self.assertIsNone(self.app.active_match)
        self.assertIn("kombinasi", pesan)

    def test_pemain_selalu_ikut_match_yang_ditampilkan(self):
        for nama in ["Putri", "Bob", "Charlie", "Diana", "Eve", "Frank", "Reandra", "Gina", "Hana", "Ivan", "Joko"]:
            self.app.handle_login(nama)
            ok, _ = self.cari()
            self.assertTrue(ok, nama)
            self.assertIn(nama, [p.nickname for p in self.app.matched_players], nama)

    def test_room_ditolak_bila_selisih_lebih_dari_satu(self):
        self.app.handle_login("Putri")
        self.assertFalse(self.app.handle_add_friend("Nabil")[0])
        self.assertTrue(self.app.handle_add_friend("Reandra")[0])
        self.assertTrue(self.app.handle_add_friend("Diana")[0])
        self.assertFalse(self.app.handle_add_friend("Charlie")[0])   # Bronze vs Gold

    def test_room_dengan_selisih_rank_tidak_sah_diberi_pesan_jelas(self):
        self.app.handle_login("Putri")
        self.app.handle_add_friend("Reandra")                         # Silver + Silver: sah
        self.app.room.members[0].rank_system.tier = RankTier.BRONZE   # simulasi rank berubah setelah match
        self.app.room.members[1].rank_system.tier = RankTier.GOLD     # Bronze vs Gold: selisih 2
        ok, pesan = self.cari()
        self.assertFalse(ok)
        self.assertIn("lebih dari 1 tier", pesan)
        self.assertIsNone(self.app.active_match)

    def test_siklus_penuh_menyimpan_rank_role_dan_log(self):
        self.app.handle_login("Putri")
        self.app.handle_add_friend("Reandra")
        ok, _ = self.cari()
        self.assertTrue(ok)
        with contextlib.redirect_stdout(io.StringIO()):
            self.app.frames["match"]._skip_to_end()
        with open(storage.PEMAIN_JSON, encoding="utf-8") as f:
            d = json.load(f)
        byn = {p["nickname"]: p for p in [d["host"]] + d["pemain"]}
        peserta = [p.nickname for p in self.app.matched_players]
        for nama in peserta:
            self.assertEqual(len(byn[nama]["riwayat_role"]), 1, nama)
        self.assertEqual(sum(byn[n]["riwayat_role"] == ["H"] for n in peserta), 1)   # tepat 1 hunter
        self.assertTrue(os.path.exists(storage.ROLE_TXT))
        self.assertTrue(os.path.exists(storage.RIWAYAT_CSV))


if __name__ == "__main__":
    unittest.main(verbosity=2)
