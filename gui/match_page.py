import tkinter as tk
from collections import defaultdict

import customtkinter as ctk

from models.enums import State


class MatchPage(ctk.CTkFrame):
    TICK_INTERVAL_MS = 1000
    WARNA_LANTAI = "#253344"
    WARNA_GRID = "#35465a"
    WARNA_DINDING = "#6a7787"
    WARNA_SEMBUNYI = "#235e54"
    WARNA_SURVIVOR = "#64b5f6"
    WARNA_HUNTER = "#ff7569"
    WARNA_KAMU = "#fff2ae"

    def __init__(self, master, get_match_context, on_match_finished, on_back_to_lobby, on_next_map):
        super().__init__(master, fg_color="transparent")
        self.get_match_context = get_match_context
        self.on_match_finished = on_match_finished
        self.on_back_to_lobby = on_back_to_lobby
        self.on_next_map = on_next_map
        self._after_id = None
        self._focus_id = None
        self._finalized = False

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, corner_radius=12)
        header.grid(row=0, column=0, padx=20, pady=(16, 8), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        self.session_label = ctk.CTkLabel(header, font=ctk.CTkFont(size=20, weight="bold"))
        self.session_label.grid(row=0, column=0, padx=16, pady=(8, 0), sticky="w")
        self.role_banner = ctk.CTkLabel(header, font=ctk.CTkFont(size=14, weight="bold"))
        self.role_banner.grid(row=1, column=0, padx=16, pady=(0, 8), sticky="w")
        self.timer_label = ctk.CTkLabel(header, font=ctk.CTkFont(size=13))
        self.timer_label.grid(row=0, column=1, padx=16, pady=(8, 0), sticky="e")
        self.skip_btn = ctk.CTkButton(header, text="Percepat ke Hasil", command=self._skip_to_end)
        self.skip_btn.grid(row=1, column=1, padx=16, pady=(0, 8), sticky="e")

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, padx=20, pady=4, sticky="nsew")
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(0, weight=1)

        map_frame = ctk.CTkFrame(content, corner_radius=12)
        map_frame.grid(row=0, column=0, padx=(0, 8), sticky="nsew")
        map_frame.grid_columnconfigure(0, weight=1)
        map_frame.grid_rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(map_frame, bg="#172333", highlightthickness=0, takefocus=True,
                                width=400, height=160)
        self.canvas.grid(row=0, column=0, padx=10, pady=(10, 0), sticky="nsew")
        self.canvas.bind("<Configure>", lambda event: self._draw_current_map())
        legenda = ctk.CTkLabel(
            map_frame, text="Abu-abu · dinding     H · sembunyi     G · generator     "
                            "I · titik tancap     E · pintu keluar     J · jebakan",
            font=ctk.CTkFont(size=11), wraplength=570,
        )
        legenda.grid(row=1, column=0, padx=10, pady=(2, 8), sticky="ew")

        hud = ctk.CTkFrame(content, corner_radius=12, width=330)
        hud.grid(row=0, column=1, sticky="nsew")
        hud.grid_columnconfigure(0, weight=1)
        hud.grid_rowconfigure(4, weight=1)
        self.kontrol_label = ctk.CTkLabel(hud, text="W A S D · Gerak", anchor="w",
                                          font=ctk.CTkFont(size=14, weight="bold"))
        self.kontrol_label.grid(row=0, column=0, padx=12, pady=(8, 0), sticky="ew")
        self.ability_label = ctk.CTkLabel(
            hud, justify="left", anchor="w", font=ctk.CTkFont(size=12),
        )
        self.ability_label.grid(row=1, column=0, padx=12, sticky="ew")
        self.feedback_label = ctk.CTkLabel(hud, text="", justify="left", anchor="w", wraplength=290)
        self.feedback_label.grid(row=2, column=0, padx=12, pady=2, sticky="ew")

        ctk.CTkLabel(hud, text="Log Pertandingan", font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=3, column=0, padx=12, pady=(2, 0), sticky="w",
        )
        self.log_box = ctk.CTkTextbox(hud, width=310, height=52, state="disabled", wrap="word",
                                      font=ctk.CTkFont(family="Consolas", size=11))
        self.log_box.grid(row=4, column=0, padx=12, pady=(2, 10), sticky="nsew")

        footer = ctk.CTkFrame(self, corner_radius=12)
        footer.grid(row=2, column=0, padx=20, pady=(6, 14), sticky="ew")
        footer.grid_columnconfigure(0, weight=1)
        self.result_label = self._label_footer(footer, 0)
        self.action_label = self._label_footer(footer, 1)
        self.action_label.grid_remove()
        self.next_btn = ctk.CTkButton(footer, text="Lanjut ke Map berikutnya", command=self._handle_next)
        self.next_btn.grid(row=0, column=1, padx=12, pady=(8, 3), sticky="ew")
        self.back_btn = ctk.CTkButton(footer, text="Kembali ke Lobby", command=self.on_back_to_lobby)
        self.back_btn.grid(row=1, column=1, padx=12, pady=(3, 8), sticky="ew")

    @staticmethod
    def _label_footer(footer, row):
        label = ctk.CTkLabel(footer, text="", wraplength=670, justify="left", anchor="w")
        label.grid(row=row, column=0, padx=14, pady=6, sticky="ew")
        return label

    def on_show(self):
        self.on_hide()
        self._finalized = False
        self.back_btn.grid_remove()
        self.next_btn.grid_remove()
        self.action_label.grid_remove()
        self.skip_btn.configure(text="Percepat ke Hasil", state="normal")
        self.result_label.configure(text="Pertandingan sedang berlangsung...", text_color=("gray20", "gray85"))
        self.feedback_label.configure(text="")

        ctx = self.get_match_context()
        match = ctx["match"]
        self.session_label.configure(text=ctx["session_label"])
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.insert("end", "\n".join(match.logs) + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")
        self._update_status_bar(match)
        self._focus_id = self.after_idle(self._fokus_canvas)
        self._after_id = self.after(self.TICK_INTERVAL_MS, self._tick_loop)

    def on_hide(self):
        self._cancel_timer()
        if self._focus_id is not None:
            self.after_cancel(self._focus_id)
            self._focus_id = None

    def destroy(self):
        self.on_hide()
        super().destroy()

    def _fokus_canvas(self):
        self._focus_id = None
        if self.winfo_ismapped():
            self.canvas.focus_set()

    def append_log(self, line: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", line + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def show_feedback(self, berhasil: bool, pesan: str):
        warna = ("#1a6c40", "#54d18a") if berhasil else ("#a22931", "#ff8c86")
        self.feedback_label.configure(text=pesan, text_color=warna)
        if berhasil:
            self._update_status_bar(self.get_match_context()["match"])

    def _update_status_bar(self, match):
        selesai = sum(g.done for g in match.map.generators)
        kabur = sum(s.state == State.ESCAPED for s in match.survivors)
        self.timer_label.configure(
            text=f"{match.time:03d} / {match.TIME_LIMIT} detik · Generator {selesai}/{len(match.map.generators)}"
                 f" · Kabur {kabur}/{len(match.survivors)}"
        )
        pemain = match.controlled_player
        detail = pemain.ROLE + " · " + pemain.name
        if pemain is not match.hunter:
            kondisi = {State.FREE: f"{pemain.hp} HP", State.IMPALED: f"Ditancap ({pemain.impale_timer} detik)",
                       State.DEAD: "Tumbang", State.ESCAPED: "Sudah kabur"}
            detail += " · " + kondisi[pemain.state]
        if pemain.stunned_ticks:
            detail += f" · Stun ({pemain.stunned_ticks} tick)"
        if match.palang_ticks:
            detail += f" · Pintu terkunci ({match.palang_ticks} tick)"
        self.role_banner.configure(text=detail)
        slot = [*zip("123", pemain.skills), *zip("QER", pemain.items)]
        baris = [f"{key}   {aksi.name} · {'Siap' if aksi.ready else f'{aksi.remaining} tick'}"
                 for key, aksi in slot]
        if not pemain.items:
            baris.append("Q E R   Tidak ada item untuk peran ini")
        self.ability_label.configure(text="\n".join(baris))
        self._draw_map(match)

    def _draw_current_map(self):
        match = self.get_match_context()["match"]
        if match is not None and self.winfo_ismapped():
            self._draw_map(match)

    def _draw_map(self, match):
        canvas = self.canvas
        peta = match.map
        lebar, tinggi = canvas.winfo_width(), canvas.winfo_height()
        ukuran = min((lebar - 8) / peta.width, (tinggi - 8) / peta.height)
        if ukuran < 1:
            return
        kiri, atas = (lebar - peta.width * ukuran) / 2, (tinggi - peta.height * ukuran) / 2
        canvas.delete("all")

        def kotak(x, y):
            x1, y1 = kiri + x * ukuran, atas + y * ukuran
            return x1, y1, x1 + ukuran, y1 + ukuran

        for y in range(peta.height):
            for x in range(peta.width):
                warna = self.WARNA_LANTAI
                if (x, y) in peta.obstacles:
                    warna = self.WARNA_DINDING
                elif (x, y) in peta.hiding_spots:
                    warna = self.WARNA_SEMBUNYI
                canvas.create_rectangle(*kotak(x, y), fill=warna, outline=self.WARNA_GRID)

        font_petakan = ("TkDefaultFont", max(6, int(ukuran * 0.34)), "bold")

        def tanda(posisi, teks, warna):
            x1, y1, x2, y2 = kotak(*posisi)
            canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=teks, fill=warna, font=font_petakan)

        for posisi in peta.hiding_spots:
            tanda(posisi, "H", "#c3e9d1")
        for posisi in peta.impale_points:
            tanda(posisi, "I", "#e4b4f3")
        for gen in peta.generators:
            warna = "#79e2a8" if gen.done else "#ffda7c"
            tanda((gen.x, gen.y), "G", warna)
            x1, _, _, y2 = kotak(gen.x, gen.y)
            canvas.create_rectangle(x1 + ukuran * 0.12, y2 - ukuran * 0.18,
                                    x1 + ukuran * 0.88, y2 - ukuran * 0.08,
                                    fill="#111c2a", width=0)
            canvas.create_rectangle(x1 + ukuran * 0.12, y2 - ukuran * 0.18,
                                    x1 + ukuran * (0.12 + 0.76 * gen.progress / gen.needed),
                                    y2 - ukuran * 0.08, fill=warna, width=0)
        tanda(peta.exit_pos, "E", "#79e2a8" if match.pintu_terbuka else "#ff8c86")
        for posisi in match.jebakan:
            tanda(posisi, "J", "#ffd585")

        pemain_user = match.controlled_player
        posisi_pemain = defaultdict(list)
        for p in (match.hunter, *match.survivors):
            if p.state in (State.DEAD, State.ESCAPED):
                continue
            if (pemain_user is match.hunter and p is not match.hunter and p.state == State.FREE
                    and not match.hunter.terlihat(p, peta)):
                continue
            posisi_pemain[p.posisi].append(p)

        for posisi, pemain in posisi_pemain.items():
            x1, y1, x2, y2 = kotak(*posisi)
            cy = (y1 + y2) / 2
            radius = min(ukuran * 0.32, ukuran * 0.43 / len(pemain))
            for i, p in enumerate(pemain, 1):
                cx = x1 + ukuran * i / (len(pemain) + 1)
                warna = self.WARNA_HUNTER if p is match.hunter else self.WARNA_SURVIVOR
                if p.state == State.IMPALED:
                    warna = "#c28de4"
                outline = self.WARNA_KAMU if p is pemain_user else "#172333"
                canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius,
                                   fill=warna, outline=outline, width=2)
            if pemain_user in pemain:
                canvas.create_text((x1 + x2) / 2, y1 - 2, text="KAMU", fill=self.WARNA_KAMU,
                                   font=("TkDefaultFont", 9, "bold"), anchor="s")

    def _tick_loop(self):
        self._after_id = None
        match = self.get_match_context()["match"]
        if match is None:
            return
        match.step()
        self._update_status_bar(match)
        if match.winner is None:
            self._after_id = self.after(self.TICK_INTERVAL_MS, self._tick_loop)
        else:
            self._finish_match()

    def _skip_to_end(self):
        self._cancel_timer()
        match = self.get_match_context()["match"]
        if match is None:
            return
        while match.winner is None:
            match.step()
        self._update_status_bar(match)
        self._finish_match()

    def _finish_match(self):
        if self._finalized:
            return
        ctx = self.get_match_context()
        try:
            ringkasan = self.on_match_finished(ctx["match"])
        except OSError as e:
            self.result_label.configure(text=f"Gagal menyimpan hasil pertandingan: {e}")
            self.skip_btn.configure(text="Simpan Ulang")
            return

        self._finalized = True
        self.skip_btn.configure(state="disabled")
        self.result_label.configure(text=ringkasan, text_color=("gray16", "gray90"))
        self.back_btn.grid()
        if not ctx["user"].sesi.selesai:
            self.next_btn.grid()

    def _cancel_timer(self):
        if self._after_id is not None:
            self.after_cancel(self._after_id)
            self._after_id = None

    def _handle_next(self):
        ok, pesan = self.on_next_map()
        if not ok:
            self.action_label.configure(text=pesan, text_color=("#a22931", "#ff8c86"))
            self.action_label.grid()
