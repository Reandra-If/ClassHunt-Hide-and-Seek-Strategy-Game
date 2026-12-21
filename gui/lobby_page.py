import tkinter as tk

import customtkinter as ctk

from gui import tema
from gui.auth_dialogs import WidgetCariUndang
from gui.gambar import muat_gambar
from gui.pesan import tampilkan_pesan
from gui.peta_mini import PratinjauSesi
from models.enums import RankTier
from models.matching_models import HUNTER_WINDOW, MAX_HUNTER, Room

RULE_TEXT = "Aturan Room: selisih rank terendah ke tertinggi maksimal ±1 tier."
WARN_TEXT = "Peringatan: selisih rank anggota room lebih dari 1 tier. Keluarkan anggota agar bisa cari match."


def _tier_range_text(room) -> str:
    low = RankTier(room.lowest_rank_level).name
    high = RankTier(room.highest_rank_level).name
    return low if low == high else f"{low}–{high}"


class LobbyPage(ctk.CTkFrame):
    def __init__(
        self,
        master,
        get_state,
        on_add_friend,
        on_remove_friend,
        on_start_search,
        on_open_shop,
        on_open_pengaturan=None,
        on_open_riwayat=None,
        musik=None,
        auth_service=None,
    ):
        super().__init__(master, fg_color="transparent")
        self.get_state = get_state
        self.on_add_friend = on_add_friend
        self.on_remove_friend = on_remove_friend
        self.on_start_search = on_start_search
        self.auth = auth_service
        self.musik = musik
        self.on_open_pengaturan = on_open_pengaturan
        self.on_open_riwayat = on_open_riwayat

        self._potret = {
            (peran, ukuran): muat_gambar(self, peran, 192 // ukuran)
            for peran in ("survivor", "hunter")
            for ukuran in (32, 48)
        }
        self._potret_kosong = tk.PhotoImage(master=self, width=32, height=32)
        self.slot_labels: list[ctk.CTkLabel] = []
        self.slot_avas: list[tk.Label] = []
        self.slot_badges: list[ctk.CTkLabel] = []
        self.kick_buttons: list[ctk.CTkButton | None] = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ---------- bar atas: profil + aksi ----------
        top_bar = ctk.CTkFrame(self, corner_radius=16, border_width=1,
                               border_color=tema.BORDER_SOFT)
        top_bar.grid(row=0, column=0, padx=20, pady=(18, 10), sticky="ew")
        top_bar.grid_columnconfigure(1, weight=1)

        # kartu profil: bisa ditekan untuk melihat riwayat session
        self.profil = ctk.CTkFrame(top_bar, fg_color="transparent", corner_radius=12)
        self.profil.grid(row=0, column=0, columnspan=2, rowspan=2, padx=(6, 0), pady=6, sticky="w")

        self.profile_ava = tk.Label(self.profil, bd=0, bg=tema.PANEL_DEEP, highlightthickness=1)
        self.profile_ava.grid(row=0, column=0, rowspan=2, padx=(8, 10), pady=6)

        baris_judul = ctk.CTkFrame(self.profil, fg_color="transparent")
        baris_judul.grid(row=0, column=1, padx=(0, 10), pady=(6, 1), sticky="w")
        self.profile_title = ctk.CTkLabel(
            baris_judul, text="Pemain: -", font=ctk.CTkFont(size=17, weight="bold"),
            text_color=tema.BRIGHT, anchor="w",
        )
        self.profile_title.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(baris_judul, text="Riwayat session ›", text_color=tema.ACCENT,
                     font=ctk.CTkFont(size=11, weight="bold")).grid(row=0, column=1, padx=(12, 0), sticky="w")

        self.profile_detail = ctk.CTkLabel(
            self.profil, text="Rank: - | Riwayat Hunter: 0/3",
            font=ctk.CTkFont(size=12), text_color=tema.MUTED, anchor="w", justify="left",
        )
        self.profile_detail.grid(row=1, column=1, padx=(0, 10), pady=(0, 6), sticky="w")
        self._aktifkan_klik_profil()
        top_bar.grid_columnconfigure(1, weight=1)

        self.profile_badge = ctk.CTkLabel(
            top_bar, text="-", corner_radius=10, padx=10, pady=2,
            font=ctk.CTkFont(size=11, weight="bold"),
        )
        self.profile_badge.grid(row=0, column=2, rowspan=2, padx=6, pady=12)

        ctk.CTkButton(
            top_bar, text="Toko Item", width=110, height=36,
            font=ctk.CTkFont(size=13, weight="bold"), command=on_open_shop,
        ).grid(row=0, column=3, rowspan=2, padx=6, pady=12)
        self.tombol_pengaturan = ctk.CTkButton(
            top_bar, text="⚙  Pengaturan", width=130, height=36, corner_radius=18,
            fg_color="transparent", border_width=1, border_color=tema.BORDER,
            text_color=tema.TEXT, hover_color=tema.HOVER_PANEL,
            font=ctk.CTkFont(size=13, weight="bold"), command=lambda: self.on_open_pengaturan(),
        )
        self.tombol_pengaturan.grid(row=0, column=4, rowspan=2, padx=(6, 14), pady=12)

        # ---------- konten dua kolom ----------
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, padx=20, pady=6, sticky="nsew")
        content.grid_columnconfigure(0, weight=3)
        content.grid_columnconfigure(1, weight=2)
        content.grid_rowconfigure(0, weight=1)

        # ----- kiri: room party -----
        room_panel = ctk.CTkFrame(content, corner_radius=16, border_width=1,
                                  border_color=tema.BORDER_SOFT)
        room_panel.grid(row=0, column=0, padx=(0, 10), pady=0, sticky="nsew")
        room_panel.grid_columnconfigure(0, weight=1)

        self.room_header = ctk.CTkLabel(
            room_panel, text="Room Party (1/6 Pemain)",
            font=ctk.CTkFont(size=16, weight="bold"), text_color=tema.BRIGHT, anchor="w",
        )
        self.room_header.grid(row=0, column=0, padx=16, pady=(14, 2), sticky="w")

        self.room_rule_label = ctk.CTkLabel(
            room_panel, text=RULE_TEXT, font=ctk.CTkFont(size=12),
            text_color=tema.MUTED, anchor="w",
        )
        self.room_rule_label.grid(row=1, column=0, padx=16, pady=(0, 10), sticky="w")

        for idx in range(Room.MAX_SLOTS):
            slot_box = ctk.CTkFrame(room_panel, corner_radius=12, height=52,
                                    fg_color=tema.PANEL_DEEP,
                                    border_width=1, border_color=tema.BORDER_SOFT)
            slot_box.grid(row=idx + 2, column=0, padx=16, pady=4, sticky="ew")
            slot_box.grid_columnconfigure(1, weight=1)

            ava = tk.Label(slot_box, image=self._potret_kosong, bd=0, bg=tema.PANEL_DEEP,
                           highlightthickness=1, highlightbackground=tema.BORDER_SOFT)
            ava.grid(row=0, column=0, padx=(10, 8), pady=8)
            self.slot_avas.append(ava)

            lbl = ctk.CTkLabel(
                slot_box, text=f"Slot {idx + 1}: Kosong", font=ctk.CTkFont(size=13),
                text_color=tema.TEXT, anchor="w",
            )
            lbl.grid(row=0, column=1, pady=8, sticky="w")
            self.slot_labels.append(lbl)

            badge = ctk.CTkLabel(slot_box, text="", corner_radius=9, padx=8, pady=1,
                                 font=ctk.CTkFont(size=10, weight="bold"))
            badge.grid(row=0, column=2, padx=4, pady=10)
            self.slot_badges.append(badge)

            if idx > 0:
                btn = ctk.CTkButton(
                    slot_box, text="Keluarkan", width=84, height=28, corner_radius=14,
                    font=ctk.CTkFont(size=11, weight="bold"),
                    fg_color="#5A2830", hover_color="#7A323C", text_color=tema.DANGER,
                    command=lambda slot_idx=idx: self._handle_remove(slot_idx),
                )
                btn.grid(row=0, column=3, padx=(4, 10), pady=6)
                btn.grid_remove()
                self.kick_buttons.append(btn)
            else:
                self.kick_buttons.append(None)

        # ----- kanan: undangan + cari match -----
        side_panel = ctk.CTkFrame(content, corner_radius=16, border_width=1,
                                  border_color=tema.BORDER_SOFT)
        side_panel.grid(row=0, column=1, padx=(10, 0), pady=0, sticky="nsew")
        side_panel.grid_columnconfigure(0, weight=1)

        invite_title = ctk.CTkLabel(
            side_panel, text="Undang Teman ke Room",
            font=ctk.CTkFont(size=16, weight="bold"), text_color=tema.BRIGHT, anchor="w",
        )
        invite_title.grid(row=0, column=0, padx=16, pady=(14, 2), sticky="w")

        invite_desc = ctk.CTkLabel(
            side_panel,
            text="Ketik username teman persis (huruf besar/kecil dibedakan). Satu room tidak akan dipecah saat match.",
            font=ctk.CTkFont(size=12), text_color=tema.MUTED, wraplength=280,
            justify="left", anchor="w",
        )
        invite_desc.grid(row=1, column=0, padx=16, pady=(0, 12), sticky="w")

        self.cari_undang = WidgetCariUndang(side_panel, self.auth, self._undang)
        self.cari_undang.grid(row=2, column=0, padx=16, pady=(0, 10), sticky="ew")

        self.status_label = ctk.CTkLabel(
            side_panel, text="", font=ctk.CTkFont(size=12), wraplength=280,
            justify="left", anchor="w",
        )
        self.status_label.grid(row=4, column=0, padx=16, pady=(4, 6), sticky="w")

        self.search_btn = ctk.CTkButton(
            side_panel, text="Cari Match (6 Pemain)", height=48, corner_radius=24,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color=tema.WHITE, text_color=tema.ON_WHITE, hover_color="#DCE8FF",
            command=self._handle_search,
        )
        self.search_btn.grid(row=5, column=0, padx=16, pady=(10, 14), sticky="ew")

        self.session_label = ctk.CTkLabel(side_panel, text="", justify="left", anchor="w",
                                          text_color=tema.warna_tier("GOLD")[0],
                                          font=ctk.CTkFont(size=16, weight="bold"))
        self.session_label.grid(row=6, column=0, padx=16, pady=(0, 8), sticky="ew")
        self.pratinjau = PratinjauSesi(side_panel)
        self.pratinjau.grid(row=7, column=0, padx=16, sticky="ew")
        self.items_label = ctk.CTkLabel(side_panel, text="", justify="left", anchor="w",
                                        wraplength=320, text_color=tema.MUTED,
                                        font=ctk.CTkFont(size=12))
        self.items_label.grid(row=8, column=0, padx=16, pady=(4, 12), sticky="ew")

    # ---------- siklus halaman ----------
    def on_show(self):
        tampilkan_pesan(self.status_label, "")
        self.cari_undang.entry_username.delete(0, "end")
        tampilkan_pesan(self.cari_undang.lbl_status, "")
        self.refresh()

    def refresh(self):
        state = self.get_state()
        user = state["user"]
        room = state["room"]

        if not user or not room:
            return

        fg, bg = tema.warna_tier(user.rank_system.tier.name)
        self._tampilkan_avatar(self.profile_ava, user, 48)
        self.profile_title.configure(text=f"Pemain: {user.nickname}")
        self.profile_badge.configure(text=user.rank_system.tier.name, text_color=fg, fg_color=bg)
        self.profile_detail.configure(
            text=(
                f"{user.rank_system} · {user.rank_system.poin_total()} poin rank · "
                f"{user.koin} koin · {user.xp} XP\n"
                f"{user.total_menang} menang · {user.total_kalah} kalah · "
                f"Hunter {HUNTER_WINDOW} match terakhir {user.hunter_count()}/{MAX_HUNTER}"
            )
        )
        sesi = state["session"]
        self.session_label.configure(text=f"Session #{sesi.nomor}")
        self.pratinjau.tampilkan(sesi.maps, sesi.indeks)
        inventaris = ", ".join(f"{nama} (Lv. {level})" for nama, level in user.inventaris.items())
        self.items_label.configure(text=f"Item dimiliki\n{inventaris or 'Belum ada'}")
        self.search_btn.configure(text="Lanjutkan Session" if sesi.indeks else "Cari Match (6 Pemain)")

        members = room.members
        self.room_header.configure(
            text=(
                f"Room #{room.room_id} ({len(members)}/{Room.MAX_SLOTS} Pemain)  •  "
                f"Rentang Tier: {_tier_range_text(room)}"
            )
        )
        if room.is_rank_valid():
            tampilkan_pesan(self.room_rule_label, RULE_TEXT, "info")
        else:
            tampilkan_pesan(self.room_rule_label, WARN_TEXT)

        for idx in range(Room.MAX_SLOTS):
            if idx < len(members):
                m = members[idx]
                fg_m, bg_m = tema.warna_tier(m.rank_system.tier.name)
                role_tag = " [HOST]" if idx == 0 else " [PARTY]"
                self._tampilkan_avatar(self.slot_avas[idx], m)
                self.slot_labels[idx].configure(
                    text=f"Slot {idx + 1}:{role_tag} {m.nickname} — "
                         f"({m.rank_system.stars}/10 poin · H: {m.hunter_count()}/{MAX_HUNTER})",
                    text_color=tema.TEXT,
                )
                self.slot_badges[idx].configure(
                    text=m.rank_system.tier.name, text_color=fg_m, fg_color=bg_m,
                )
                if idx > 0 and self.kick_buttons[idx] is not None:
                    self.kick_buttons[idx].grid()
            else:
                self._tampilkan_avatar(self.slot_avas[idx], None)
                self.slot_labels[idx].configure(
                    text=f"Slot {idx + 1}: (Kosong — diisi saat matchmaking)",
                    text_color=tema.FAINT,
                )
                self.slot_badges[idx].configure(text="", fg_color="transparent")
                if idx > 0 and self.kick_buttons[idx] is not None:
                    self.kick_buttons[idx].grid_remove()

    def _tampilkan_avatar(self, widget, pemain, ukuran=32):
        if pemain is None:
            widget.configure(image=self._potret_kosong, highlightbackground=tema.BORDER_SOFT)
            return
        peran = "hunter" if pemain.recent_roles[-1:] == ["H"] else "survivor"
        warna = tema.DANGER if peran == "hunter" else tema.ACCENT
        widget.configure(image=self._potret[peran, ukuran], highlightbackground=warna)

    # ---------- aksi ----------
    def _undang(self, username: str) -> tuple[bool, str]:
        hasil = self.on_add_friend(username)
        self.refresh()
        return hasil

    def _aktifkan_klik_profil(self):
        def sorot(nyala):
            self.profil.configure(fg_color=tema.HOVER_PANEL if nyala else "transparent")

        def keluar(_e=None):
            # Leave juga terpicu saat pindah antar anak kartu; cek dulu pointer masih di dalam atau tidak
            lokasi = self.winfo_containing(*self.winfo_pointerxy())
            while lokasi is not None and lokasi is not self.profil:
                lokasi = getattr(lokasi, "master", None)
            if lokasi is None:
                sorot(False)

        def pasang(widget):
            try:
                widget.configure(cursor="hand2")
            except (ValueError, tk.TclError):
                pass
            widget.bind("<Enter>", lambda _e: sorot(True), add="+")
            widget.bind("<Leave>", keluar, add="+")
            widget.bind("<ButtonRelease-1>", lambda _e: self._buka_riwayat_session(), add="+")
            if isinstance(widget, ctk.CTkFrame):  # label CTk meneruskan bind ke bagian dalamnya sendiri
                for anak in widget.winfo_children():
                    pasang(anak)

        pasang(self.profil)

    def _buka_riwayat_session(self):
        if self.on_open_riwayat is not None:
            self.on_open_riwayat()

    def _handle_remove(self, slot_idx: int):
        state = self.get_state()
        room = state["room"]
        if room and 0 < slot_idx < len(room.members):
            target = room.members[slot_idx]
            self.on_remove_friend(target.nickname)
            tampilkan_pesan(self.status_label, f"{target.nickname} dikeluarkan dari room.", "info")
            self.refresh()

    def _handle_search(self):
        ok, message = self.on_start_search()
        if not ok:
            tampilkan_pesan(self.status_label, message)
