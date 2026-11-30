import customtkinter as ctk

from models.matching_models import MAX_HUNTER, Room, RoomPlayer
from services.item_service import beri_hadiah_koin
from services.matchmaker import Matchmaker
from services.storage import (
    add_history,
    load_players,
    save_all_players,
    write_item_log,
    write_log,
    write_role_log,
)
from gui.login_page import LoginPage
from gui.lobby_page import LobbyPage
from gui.match_page import MatchPage


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.title("Hide and Seek — Prototype Bagian 1 (Login, Room & Match)")
        self.geometry("860x620")
        self.minsize(740, 540)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        host, others = load_players()
        self.default_host_nickname: str = host.nickname
        self.all_players: list[RoomPlayer] = [host] + others

        self.current_user: RoomPlayer | None = None
        self.room: Room | None = None
        self.matchmaker: Matchmaker | None = None
        self.active_match = None
        self.matched_players: list[RoomPlayer] = []
        self.role_logs: list[str] = []
        self.rank_before_str: str = ""

        self.frames: dict[str, ctk.CTkFrame] = {}
        self.frames["login"] = LoginPage(
            self,
            on_login=self.handle_login,
            get_sample_nicknames=self.get_sample_nicknames,
        )
        self.frames["lobby"] = LobbyPage(
            self,
            get_state=self.get_lobby_state,
            on_add_friend=self.handle_add_friend,
            on_remove_friend=self.handle_remove_friend,
            on_start_search=self.handle_start_search,
            on_logout=self.handle_logout,
        )
        self.frames["match"] = MatchPage(
            self,
            get_match_context=self.get_match_context,
            on_match_finished=self.handle_match_finished,
            on_back_to_lobby=lambda: self.show_frame("lobby"),
        )

        for frame in self.frames.values():
            frame.grid(row=0, column=0, sticky="nsew")
            frame.grid_remove()

        self.show_frame("login")

    def show_frame(self, name: str):
        for frame in self.frames.values():
            frame.grid_remove()
        target = self.frames[name]
        target.grid()
        if hasattr(target, "on_show"):
            target.on_show()

    def get_sample_nicknames(self) -> list[str]:
        return [p.nickname for p in self.all_players]

    def handle_login(self, nickname: str) -> tuple[bool, str]:
        cleaned = nickname.strip()
        if not cleaned:
            return False, "Nickname tidak boleh kosong."

        found = None
        for p in self.all_players:
            if p.nickname.lower() == cleaned.lower():
                found = p
                break

        if found is None:
            return False, f"Nickname '{cleaned}' tidak terdaftar di pemain.json."

        self.current_user = found
        self.room = Room(host=found)
        self.show_frame("lobby")
        return True, "Berhasil masuk."

    def handle_logout(self):
        self.current_user = None
        self.room = None
        self.active_match = None
        self.show_frame("login")

    def get_lobby_state(self) -> dict:
        if not self.current_user or not self.room:
            return {"user": None, "room": None, "candidates": []}
        in_room = {m.nickname.lower() for m in self.room.members}
        candidates = [p for p in self.all_players if p.nickname.lower() not in in_room]
        return {
            "user": self.current_user,
            "room": self.room,
            "candidates": candidates,
        }

    def handle_add_friend(self, nickname: str) -> tuple[bool, str]:
        if not self.room:
            return False, "Room belum tersedia."
        target = next((p for p in self.all_players if p.nickname.lower() == nickname.lower()), None)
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
            if m.nickname.lower() == nickname.lower():
                self.room.remove_member(m)
                break

    def handle_start_search(self) -> tuple[bool, str]:
        if not self.current_user or not self.room:
            return False, "Silakan login terlebih dahulu."

        if not self.room.is_rank_valid():
            return (
                False,
                "Selisih rank anggota room sekarang lebih dari 1 tier (rank berubah setelah match). "
                "Keluarkan anggota yang rank-nya terlalu jauh, lalu coba lagi.",
            )

        mm = Matchmaker()
        mm.start_matching(self.room)

        in_room = {m.nickname.lower() for m in self.room.members}
        for p in self.all_players:
            if p.nickname.lower() not in in_room:
                mm.start_matching(Room(host=p))

        match_page: MatchPage = self.frames["match"]
        # must_include: hanya cari kombinasi yang memuat room pemain ini, supaya dia pasti ikut match.
        match = mm.process_queue(verbose=True, on_log=match_page.append_log, must_include=self.room)
        if match is None or self.current_user not in mm.last_matched_players:
            return (
                False,
                "Belum ada kombinasi 6 pemain yang memuat room kamu dengan selisih rank ±1 tier. "
                "Coba ubah anggota party, atau tunggu lebih banyak pemain di rentang rank yang sama.",
            )

        self.matchmaker = mm
        self.active_match = match
        self.matched_players = mm.last_matched_players
        self.role_logs = mm.last_role_logs
        self.rank_before_str = str(self.current_user.rank_system)

        self.show_frame("match")
        return True, "Match ditemukan!"

    def get_match_context(self) -> dict:
        return {
            "match": self.active_match,
            "user": self.current_user,
        }

    def handle_match_finished(self, match) -> str:
        winner = match.winner
        for p in self.matched_players:
            adalah_hunter = p.nickname == match.hunter.name
            menang = (winner == "HUNTER") if adalah_hunter else (winner == "SURVIVOR")
            if menang:
                p.rank_system.add_win()
            else:
                p.rank_system.add_loss()
            p.record_role("H" if adalah_hunter else "S")
        koin_didapat = beri_hadiah_koin(match, self.matched_players)

        save_all_players(self.all_players, default_host_nickname=self.default_host_nickname)
        write_log(match.logs)
        write_item_log(match.logs)
        write_role_log(self.role_logs)
        add_history(match)

        user = self.current_user
        role_user = "Hunter" if user.nickname == match.hunter.name else "Survivor"
        return (
            f"PEMENANG: {winner}!  |  Peran kamu ({role_user}): "
            f"{self.rank_before_str} → {user.rank_system}  |  "
            f"Hunter 10 match: {user.hunter_count()}/{MAX_HUNTER}  |  "
            f"Koin +{koin_didapat[user.nickname]} (total {user.koin})  (tersimpan ke data/)"
        )