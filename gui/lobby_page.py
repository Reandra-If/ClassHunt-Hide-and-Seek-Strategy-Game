import customtkinter as ctk
from models.enums import RankTier
from models.matching_models import HUNTER_WINDOW, MAX_HUNTER, Room

RULE_TEXT = "Aturan Room: selisih rank terendah ke tertinggi maksimal ±1 tier."
RULE_COLOR = ("gray35", "gray70")
WARN_TEXT = "Peringatan: selisih rank anggota room lebih dari 1 tier. Keluarkan anggota agar bisa cari match."
WARN_COLOR = "#E74C3C"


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
        on_logout,
        on_open_shop,
    ):
        super().__init__(master, fg_color="transparent")
        self.get_state = get_state
        self.on_add_friend = on_add_friend
        self.on_remove_friend = on_remove_friend
        self.on_start_search = on_start_search
        self.on_logout = on_logout

        self._option_to_nickname: dict[str, str] = {}
        self.slot_labels: list[ctk.CTkLabel] = []
        self.kick_buttons: list[ctk.CTkButton] = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        top_bar = ctk.CTkFrame(self, corner_radius=12)
        top_bar.grid(row=0, column=0, padx=20, pady=(18, 10), sticky="ew")
        top_bar.grid_columnconfigure(0, weight=1)

        self.profile_title = ctk.CTkLabel(
            top_bar,
            text="Pemain: -",
            font=ctk.CTkFont(size=18, weight="bold"),
            anchor="w",
        )
        self.profile_title.grid(row=0, column=0, padx=16, pady=(12, 2), sticky="w")

        self.profile_detail = ctk.CTkLabel(
            top_bar,
            text="Rank: - | Riwayat Hunter: 0/3",
            font=ctk.CTkFont(size=13),
            text_color=("gray30", "gray75"),
            anchor="w",
        )
        self.profile_detail.grid(row=1, column=0, padx=16, pady=(0, 12), sticky="w")

        logout_btn = ctk.CTkButton(
            top_bar,
            text="Logout",
            width=96,
            height=32,
            fg_color=("gray75", "gray30"),
            hover_color=("gray65", "gray40"),
            text_color=("gray10", "gray95"),
            command=self.on_logout,
        )
        logout_btn.grid(row=0, column=2, rowspan=2, padx=(6, 16), pady=12)
        ctk.CTkButton(top_bar, text="Toko Item", command=on_open_shop, width=104).grid(
            row=0, column=1, rowspan=2, padx=6, pady=12,
        )

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, padx=20, pady=6, sticky="nsew")
        content.grid_columnconfigure(0, weight=3)
        content.grid_columnconfigure(1, weight=2)
        content.grid_rowconfigure(0, weight=1)

        room_panel = ctk.CTkFrame(content, corner_radius=12)
        room_panel.grid(row=0, column=0, padx=(0, 10), pady=0, sticky="nsew")
        room_panel.grid_columnconfigure(0, weight=1)

        self.room_header = ctk.CTkLabel(
            room_panel,
            text="Room Party (1/6 Pemain)",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        )
        self.room_header.grid(row=0, column=0, columnspan=2, padx=16, pady=(14, 4), sticky="w")

        self.room_rule_label = ctk.CTkLabel(
            room_panel,
            text=RULE_TEXT,
            font=ctk.CTkFont(size=12),
            text_color=RULE_COLOR,
            anchor="w",
        )
        self.room_rule_label.grid(row=1, column=0, columnspan=2, padx=16, pady=(0, 10), sticky="w")

        for idx in range(Room.MAX_SLOTS):
            slot_box = ctk.CTkFrame(room_panel, corner_radius=8, height=40)
            slot_box.grid(row=idx + 2, column=0, columnspan=2, padx=16, pady=4, sticky="ew")
            slot_box.grid_columnconfigure(0, weight=1)

            lbl = ctk.CTkLabel(
                slot_box,
                text=f"Slot {idx + 1}: Kosong",
                font=ctk.CTkFont(size=13),
                anchor="w",
            )
            lbl.grid(row=0, column=0, padx=12, pady=8, sticky="w")
            self.slot_labels.append(lbl)

            if idx > 0:
                btn = ctk.CTkButton(
                    slot_box,
                    text="Keluarkan",
                    width=82,
                    height=26,
                    font=ctk.CTkFont(size=11),
                    fg_color="#C0392B",
                    hover_color="#962D22",
                    command=lambda slot_idx=idx: self._handle_remove(slot_idx),
                )
                btn.grid(row=0, column=1, padx=10, pady=6)
                btn.grid_remove()
                self.kick_buttons.append(btn)
            else:
                self.kick_buttons.append(None)

        side_panel = ctk.CTkFrame(content, corner_radius=12)
        side_panel.grid(row=0, column=1, padx=(10, 0), pady=0, sticky="nsew")
        side_panel.grid_columnconfigure(0, weight=1)

        invite_title = ctk.CTkLabel(
            side_panel,
            text="Undang Teman ke Room",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        )
        invite_title.grid(row=0, column=0, padx=16, pady=(14, 4), sticky="w")

        invite_desc = ctk.CTkLabel(
            side_panel,
            text="Pilih pemain terdaftar untuk mabar. Satu room tidak akan dipecah saat match.",
            font=ctk.CTkFont(size=12),
            text_color=("gray35", "gray70"),
            wraplength=260,
            justify="left",
            anchor="w",
        )
        invite_desc.grid(row=1, column=0, padx=16, pady=(0, 12), sticky="w")

        self.friend_menu = ctk.CTkOptionMenu(
            side_panel,
            values=["(Tidak ada pemain tersedia)"],
            height=36,
        )
        self.friend_menu.grid(row=2, column=0, padx=16, pady=(0, 10), sticky="ew")

        self.add_friend_btn = ctk.CTkButton(
            side_panel,
            text="Tambah ke Room",
            height=36,
            command=self._handle_add_friend,
        )
        self.add_friend_btn.grid(row=3, column=0, padx=16, pady=(0, 10), sticky="ew")

        self.status_label = ctk.CTkLabel(
            side_panel,
            text="",
            font=ctk.CTkFont(size=12),
            wraplength=260,
            justify="left",
            anchor="w",
        )
        self.status_label.grid(row=4, column=0, padx=16, pady=(4, 16), sticky="w")

        self.search_btn = ctk.CTkButton(
            side_panel,
            text="Cari Match (6 Pemain)",
            height=44,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#1F8B4C",
            hover_color="#176B3A",
            command=self._handle_search,
        )
        self.search_btn.grid(row=5, column=0, padx=16, pady=(12, 16), sticky="ew")

        self.session_label = ctk.CTkLabel(side_panel, text="", justify="left", anchor="w")
        self.session_label.grid(row=6, column=0, padx=16, pady=(0, 8), sticky="ew")
        self.items_label = ctk.CTkLabel(side_panel, text="", justify="left", anchor="w", wraplength=320)
        self.items_label.grid(row=7, column=0, padx=16, pady=(0, 16), sticky="ew")

    def on_show(self):
        self.status_label.configure(text="")
        self.refresh()

    def refresh(self):
        state = self.get_state()
        user = state["user"]
        room = state["room"]
        candidates = state["candidates"]

        if not user or not room:
            return

        self.profile_title.configure(text=f"Pemain: {user.nickname}")
        self.profile_detail.configure(
            text=(
                f"{user.rank_system} · {user.rank_system.poin_total()} poin rank · "
                f"{user.koin} koin · {user.xp} XP\n"
                f"{user.total_menang} menang · {user.total_kalah} kalah · "
                f"Hunter {HUNTER_WINDOW} match terakhir {user.hunter_count()}/{MAX_HUNTER}"
            )
        )
        sesi = state["session"]
        maps = [
            f"{i + 1}. {nama}" + (
                " · aktif" if i == sesi.indeks else " · selesai" if i < sesi.indeks else ""
            )
            for i, nama in enumerate(sesi.maps)
        ]
        self.session_label.configure(text="\n".join([f"Session #{sesi.nomor}", *maps]))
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
            self.room_rule_label.configure(text=RULE_TEXT, text_color=RULE_COLOR)
        else:
            self.room_rule_label.configure(text=WARN_TEXT, text_color=WARN_COLOR)

        for idx in range(Room.MAX_SLOTS):
            if idx < len(members):
                m = members[idx]
                role_tag = " [HOST]" if idx == 0 else " [PARTY]"
                self.slot_labels[idx].configure(
                    text=(
                        f"Slot {idx + 1}:{role_tag} {m.nickname} — {m.rank_system} "
                        f"(H: {m.hunter_count()}/{MAX_HUNTER})"
                    )
                )
                if idx > 0 and self.kick_buttons[idx] is not None:
                    self.kick_buttons[idx].grid()
            else:
                self.slot_labels[idx].configure(text=f"Slot {idx + 1}: (Kosong — diisi saat matchmaking)")
                if idx > 0 and self.kick_buttons[idx] is not None:
                    self.kick_buttons[idx].grid_remove()

        self._option_to_nickname.clear()
        if candidates and len(members) < Room.MAX_SLOTS:
            options = []
            for p in candidates:
                status_rank = "Cocok" if room.can_accept(p) else "Selisih >1"
                label = f"{p.nickname} — {p.rank_system} [{status_rank}]"
                self._option_to_nickname[label] = p.nickname
                options.append(label)
            self.friend_menu.configure(values=options, state="normal")
            self.friend_menu.set(options[0])
            self.add_friend_btn.configure(state="normal")
        else:
            empty_label = "(Room sudah penuh)" if len(members) >= Room.MAX_SLOTS else "(Tidak ada pemain lain)"
            self.friend_menu.configure(values=[empty_label], state="disabled")
            self.friend_menu.set(empty_label)
            self.add_friend_btn.configure(state="disabled")

    def _handle_add_friend(self):
        selected_label = self.friend_menu.get()
        nickname = self._option_to_nickname.get(selected_label)
        if not nickname:
            return
        ok, message = self.on_add_friend(nickname)
        color = "#2ECC71" if ok else "#E74C3C"
        self.status_label.configure(text=message, text_color=color)
        self.refresh()

    def _handle_remove(self, slot_idx: int):
        state = self.get_state()
        room = state["room"]
        if room and 0 < slot_idx < len(room.members):
            target = room.members[slot_idx]
            self.on_remove_friend(target.nickname)
            self.status_label.configure(
                text=f"{target.nickname} dikeluarkan dari room.",
                text_color=("gray35", "gray70"),
            )
            self.refresh()

    def _handle_search(self):
        ok, message = self.on_start_search()
        if not ok:
            self.status_label.configure(text=message, text_color="#E74C3C")
