import math
import re
import tkinter as tk
from collections import defaultdict
from time import monotonic

import customtkinter as ctk

from gui import tema
from gui.match_hud import AnimasiKejadian, KontrolPertandingan, StatusPertandingan
from gui.tombol_musik import TombolMusik
from gui.pesan import tampilkan_pesan
from gui.panel_hasil import PanelHasil
from models.enums import State


# Tema tampilan tiap map: dua warna lantai (papan catur halus), warna dinding luar, warna dan gaya perabot.
TEMA_MAP = {
    "Ruang Kelas Utama": dict(lantai=("#2f3e52", "#2a394c"), dinding="#46556b", perabot="#a97a4c", sisi="#7d5733", gaya="meja"),
    "Perpustakaan Sekolah": dict(lantai=("#312c42", "#2c273b"), dinding="#4a4163", perabot="#80513d", sisi="#573527", gaya="rak"),
    "Laboratorium Komputer": dict(lantai=("#21394a", "#1d3443"), dinding="#2f4d61", perabot="#456a82", sisi="#2d495b", gaya="komputer"),
    "Lapangan & Koridor": dict(lantai=("#364339", "#313e35"), dinding="#59616b", perabot="#3f8a55", sisi="#2b6139", gaya="semak"),
    "Kantin & Taman Belakang": dict(lantai=("#4a3f33", "#453a2e"), dinding="#65503e", perabot="#c68a4e", sisi="#94622f", gaya="meja"),
    "Pabrik Tua": dict(lantai=("#33353a", "#2f3136"), dinding="#4d5057", perabot="#6a6f78", sisi="#464a52", gaya="mesin"),
}
def cerahkan(warna: str, bobot: float) -> str:
    """Campur warna hex dengan putih sebesar `bobot` (0-1) untuk membuat sisi terang."""
    r, g, b = (int(warna[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(round(c + (255 - c) * bobot) for c in (r, g, b))


TEMA_DEFAULT = dict(lantai=("#2b3a4d", "#273546"), dinding="#6a7787", perabot="#8795a6", sisi="#5a6676", gaya="polos")


class MatchPage(ctk.CTkFrame):
    TICK_INTERVAL_MS = 1000
    WARNA_LANTAI = "#253344"
    WARNA_GRID = "#35465a"
    WARNA_DINDING = "#6a7787"
    WARNA_SEMBUNYI = "#1b5f55"
    WARNA_SURVIVOR = "#64b5f6"
    WARNA_HUNTER = "#ff7569"
    WARNA_KAMU = "#fff2ae"

    def __init__(self, master, get_match_context, on_match_finished, on_back_to_lobby, on_next_map,
                 musik=None):
        super().__init__(master, fg_color="transparent")
        self.get_match_context = get_match_context
        self.on_match_finished = on_match_finished
        self.on_back_to_lobby = on_back_to_lobby
        self.on_next_map = on_next_map
        self._after_id = None
        self._focus_id = None
        self._animasi_id = None
        self._waktu_tick = 0.0
        self._finalized = False
        self.musik = musik

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, corner_radius=16, border_width=1,
                              border_color=tema.BORDER_SOFT)
        header.grid(row=0, column=0, padx=20, pady=(16, 8), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        self.session_label = ctk.CTkLabel(header, font=ctk.CTkFont(size=19, weight="bold"),
                                          text_color=tema.BRIGHT)
        self.session_label.grid(row=0, column=0, padx=16, pady=(10, 0), sticky="w")
        self.role_banner = ctk.CTkLabel(header, font=ctk.CTkFont(size=13, weight="bold"),
                                        text_color=tema.AMBER)
        self.role_banner.grid(row=1, column=0, padx=16, pady=(2, 10), sticky="w")
        self.roster_label = ctk.CTkLabel(header, text="", font=ctk.CTkFont(size=12),
                                         text_color=tema.TEXT, justify="left", anchor="w",
                                         wraplength=900)
        self.roster_label.grid(row=2, column=0, columnspan=4, padx=16, pady=(0, 10), sticky="w")
        self.status = StatusPertandingan(header)
        self.status.grid(row=0, column=1, rowspan=2, padx=(8, 14), pady=8)
        self.skip_btn = ctk.CTkButton(header, text="Percepat ke Hasil", command=self._skip_to_end,
                                      height=34, corner_radius=17, fg_color="transparent",
                                      border_width=1, border_color=tema.BORDER,
                                      text_color=tema.MUTED, hover_color=tema.HOVER_PANEL)
        self.skip_btn.grid(row=0, column=2, rowspan=2, padx=(0, 8 if musik is not None else 16), pady=8, sticky="e")
        if musik is not None:
            self.tombol_musik = TombolMusik(header, musik)
            self.tombol_musik.grid(row=0, column=3, rowspan=2, padx=(0, 16), pady=8)

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, padx=20, pady=4, sticky="nsew")
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(0, weight=1)

        map_frame = ctk.CTkFrame(content, corner_radius=16, border_width=1,
                                 border_color=tema.BORDER_SOFT)
        map_frame.grid(row=0, column=0, padx=(0, 8), sticky="nsew")
        map_frame.grid_columnconfigure(0, weight=1)
        map_frame.grid_rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(map_frame, bg=tema.BG_DEEP, highlightthickness=0, takefocus=True,
                                width=400, height=160)
        self.canvas.grid(row=0, column=0, padx=10, pady=(10, 0), sticky="nsew")
        self.canvas.bind("<Configure>", lambda event: self._draw_current_map())
        legenda = ctk.CTkLabel(
            map_frame, text="Perabot/tembok · penghalang     Semak bergaris hijau · tempat sembunyi     "
                            "Kilat · generator (centang = selesai)     Segitiga ungu · titik tancap     "
                            "Pintu · keluar (hijau = terbuka, merah = terkunci)     J · jebakan",
            font=ctk.CTkFont(size=11), wraplength=570, text_color=tema.FAINT,
        )
        legenda.grid(row=1, column=0, padx=10, pady=(2, 8), sticky="ew")
        
        self.panel_hasil = PanelHasil(
            map_frame,
            on_lobby=self.on_back_to_lobby,
            on_lihat_peta=self._tutup_panel_hasil,
            on_lanjut=self._handle_next,
        )


        hud = ctk.CTkFrame(content, corner_radius=16, width=330, border_width=1,
                           border_color=tema.BORDER_SOFT)
        hud.grid(row=0, column=1, sticky="nsew")
        hud.grid_columnconfigure(0, weight=1)
        hud.grid_rowconfigure(3, weight=1)
        self.kontrol = KontrolPertandingan(hud)
        self.kontrol.grid(row=0, column=0, padx=10, pady=(10, 0), sticky="ew")
        self.feedback_label = ctk.CTkLabel(hud, text="", justify="left", anchor="w", wraplength=286,
                                           font=ctk.CTkFont(size=12))
        self.feedback_label.grid(row=1, column=0, padx=12, pady=2, sticky="ew")

        ctk.CTkLabel(hud, text="Kejadian Pertandingan", font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=tema.BRIGHT).grid(row=2, column=0, padx=12, pady=(4, 2), sticky="w")
        self.kejadian = AnimasiKejadian(hud)
        self.kejadian.grid(row=3, column=0, padx=10, pady=(0, 10), sticky="nsew")

        footer = ctk.CTkFrame(self, corner_radius=16, border_width=1,
                              border_color=tema.BORDER_SOFT)
        footer.grid(row=2, column=0, padx=20, pady=(6, 14), sticky="ew")
        footer.grid_columnconfigure(0, weight=1)
        self.result_label = self._label_footer(footer, 0)
        self.action_label = self._label_footer(footer, 1)
        self.action_label.grid_remove()
        self.next_btn = ctk.CTkButton(footer, text="Lanjut ke Map berikutnya", command=self._handle_next,
                                      height=40, font=ctk.CTkFont(size=13, weight="bold"))
        self.next_btn.grid(row=0, column=1, padx=12, pady=(8, 3), sticky="ew")
        self.back_btn = ctk.CTkButton(footer, text="Kembali ke Lobby", command=self.on_back_to_lobby,
                                      height=40, corner_radius=20, fg_color=tema.WHITE,
                                      hover_color="#DCE8FF", text_color=tema.ON_WHITE,
                                      font=ctk.CTkFont(size=13, weight="bold"))
        self.back_btn.grid(row=1, column=1, padx=12, pady=(3, 8), sticky="ew")

        self.lihat_hasil_btn = ctk.CTkButton(
            footer, text="Tampilkan Hasil", command=self._buka_panel_hasil,
            height=40, corner_radius=20, fg_color="transparent",
            border_width=1, border_color=tema.BORDER,
            text_color=tema.TEXT, hover_color=tema.HOVER_PANEL,
        )
        self.lihat_hasil_btn.grid(row=0, column=2, rowspan=2, padx=(0, 12), pady=8)
        self.lihat_hasil_btn.grid_remove()

    @staticmethod
    def _label_footer(footer, row):
        label = ctk.CTkLabel(footer, text="", wraplength=670, justify="left", anchor="w",
                             text_color=tema.TEXT)
        label.grid(row=row, column=0, padx=14, pady=6, sticky="ew")
        return label

    def on_show(self):
        self.on_hide()
        self._finalized = False
        self.back_btn.grid_remove()
        self.next_btn.grid_remove()
        self.action_label.grid_remove()
        self.panel_hasil.sembunyikan()
        self.lihat_hasil_btn.grid_remove()
        self.skip_btn.configure(text="Percepat ke Hasil", state="normal")
        self.result_label.configure(text="Pertandingan sedang berlangsung...", text_color=tema.MUTED)
        tampilkan_pesan(self.feedback_label, "")
        if self.musik is not None:
            self.musik.putar("game")

        ctx = self.get_match_context()
        ctx = self.get_match_context()
        match = ctx["match"]
        self.session_label.configure(text=ctx["session_label"])
        self.roster_label.configure(text=self._teks_pemain(match, ctx["user"], ctx["players"]))
        self._waktu_tick = monotonic()
        self.kontrol.reset()
        self.kejadian.mulai(match, self._waktu_tick)
        self._perbarui_peta(match)
        self._animasi_id = self.after_idle(self._gambar_animasi)
        self._focus_id = self.after_idle(self._fokus_canvas)
        self._after_id = self.after(self.TICK_INTERVAL_MS, self._tick_loop)

    @staticmethod
    def _teks_pemain(match, user, players) -> str:
        tier = {p.nickname: p.rank_system.tier.name for p in players}

        def nama(n):
            kamu = ", kamu" if n == user.nickname else ""
            return f"{n} ({tier[n]}{kamu})"

        survivor = " · ".join(nama(s.name) for s in match.survivors)
        return f"Hunter: {nama(match.hunter.name)}\nSurvivor: {survivor}"

    def on_hide(self):
        self._cancel_timer()
        if self._animasi_id is not None:
            self.after_cancel(self._animasi_id)
            self._animasi_id = None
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

    def catat_kejadian(self, baris: str):
        self.kejadian.catat(baris)

    def animasikan_tombol(self, tombol: str, diterima: bool):
        self.kontrol.tekan(tombol, diterima)

    def animasikan_tombol(self, tombol: str, diterima: bool):
        self.kontrol.tekan(tombol, diterima)
        if diterima and self.musik is not None and tombol.upper() not in ("W", "A", "S", "D", "UP", "DOWN", "LEFT", "RIGHT"):
            self.musik.interact()


    def show_feedback(self, berhasil: bool, pesan: str):
        if berhasil:
            tampilkan_pesan(self.feedback_label, "")
            self._perbarui_peta(self.get_match_context()["match"])
        else:
            pesan = re.sub(r" \(\d+ tick\)(?=\.$)", "", pesan)
            tampilkan_pesan(self.feedback_label, pesan)

    def _gambar_animasi(self):
        self._animasi_id = None
        match = self.get_match_context()["match"]
        if match is None:
            return
        kini = monotonic()
        fase_tick = min(1, (kini - self._waktu_tick) * 1000 / self.TICK_INTERVAL_MS)
        if match.winner is not None:
            fase_tick = 0
        self.status.gambar(match, kini, fase_tick)
        self.kontrol.gambar(match, kini, fase_tick)
        self.kejadian.gambar(match, kini)
        pulsa = 0.7 + 0.3 * (1 + math.sin(kini * 6)) / 2
        self.canvas.itemconfigure("generator_aktif", outline=tema.campur("#ffda7c", tema.PANEL, pulsa))
        self.canvas.itemconfigure("pintu_terbuka", outline=tema.campur("#79e2a8", tema.PANEL, pulsa))
        self._animasi_id = self.after(40, self._gambar_animasi)

    def _perbarui_peta(self, match):
        pemain = match.controlled_player
        detail = pemain.ROLE.title() + " · " + pemain.name
        if pemain is not match.hunter:
            kondisi = {State.FREE: f"{pemain.hp} HP", State.IMPALED: "Ditancap",
                       State.DEAD: "Tumbang", State.ESCAPED: "Sudah kabur"}
            detail += " · " + kondisi[pemain.state]
        if pemain.stunned_ticks:
            detail += " · Terkena stun"
        self.role_banner.configure(text=detail)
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

        tema = TEMA_MAP.get(peta.name, TEMA_DEFAULT)

        def tepi(x, y):
            return x in (0, peta.width - 1) or y in (0, peta.height - 1)

        def hiasan_perabot(x1, y1, x2, y2, gaya):
            u = ukuran
            if gaya == "meja":
                canvas.create_rectangle(x1 + u * 0.14, y1 + u * 0.14, x2 - u * 0.14, y2 - u * 0.30,
                                        fill=tema["perabot"], outline=tema["sisi"])
            elif gaya == "rak":
                warna_buku = ("#d8806a", "#e6c26b", "#7fb7a3", "#8d9be0")
                for i in range(4):
                    bx = x1 + u * (0.14 + 0.18 * i)
                    canvas.create_rectangle(bx, y1 + u * 0.18, bx + u * 0.14, y1 + u * 0.50,
                                            fill=warna_buku[i], width=0)
                    canvas.create_rectangle(bx, y1 + u * 0.56, bx + u * 0.14, y1 + u * 0.84,
                                            fill=warna_buku[(i + 2) % 4], width=0)
            elif gaya == "komputer":
                canvas.create_rectangle(x1 + u * 0.18, y1 + u * 0.16, x2 - u * 0.18, y1 + u * 0.60,
                                        fill="#0f2230", outline="#9ad8f0")
                canvas.create_rectangle(x1 + u * 0.26, y1 + u * 0.24, x2 - u * 0.26, y1 + u * 0.52,
                                        fill="#4cc3e8", width=0)
                canvas.create_rectangle(x1 + u * 0.40, y1 + u * 0.66, x2 - u * 0.40, y1 + u * 0.78,
                                        fill=tema["sisi"], width=0)
            elif gaya == "semak":
                for dx, dy in ((0.30, 0.34), (0.68, 0.40), (0.46, 0.68)):
                    r = u * 0.22
                    canvas.create_oval(x1 + u * dx - r, y1 + u * dy - r, x1 + u * dx + r, y1 + u * dy + r,
                                       fill="#56a86b", outline=tema["sisi"])
            elif gaya == "mesin":
                canvas.create_rectangle(x1 + u * 0.16, y1 + u * 0.16, x2 - u * 0.16, y2 - u * 0.30,
                                        fill=tema["sisi"], outline="#8d939c")
                for dx in (0.30, 0.70):
                    r = u * 0.07
                    canvas.create_oval(x1 + u * dx - r, y1 + u * 0.38 - r, x1 + u * dx + r, y1 + u * 0.38 + r,
                                       fill="#e0b34d", width=0)

        def hiasan_lantai(x1, y1, x2, y2, x, y, gaya):
            """Detail kecil di lantai, dipilih deterministik dari koordinat agar tidak berkedip."""
            u, h = ukuran, (x * 7 + y * 13) % 11
            warna = cerahkan(tema["lantai"][0], 0.10)
            if gaya == "rak" and (x + y) % 3 == 0:
                cx, cy, r = (x1 + x2) / 2, (y1 + y2) / 2, u * 0.12
                canvas.create_polygon(cx, cy - r, cx + r, cy, cx, cy + r, cx - r, cy, fill=warna, outline="")
            elif gaya == "komputer" and h in (0, 5):
                canvas.create_line(x1 + u * 0.15, y1 + u * 0.55, x2 - u * 0.15, y1 + u * 0.55, fill=warna, width=2)
            elif gaya == "semak" and h in (1, 4, 8):
                for dx in (0.35, 0.5, 0.65):
                    canvas.create_line(x1 + u * dx, y2 - u * 0.25, x1 + u * (dx + (dx - 0.5) * 0.6), y2 - u * 0.42,
                                       fill=cerahkan("#3f8a55", 0.15), width=1)
            elif gaya == "mesin" and h in (2, 6):
                for dx in (0.2, 0.8):
                    r = u * 0.04
                    canvas.create_oval(x1 + u * dx - r, y1 + u * 0.2 - r, x1 + u * dx + r, y1 + u * 0.2 + r,
                                       fill=warna, width=0)
            elif gaya == "meja" and h == 3:
                canvas.create_rectangle(x1 + u * 0.30, y1 + u * 0.30, x2 - u * 0.30, y2 - u * 0.30,
                                        outline=cerahkan(tema["lantai"][0], 0.06), width=1)

        for y in range(peta.height):
            for x in range(peta.width):
                x1, y1, x2, y2 = kotak(x, y)
                if (x, y) in peta.obstacles:
                    if tepi(x, y):
                        canvas.create_rectangle(x1, y1, x2, y2, fill=tema["dinding"], outline=self.WARNA_GRID)
                        canvas.create_rectangle(x1, y1, x2, y1 + ukuran * 0.12, fill=cerahkan(tema["dinding"], 0.12), width=0)
                    else:
                        canvas.create_rectangle(x1, y1, x2, y2, fill=tema["perabot"], outline=tema["sisi"])
                        canvas.create_rectangle(x1, y2 - ukuran * 0.14, x2, y2, fill=tema["sisi"], width=0)
                        canvas.create_rectangle(x1, y1, x2, y1 + ukuran * 0.10, fill=cerahkan(tema["perabot"], 0.25), width=0)
                        hiasan_perabot(x1, y1, x2, y2, tema["gaya"])
                else:
                    canvas.create_rectangle(x1, y1, x2, y2, fill=tema["lantai"][(x + y) % 2], outline="")
                    hiasan_lantai(x1, y1, x2, y2, x, y, tema["gaya"])
                    if (x, y) in peta.hiding_spots:
                        canvas.create_rectangle(x1 + ukuran * 0.06, y1 + ukuran * 0.06,
                                                x2 - ukuran * 0.06, y2 - ukuran * 0.06,
                                                fill=self.WARNA_SEMBUNYI, outline="#8be0c0", width=2, dash=(3, 2))

        font_petakan = ("TkDefaultFont", max(6, int(ukuran * 0.40)), "bold")

        def tanda(posisi, teks, warna):
            x1, y1, x2, y2 = kotak(*posisi)
            canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=teks, fill=warna, font=font_petakan)

        def poligon(posisi, titik, **opsi):
            x1, y1, _, _ = kotak(*posisi)
            datar = [c for tx, ty in titik for c in (x1 + tx * ukuran, y1 + ty * ukuran)]
            canvas.create_polygon(*datar, **opsi)

        for posisi in peta.hiding_spots:
            x1, y1, _, _ = kotak(*posisi)
            for dx, dy, r in ((0.32, 0.58, 0.20), (0.66, 0.58, 0.20), (0.50, 0.38, 0.22)):
                canvas.create_oval(x1 + ukuran * (dx - r), y1 + ukuran * (dy - r),
                                   x1 + ukuran * (dx + r), y1 + ukuran * (dy + r),
                                   fill="#3fae86", outline="#8be0c0")
        for posisi in peta.impale_points:
            poligon(posisi, ((0.5, 0.10), (0.80, 0.86), (0.20, 0.86)),
                    fill="#9b5fc0", outline="#e4b4f3", width=2)
        for gen in peta.generators:
            warna = "#79e2a8" if gen.done else "#ffda7c"
            x1, y1, x2, y2 = kotak(gen.x, gen.y)
            canvas.create_rectangle(x1 + ukuran * 0.08, y1 + ukuran * 0.08, x2 - ukuran * 0.08, y2 - ukuran * 0.08,
                                    fill="#111c2a", outline=warna, width=2,
                                    tags=("generator_aktif",) if not gen.done else ())
            if gen.done:
                canvas.create_line(x1 + ukuran * 0.26, y1 + ukuran * 0.46, x1 + ukuran * 0.43, y1 + ukuran * 0.64,
                                   x1 + ukuran * 0.76, y1 + ukuran * 0.26, fill=warna, width=3)
            else:
                poligon((gen.x, gen.y), ((0.56, 0.14), (0.28, 0.56), (0.47, 0.56), (0.40, 0.76), (0.72, 0.38), (0.53, 0.38)),
                        fill=warna, outline="")
            canvas.create_rectangle(x1 + ukuran * 0.14, y2 - ukuran * 0.20,
                                    x1 + ukuran * 0.86, y2 - ukuran * 0.11,
                                    fill="#32465c", width=0)
            canvas.create_rectangle(x1 + ukuran * 0.14, y2 - ukuran * 0.20,
                                    x1 + ukuran * (0.14 + 0.72 * gen.progress / gen.needed),
                                    y2 - ukuran * 0.11, fill=warna, width=0)
        ex1, ey1, ex2, ey2 = kotak(*peta.exit_pos)
        warna_pintu = "#79e2a8" if match.pintu_terbuka else "#ff8c86"
        canvas.create_rectangle(ex1 + ukuran * 0.16, ey1 + ukuran * 0.08, ex2 - ukuran * 0.16, ey2 - ukuran * 0.08,
                                fill="#16222e" if not match.pintu_terbuka else "#1f4a38",
                                outline=warna_pintu, width=3,
                                tags=("pintu_terbuka",) if match.pintu_terbuka else ())
        canvas.create_oval(ex2 - ukuran * 0.38, (ey1 + ey2) / 2 - ukuran * 0.05,
                           ex2 - ukuran * 0.28, (ey1 + ey2) / 2 + ukuran * 0.05, fill=warna_pintu, width=0)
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
            n = len(pemain)
            kolom = 1 if n == 1 else 2 if n <= 4 else 3  # beberapa karakter di satu petak ditata dalam kisi
            baris = -(-n // kolom)
            radius = min(ukuran * 0.32, ukuran / max(kolom, baris) * 0.40)
            for i, p in enumerate(pemain, 1):
                kol, bar = (i - 1) % kolom, (i - 1) // kolom
                cx = x1 + ukuran * (kol + 0.5) / kolom
                cy = y1 + ukuran * (bar + 0.5) / baris
                adalah_hunter = p is match.hunter
                r = radius * (1.12 if adalah_hunter else 1.0)
                warna = self.WARNA_HUNTER if adalah_hunter else self.WARNA_SURVIVOR
                if p.state == State.IMPALED:
                    warna = "#c28de4"
                gaib = adalah_hunter and p.invisible_ticks > 0
                canvas.create_oval(cx - r, cy - r + ukuran * 0.10, cx + r, cy + r + ukuran * 0.10,
                                   fill="#0c141d", width=0)
                canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=warna, outline="#172333", width=2,
                                   **({"stipple": "gray50"} if gaib else {}))
                if adalah_hunter:  # tanduk kecil sebagai pembeda selain warna
                    for sisi in (-1, 1):
                        canvas.create_polygon(cx + sisi * r * 0.20, cy - r * 0.78, cx + sisi * r * 0.92, cy - r * 0.55,
                                              cx + sisi * r * 0.78, cy - r * 1.50, fill="#ffb3aa", outline="#172333")
                # status efek berupa cincin di sekeliling karakter
                cincin = None
                if p.stunned_ticks:
                    cincin = ("#ffd24d", (3, 2), 2)
                elif getattr(p, "perisai_ticks", 0):
                    cincin = ("#dff3ff", None, 3)
                elif getattr(p, "speed_boost_ticks", 0):
                    cincin = ("#5ce1ff", None, 2)
                elif getattr(p, "dash_ticks", 0):
                    cincin = ("#ffa24d", None, 2)
                if p is pemain_user:
                    canvas.create_oval(cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4,
                                       outline=self.WARNA_KAMU, width=2)
                if cincin:
                    jarak = r + (7 if p is pemain_user else 3)
                    opsi = {"dash": cincin[1]} if cincin[1] else {}
                    canvas.create_oval(cx - jarak, cy - jarak, cx + jarak, cy + jarak,
                                       outline=cincin[0], width=cincin[2], **opsi)
                if r >= 6:  # mata (tertutup bila ditancap atau pingsan)
                    tutup = p.state == State.IMPALED or bool(p.stunned_ticks)
                    for sisi in (-1, 1):
                        ex, ey = cx + sisi * r * 0.38, cy - r * 0.10
                        if tutup:
                            canvas.create_line(ex - r * 0.18, ey, ex + r * 0.18, ey, fill="#172333", width=2)
                        else:
                            canvas.create_oval(ex - r * 0.22, ey - r * 0.26, ex + r * 0.22, ey + r * 0.26,
                                               fill="white", width=0)
                            canvas.create_oval(ex - r * 0.10, ey - r * 0.10, ex + r * 0.10, ey + r * 0.16,
                                               fill="#172333", width=0)
                if p.state == State.IMPALED:
                    jari = r + 4
                    canvas.create_arc(cx - jari, cy - jari, cx + jari, cy + jari, start=90,
                                      extent=min(359.9, 360 * p.impale_timer / p.IMPALE_SECONDS),
                                      style="arc", outline="#e4b4f3", width=2)
            if pemain_user in pemain:
                mx = (x1 + x2) / 2
                canvas.create_polygon(mx - 5, y1 - 7, mx + 5, y1 - 7, mx, y1 - 1, fill=self.WARNA_KAMU, outline="")
                canvas.create_text(mx, y1 - 9, text="KAMU", fill=self.WARNA_KAMU,
                                   font=("TkDefaultFont", 9, "bold"), anchor="s")

    def _tick_loop(self):
        self._after_id = None
        match = self.get_match_context()["match"]
        if match is None:
            return
        match.step()
        self._waktu_tick = monotonic()
        self._perbarui_peta(match)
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
        self._perbarui_peta(match)
        self._finish_match(percepat=True)

    def _finish_match(self, percepat=False):
        if self._finalized:
            return
        ctx = self.get_match_context()
        self.kejadian.selesai(ctx["match"], monotonic(), percepat)
        try:
            ringkasan = self.on_match_finished(ctx["match"])
        except OSError as e:
            self.result_label.configure(text=f"Gagal menyimpan hasil pertandingan: {e}")
            self.skip_btn.configure(text="Simpan Ulang")
            return

        self._finalized = True
        self.skip_btn.configure(state="disabled")
        hasil = self._hasil_suara(ctx["match"])
        warna_hasil = "#79e2a8" if hasil == "menang" else "#ff8c86" if hasil == "kalah" else tema.BRIGHT
        self.result_label.configure(text=ringkasan, text_color=warna_hasil)
        self.back_btn.grid()
        if not ctx["user"].sesi.selesai:
            self.next_btn.grid()
        self.lihat_hasil_btn.grid_remove()
        self.panel_hasil.tampilkan(
            hasil=hasil,
            match=ctx["match"],
            session_label=ctx["session_label"],
            ringkasan=ringkasan,
            bisa_lanjut=not ctx["user"].sesi.selesai,
        )
        if self.musik is not None and hasil is not None:
            self.musik.putar_hasil(hasil)

    def _tutup_panel_hasil(self):
        self.panel_hasil.sembunyikan()
        self.lihat_hasil_btn.grid()

    def _buka_panel_hasil(self):
        self.lihat_hasil_btn.grid_remove()
        self.panel_hasil.tampilkan_ulang()

    @staticmethod
    def _hasil_suara(match):
        pemenang = getattr(match.winner, "value", match.winner)
        teks = str(pemenang).strip().lower()
        pemain_adalah_hunter = match.controlled_player is match.hunter
        if teks.startswith("hunter"):
            return "menang" if pemain_adalah_hunter else "kalah"
        if teks.startswith("survivor"):
            return "menang" if not pemain_adalah_hunter else "kalah"
        return None


    def _cancel_timer(self):
        if self._after_id is not None:
            self.after_cancel(self._after_id)
            self._after_id = None

    def _handle_next(self):
        ok, pesan = self.on_next_map()
        if not ok:
            tampilkan_pesan(self.action_label, pesan)
            self.action_label.grid()