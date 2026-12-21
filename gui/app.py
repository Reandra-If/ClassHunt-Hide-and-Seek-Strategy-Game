import os
import random
import sys

import customtkinter as ctk

from models.matching_models import MAX_HUNTER, Room, RoomPlayer
from models.map_models import KatalogMap
from services.audio import PengelolaMusik
from services.akun import buat_auth_service
from services.auth_service import AuthError
from services.matchmaker import Matchmaker
from services.matchmaker_optimizer import saring_kandidat_matchmaker
from services.session_manager import SessionManager, proses_hasil_match
from services.storage import load_players, save_all_players
from services.toko import beli_item, upgrade_item
from gui import tema
from gui.login_page import LoginPage
from gui.lobby_page import LobbyPage
from gui.match_page import MatchPage
from gui.pengaturan import PengaturanPage
from gui.popup_antrean import PopupAntrean
from gui.riwayat_session import RiwayatSessionPage
from gui.suara_tombol import pasang_suara_tombol
from gui.toko_page import TokoPage


# lagu yang diputar di tiap halaman
MUSIK_HALAMAN = {"login": "login", "lobby": "lobby", "toko": "lobby", "pengaturan": "lobby", "riwayat": "lobby",
                 "match": "game"}


class App(ctk.CTk):
    def __init__(self, musik=None):
        super().__init__()
        self.musik = musik if musik is not None else PengelolaMusik()
        if "pygame" in getattr(self.musik.pemutar, "alasan", ""):
            print(f"[musik] {self.musik.pemutar.alasan}", file=sys.stderr)
        # setup ala tutorial CustomTkinter: mode tampilan + tema kustom + font tersedia
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme(os.path.join(os.path.dirname(__file__), "tema_classhunt.json"))
        tema.pastikan_familia(self)

        self.title("ClassHunt — Hide and Seek")
        self.geometry("1120x760")
        self.minsize(980, 660)
        self.configure(fg_color=tema.BG)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        host, others = load_players()
        self.default_host_nickname: str = host.nickname
        self.all_players: list[RoomPlayer] = [host] + others

        self.auth = buat_auth_service(self.all_players, self.default_host_nickname)

        self.current_user: RoomPlayer | None = None
        self.room: Room | None = None
        self.matchmaker: Matchmaker | None = None
        self.active_match = None
        self.matched_players: list[RoomPlayer] = []
        self.role_logs: list[str] = []
        self.match_session_label = ""
        self._ringkasan_match = None
        self.current_page = None

        self.frames: dict[str, ctk.CTkFrame] = {}
        self.frames["login"] = LoginPage(
            self,
            on_login=self.handle_login,
            get_akun=lambda: self.all_players,
            on_enter_lobby=lambda: self.show_frame("lobby"),
            auth_service=self.auth,
            musik=self.musik,
        )
        self.frames["lobby"] = LobbyPage(
            self,
            get_state=self.get_lobby_state,
            on_add_friend=self.handle_add_friend,
            on_remove_friend=self.handle_remove_friend,
            on_start_search=lambda: self.handle_start_search(animasi=True),
            on_open_shop=lambda: self.show_frame("toko"),
            on_open_pengaturan=lambda: self.show_frame("pengaturan"),
            on_open_riwayat=lambda: self.show_frame("riwayat"),
            musik=self.musik,
            auth_service=self.auth,
        )
        self.frames["match"] = MatchPage(
            self,
            get_match_context=self.get_match_context,
            on_match_finished=self.handle_match_finished,
            on_back_to_lobby=lambda: self.show_frame("lobby"),
            on_next_map=lambda: self.handle_next_map(animasi=True),
            musik=self.musik,
        )
        self.frames["toko"] = TokoPage(
            self,
            get_user=lambda: self.current_user,
            on_buy=self.handle_buy_item,
            on_upgrade=self.handle_upgrade_item,
            on_back=lambda: self.show_frame("lobby"),
            musik=self.musik,
        )

        self.frames["pengaturan"] = PengaturanPage(
            self,
            get_user=lambda: self.current_user,
            auth_service=self.auth,
            musik=self.musik,
            on_ganti_username=self.handle_ganti_username,
            on_logout=self.handle_logout,
            on_back=lambda: self.show_frame("lobby"),
        )
        self.frames["riwayat"] = RiwayatSessionPage(
            self,
            get_user=lambda: self.current_user,
            on_back=lambda: self.show_frame("lobby"),
        )

        for frame in self.frames.values():
            frame.grid(row=0, column=0, sticky="nsew")
            frame.grid_remove()

        self.popup_antrean = PopupAntrean(self)

        self.bind("<KeyPress>", self.handle_key_press)
        pasang_suara_tombol(self, self.musik)
        self.show_frame("login")

    def show_frame(self, name: str):
        target = self.frames[name]
        if self.current_page != name:
            for frame in self.frames.values():
                if frame is not target and hasattr(frame, "on_hide"):
                    frame.on_hide()
        self.current_page = name
        for frame in self.frames.values():
            frame.grid_remove()
        target.grid()
        if hasattr(target, "on_show"):
            target.on_show()
        self.musik.putar(MUSIK_HALAMAN.get(name))

    def destroy(self):
        self.popup_antrean.batalkan()
        self.musik.tutup()
        super().destroy()

    def get_akun(self) -> list:
        """Semua pemain terdaftar (RoomPlayer) — dipakai halaman login untuk chips akun."""
        return list(self.all_players)

    def handle_login(self, nickname: str, password: str) -> tuple[bool, str]:
        try:
            akun = self.auth.login(nickname, password)
        except AuthError as e:
            return False, str(e)
        except OSError as e:
            return False, f"Gagal menyimpan ke pemain.json: {e}"

        found = next(p for p in self.all_players if p.nickname == akun["nickname"])
        self.current_user = found
        self.room = Room(host=found)
        self.active_match = None
        # halaman login yang memicu perpindahan (animasi dulu, baru masuk lobby)
        return True, "Berhasil masuk."

    def handle_logout(self):
        self.current_user = None
        self.room = None
        self.active_match = None
        self.show_frame("login")

    def handle_ganti_username(self, username_baru: str) -> tuple[bool, str]:
        user = self.current_user
        if user is None:
            return False, "Silakan login terlebih dahulu."
        lama = user.nickname
        try:
            baru = self.auth.validasi_username_baru(lama, username_baru)
        except AuthError as e:
            return False, str(e)
        host_lama = self.default_host_nickname
        user.nickname = baru
        if host_lama == lama:
            self.default_host_nickname = baru
        try:
            self._simpan_pemain()
        except OSError as e:
            user.nickname, self.default_host_nickname = lama, host_lama
            return False, f"Gagal menyimpan username: {e}"
        return True, f"Username berhasil diganti menjadi {baru}."

    def get_lobby_state(self) -> dict:
        if not self.current_user or not self.room:
            return {"user": None, "room": None, "candidates": []}
        in_room = {m.nickname for m in self.room.members}
        candidates = [p for p in self.all_players if p.nickname not in in_room]
        return {
            "user": self.current_user,
            "room": self.room,
            "candidates": candidates,
            "session": SessionManager.rencana(self.current_user),
        }

    def handle_add_friend(self, nickname: str) -> tuple[bool, str]:
        if not self.room:
            return False, "Room belum tersedia."
        target = next((p for p in self.all_players if p.nickname == nickname), None)
        if target is None:
            return False, f"Pemain '{nickname}' tidak ditemukan."
        if len(self.room.members) >= Room.MAX_SLOTS:
            return False, "Room sudah penuh (6/6 pemain)."
        if not self.room.can_accept(target):
            return (
                False,
                f"Gagal: {target.nickname} ({target.rank_system.tier.name}) membuat selisih rank "
                f"room melebihi ±1 tier.",
            )
        self.room.add_member(target)
        return True, f"{target.nickname} ({target.rank_system}) bergabung ke room."

    def handle_remove_friend(self, nickname: str):
        if not self.room:
            return
        for m in list(self.room.members[1:]):
            if m.nickname == nickname:
                self.room.remove_member(m)
                break

    def handle_start_search(self, animasi: bool = False) -> tuple[bool, str]:
        if not self.current_user or not self.room:
            return False, "Silakan login terlebih dahulu."
        if self.active_match is not None and self.active_match.winner is None:
            return False, "Pertandingan masih berlangsung."

        if not self.room.is_rank_valid():
            return (
                False,
                "Selisih rank anggota room sekarang lebih dari 1 tier (rank berubah setelah match). "
                "Keluarkan anggota yang rank-nya terlalu jauh, lalu coba lagi.",
            )

        in_room = {m.nickname for m in self.room.members}
        antrean = [self.room] + [Room(host=p) for p in self.all_players if p.nickname not in in_room]
        # pangkas dan acak bot solo agar lawan bervariasi walau akunnya ratusan
        antrean = saring_kandidat_matchmaker(
            antrean, self.room,
            ambil_tiers=lambda r: [m.rank_level - 1 for m in r.members],  # optimizer memakai 0-4
            ambil_jumlah_pemain=lambda r: len(r.members),
            adalah_solo_bot=lambda r: r is not self.room,
            rng=random.Random(),
        )
        mm = Matchmaker()
        for room in antrean:
            mm.start_matching(room)

        match_page: MatchPage = self.frames["match"]
        user = self.current_user
        sesi_lama = user.sesi
        sesi = SessionManager.mulai_atau_lanjut(user)
        match = mm.process_queue(
            verbose=True, on_log=match_page.catat_kejadian, must_include=self.room,
            game_map=KatalogMap.buat(sesi.map_aktif), controlled_name=user.nickname,
            item_user=user.inventaris,
        )
        if match is None or self.current_user not in mm.last_matched_players:
            user.sesi = sesi_lama
            return (
                False,
                "Belum ada kombinasi 6 pemain yang memuat room kamu dengan selisih rank ±1 tier. "
                "Coba ubah anggota party, atau tunggu lebih banyak pemain di rentang rank yang sama.",
            )

        if sesi is not sesi_lama:
            try:
                self._simpan_pemain()
            except OSError as e:
                user.sesi = sesi_lama
                return False, f"Gagal menyimpan session: {e}"

        self.matchmaker = mm
        self.active_match = match
        self.matched_players = mm.last_matched_players
        self.role_logs = mm.last_role_logs
        self.match_session_label = sesi.label
        self._ringkasan_match = None

        if animasi:
            self._tampilkan_antrean()
        else:
            self.show_frame("match")
        return True, "Match ditemukan!"

    def _tampilkan_antrean(self):
        """Peran sengaja tidak ditampilkan; undian hunter baru terlihat di pertandingan."""
        def teks(p):
            kamu = "  ·  kamu" if p is self.current_user else ""
            return f"{p.nickname}  ·  {p.rank_system.tier.name}{kamu}"

        room = self.room.members
        lain = [p for p in self.matched_players if p not in room]
        self.popup_antrean.mulai(
            [teks(p) for p in room], [teks(p) for p in lain],
            on_selesai=lambda: self.show_frame("match"),
        )

    def get_match_context(self) -> dict:
        return {
            "match": self.active_match,
            "user": self.current_user,
            "players": self.matched_players,
            "session_label": self.match_session_label,
        }

    def handle_key_press(self, event):
        match = self.active_match
        if self.current_page != "match" or match is None or match.winner is not None:
            return None
        halaman = self.frames["match"]
        key = event.keysym.upper()
        if key in ("W", "A", "S", "D"):
            halaman.animasikan_tombol(key, match.antre_gerak(key))
            return "break"
        elif key in ("1", "2", "3"):
            hasil = match.gunakan_skill(int(key) - 1)
        elif key in ("Q", "E", "R"):
            hasil = match.gunakan_item("QER".index(key))
        elif key == "M":
            self.musik.klik()
            self.musik.toggle()  # teks tombol Musik ikut berubah lewat pendengar
            return "break"
        else:
            return None
        halaman.animasikan_tombol(key, hasil[0])
        halaman.show_feedback(*hasil)
        return "break"

    def handle_next_map(self, animasi: bool = False) -> tuple[bool, str]:
        if self.current_user is None or self.current_user.sesi is None or self.current_user.sesi.selesai:
            return False, "Session sudah selesai."
        return self.handle_start_search(animasi)

    def _simpan_pemain(self):
        save_all_players(self.all_players, default_host_nickname=self.default_host_nickname)

    def handle_buy_item(self, nama: str) -> tuple[bool, str]:
        return self._transaksi(beli_item, nama)

    def handle_upgrade_item(self, nama: str) -> tuple[bool, str]:
        return self._transaksi(upgrade_item, nama)

    def _transaksi(self, aksi, nama: str) -> tuple[bool, str]:
        user = self.current_user
        if user is None:
            return False, "Silakan login terlebih dahulu."
        if self.active_match is not None and self.active_match.winner is None:
            return False, "Toko tersedia di antara pertandingan."
        saldo, inventaris = user.koin, user.inventaris.copy()
        ok, pesan = aksi(user, nama)
        if ok:
            try:
                self._simpan_pemain()
            except OSError as e:
                user.koin, user.inventaris = saldo, inventaris
                return False, f"Gagal menyimpan transaksi: {e}"
        return ok, pesan

    def handle_match_finished(self, match) -> str:
        if self._ringkasan_match is not None:
            return self._ringkasan_match
        user = self.current_user
        hasil = proses_hasil_match(
            match, self.matched_players, self.all_players, self.default_host_nickname,
            role_logs=self.role_logs, pemain_session=user,
        )
        h = hasil.pemain[user.nickname]
        tier = ""
        if h.tier_akhir != h.tier_awal:
            tier = " · Tier naik!" if h.tier_akhir > h.tier_awal else " · Tier turun"
        baris = [
            f"Pemenang {match.winner} · Kamu {'menang' if h.menang else 'kalah'} sebagai {h.peran}",
            f"{h.rank_awal} → {h.rank_akhir} ({h.perubahan_poin:+} poin){tier}",
            f"+{h.reward.koin} koin · +{h.reward.xp} XP · Hunter 10 match {user.hunter_count()}/{MAX_HUNTER}",
            " · ".join(h.reward.rincian),
        ]
        bonus = hasil.bonus_session
        if bonus is not None:
            sesi = user.sesi
            baris.append(f"Session #{sesi.nomor} selesai · {sesi.kemenangan}/{len(sesi.maps)} kemenangan")
            baris.append(" · ".join(f"{x.nama} ({'menang' if x.menang else 'kalah'})" for x in sesi.hasil))
            baris.append(f"Bonus session +{bonus.koin} koin dan +{bonus.xp} XP · {sesi.rank_awal} → {h.rank_akhir}")
        self._ringkasan_match = "\n".join(baris)
        return self._ringkasan_match