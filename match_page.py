import customtkinter as ctk
from models.enums import State


class MatchPage(ctk.CTkFrame):

    TICK_INTERVAL_MS = 40

    def __init__(self, master, get_match_context, on_match_finished, on_back_to_lobby):
        super().__init__(master, fg_color="transparent")
        self.get_match_context = get_match_context
        self.on_match_finished = on_match_finished
        self.on_back_to_lobby = on_back_to_lobby

        self._after_id = None
        self._finalized = False

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, corner_radius=12)
        header.grid(row=0, column=0, padx=20, pady=(18, 10), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        self.role_banner = ctk.CTkLabel(
            header,
            text="PERAN KAMU: -",
            font=ctk.CTkFont(size=20, weight="bold"),
            anchor="w",
        )
        self.role_banner.grid(row=0, column=0, padx=16, pady=(12, 2), sticky="w")

        self.lineup_label = ctk.CTkLabel(
            header,
            text="Map: - | Hunter: - | Survivors: -",
            font=ctk.CTkFont(size=12),
            text_color=("gray30", "gray75"),
            wraplength=400,
            justify="left",
            anchor="w",
        )
        self.lineup_label.grid(row=1, column=0, padx=16, pady=(0, 12), sticky="w")

        self.timer_label = ctk.CTkLabel(
            header,
            text="Waktu: 000s / 300s",
            font=ctk.CTkFont(size=15, weight="bold"),
            anchor="e",
        )
        self.timer_label.grid(row=0, column=1, padx=16, pady=(12, 2), sticky="e")

        self.skip_btn = ctk.CTkButton(
            header,
            text="Percepat ke Hasil",
            width=140,
            height=28,
            font=ctk.CTkFont(size=12),
            command=self._skip_to_end,
        )
        self.skip_btn.grid(row=1, column=1, padx=16, pady=(0, 12), sticky="e")

        log_frame = ctk.CTkFrame(self, corner_radius=12)
        log_frame.grid(row=1, column=0, padx=20, pady=6, sticky="nsew")
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(1, weight=1)

        log_title = ctk.CTkLabel(
            log_frame,
            text="Log Pertandingan & Keputusan Undian Role",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        )
        log_title.grid(row=0, column=0, padx=14, pady=(10, 4), sticky="w")

        self.log_box = ctk.CTkTextbox(
            log_frame,
            font=ctk.CTkFont(family="Consolas", size=12),
            state="disabled",
            wrap="word",
        )
        self.log_box.grid(row=1, column=0, padx=14, pady=(0, 12), sticky="nsew")

        footer = ctk.CTkFrame(self, corner_radius=12)
        footer.grid(row=2, column=0, padx=20, pady=(6, 18), sticky="ew")
        footer.grid_columnconfigure(0, weight=1)

        self.result_label = ctk.CTkLabel(
            footer,
            text="Pertandingan sedang berlangsung...",
            font=ctk.CTkFont(size=14, weight="bold"),
            wraplength=560,
            justify="left",
            anchor="w",
        )
        self.result_label.grid(row=0, column=0, padx=16, pady=14, sticky="w")

        self.back_btn = ctk.CTkButton(
            footer,
            text="Kembali ke Lobby",
            width=150,
            height=38,
            font=ctk.CTkFont(size=13, weight="bold"),
            state="disabled",
            command=self._handle_back,
        )
        self.back_btn.grid(row=0, column=1, padx=16, pady=14, sticky="e")

    def on_show(self):
        self._cancel_timer()
        self._finalized = False
        self.back_btn.configure(state="disabled")
        self.skip_btn.configure(state="normal")
        self.result_label.configure(
            text="Pertandingan sedang berlangsung...",
            text_color=("gray20", "gray85"),
        )

        ctx = self.get_match_context()
        match = ctx["match"]
        user = ctx["user"]

        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        for existing_line in match.logs:
            self.log_box.insert("end", existing_line + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

        is_hunter = user.nickname == match.hunter.name
        role_text = "HUNTER (Pemburu)" if is_hunter else "SURVIVOR (Penyintas)"
        role_color = "#E74C3C" if is_hunter else "#3498DB"
        self.role_banner.configure(text=f"PERAN KAMU: {role_text}", text_color=role_color)

        surv_names = ", ".join(s.name for s in match.survivors)
        self.lineup_label.configure(
            text=f"Map: {match.map.name}  |  Hunter: {match.hunter.name}  |  Survivors: {surv_names}"
        )
        self._update_status_bar(match)
        self._after_id = self.after(self.TICK_INTERVAL_MS, self._tick_loop)

    def append_log(self, line: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", line + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _update_status_bar(self, match):
        done_gens = sum(1 for g in match.map.generators if g.done)
        total_gens = len(match.map.generators)
        escaped = sum(1 for s in match.survivors if s.state == State.ESCAPED)
        dead = sum(1 for s in match.survivors if s.state == State.DEAD)
        self.timer_label.configure(
            text=(
                f"Waktu: {match.time:03d}s / {match.TIME_LIMIT}s  |  "
                f"Gen: {done_gens}/{total_gens}  |  Kabur: {escaped}  Mati: {dead}"
            )
        )

    def _tick_loop(self):
        self._after_id = None
        ctx = self.get_match_context()
        match = ctx["match"]
        if match is None:
            return

        if match.winner is None:
            match.step()
            self._update_status_bar(match)

        if match.winner is None:
            self._after_id = self.after(self.TICK_INTERVAL_MS, self._tick_loop)
        else:
            self._finish_match()

    def _skip_to_end(self):
        self._cancel_timer()
        ctx = self.get_match_context()
        match = ctx["match"]
        if match is None:
            return
        while match.winner is None:
            match.step()
        self._update_status_bar(match)
        self._finish_match()

    def _finish_match(self):
        if self._finalized:
            return
        self._finalized = True
        self.skip_btn.configure(state="disabled")

        ctx = self.get_match_context()
        match = ctx["match"]
        summary_text = self.on_match_finished(match)
        self.result_label.configure(text=summary_text, text_color="#2ECC71")
        self.back_btn.configure(state="normal")

    def _cancel_timer(self):
        if self._after_id is not None:
            self.after_cancel(self._after_id)
            self._after_id = None

    def _handle_back(self):
        self._cancel_timer()
        self.on_back_to_lobby()