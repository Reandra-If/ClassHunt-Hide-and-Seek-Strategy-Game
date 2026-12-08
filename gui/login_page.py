import math
import random
import tkinter as tk

import customtkinter as ctk

from gui import tema


def _campur(a: str, b: str, t: float) -> str:
    """Campur warna hex a->b sebesar t (0-1), meniru helper desain HTML."""
    x = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    y = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(v + (w - v) * t) for v, w in zip(x, y))


class KacaPembesarPartikel(tk.Canvas):
    """Animasi partikel menyusun kaca pembesar (dari desain login HTML).

    Partikel menyebar lalu menyusun bentuk, bergetar pelan, "hidup" saat
    nickname diketik (energi), menghindar dari kursor, dan meledak saat
    login sukses. Semua hanya menggambar di canvas — tidak menyentuh logika.
    """

    INTERVAL_MS = 40
    BRIGHT = "#EEF5FF"
    DIM = "#2F4C9A"
    ACC = "#5CC8FF"
    AMBER = "#FFB020"

    def __init__(self, master, tinggi=240, **kw):
        super().__init__(master, highlightthickness=0, bd=0,
                         bg=tema.BG, height=tinggi, **kw)
        self._frag = []
        self._mode = "pasang"
        self._mulai = 0.0
        self._energi = 0.0
        self._mouse = (-9999.0, -9999.0)
        self._job = None
        self._ukuran = None
        self.bind("<Configure>", self._saat_ukur)
        self.bind("<Motion>", self._gerak_mouse)
        self.bind("<Leave>", lambda _e: setattr(self, "_mouse", (-9999.0, -9999.0)))
        self._saat_ukur()

    # ---------- bangun bentuk target ----------
    def _saat_ukur(self, _e=None):
        """Bangun ulang bentuk hanya bila ukuran canvas benar-benar berubah,
        supaya buka-tutup panel di halaman tidak memicu animasi ulang."""
        ukur = (self.winfo_width(), self.winfo_height())
        if ukur != self._ukuran and ukur[0] > 2:
            self.pasang()

    def pasang(self):
        lebar = max(self.winfo_width(), 1)
        tinggi = max(self.winfo_height(), 1)
        if lebar <= 2 or tinggi <= 2:
            return
        acak = random.Random(20260212)
        cx, cy = lebar / 2, tinggi * 0.44
        R = min(lebar * 0.30, tinggi * 0.37, 108)
        frag = []

        def tambah(tx, ty, sudut):
            u = acak.random()
            if u < 0.52:
                warna = _campur(self.DIM, self.BRIGHT, 0.25 + acak.random() * 0.65)
            elif u < 0.90:
                warna = _campur(self.ACC, self.BRIGHT, acak.random())
            else:
                warna = self.AMBER
            frag.append({
                "sx": acak.uniform(0, lebar), "sy": acak.uniform(0, tinggi),
                "tx": tx, "ty": ty, "ang": sudut + (acak.random() - 0.5) * 0.7,
                "len": 6 + acak.random() * 8, "warna": warna,
                "alpha": 0.0, "delay": acak.random() * 0.85,
                "phase": acak.random() * math.tau,
                "speed": 0.6 + acak.random() * 0.9,
                "amp": 0.8 + acak.random() * 1.6,
                "x": 0.0, "y": 0.0, "vx": 0.0, "vy": 0.0,
            })

        n_ring = max(120, int(150 * (R / 90)))
        for i in range(n_ring):
            th = (i / n_ring) * math.tau + (acak.random() - 0.5) * 0.05
            rr = R + (acak.random() - 0.5) * 5
            tambah(cx + math.cos(th) * rr, cy + math.sin(th) * rr, th + math.pi / 2)
        h0x, h0y = cx + math.cos(math.pi / 4) * R, cy + math.sin(math.pi / 4) * R
        n_hand = max(34, int(42 * (R / 90)))
        L = R * 1.05
        for i in range(n_hand):
            t = i / max(n_hand - 1, 1)
            perp = (acak.random() - 0.5) * 5
            tambah(h0x + math.cos(math.pi / 4) * t * L + math.cos(-math.pi / 4) * perp,
                   h0y + math.sin(math.pi / 4) * t * L + math.sin(-math.pi / 4) * perp,
                   math.pi / 4)
        for _ in range(12):
            a = acak.random() * math.tau
            rr = math.sqrt(acak.random()) * R * 0.72
            tambah(cx + math.cos(a) * rr, cy + math.sin(a) * rr, acak.random() * math.pi)

        self._frag = frag
        self._mode = "pasang"
        self._ukuran = (self.winfo_width(), self.winfo_height())
        self._mulai = self._kini()
        if self._job is None:
            self._job = self.after(self.INTERVAL_MS, self._loop)

    # ---------- kontrol eksternal ----------
    def naik_energi(self):
        self._energi = min(1.0, self._energi + 0.3)

    def ledakan(self):
        if self._mode != "ledak":
            cx = self.winfo_width() / 2
            cy = self.winfo_height() * 0.44
            acak = random.Random()
            for f in self._frag:
                dx, dy = f["x"] - cx, f["y"] - cy
                d = math.hypot(dx, dy) or 1.0
                v = 2.6 + acak.random() * 5.2
                f["vx"], f["vy"] = dx / d * v, dy / d * v
            self._mode = "ledak"

    def berhenti(self):
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None

    # ---------- loop gambar ----------
    def _kini(self) -> float:
        return float(self.tk.call("clock", "milliseconds"))

    def _gerak_mouse(self, event):
        self._mouse = (event.x, event.y)

    def _loop(self):
        self._job = None
        lebar = self.winfo_width()
        tinggi = self.winfo_height()
        if lebar <= 2 or tinggi <= 2:
            self._job = self.after(self.INTERVAL_MS, self._loop)
            return
        t = (self._kini() - self._mulai) / 1000.0
        self._energi *= 0.94
        self.delete("all")
        for f in self._frag:
            if self._mode == "pasang":
                k = min(1.0, max(0.0, (t - f["delay"]) / 0.9))
                e = 1 - (1 - k) ** 3
                f["alpha"] = e
                wob = 1 + self._energi * 2.4
                wx = math.sin(t * f["speed"] + f["phase"]) * f["amp"] * wob
                wy = math.cos(t * f["speed"] * 0.9 + f["phase"] * 1.3) * f["amp"] * wob
                dx, dy = f["tx"] - self._mouse[0], f["ty"] - self._mouse[1]
                d = math.hypot(dx, dy)
                if 0.1 < d < 64:
                    p = (64 - d) / 64 * 14
                    wx += dx / d * p
                    wy += dy / d * p
                f["x"] = f["sx"] + (f["tx"] + wx - f["sx"]) * e
                f["y"] = f["sy"] + (f["ty"] + wy - f["sy"]) * e
            else:
                f["x"] += f["vx"]
                f["y"] += f["vy"]
                f["vx"] *= 0.985
                f["vy"] *= 0.985
                f["alpha"] = max(0.0, f["alpha"] - 0.016)
            if f["alpha"] <= 0:
                continue
            dx = math.cos(f["ang"]) * f["len"] / 2
            dy = math.sin(f["ang"]) * f["len"] / 2
            self.create_line(f["x"] - dx, f["y"] - dy, f["x"] + dx, f["y"] + dy,
                             fill=f["warna"], width=2, capstyle="round")
        self._job = self.after(self.INTERVAL_MS, self._loop)


class LoginPage(ctk.CTkFrame):

    BORDER_BIASA = tema.BORDER
    BORDER_SALAH = "#E74C3C"
    # warna dasar entry & tombol biru datang dari tema_classhunt.json

    def __init__(self, master, on_login, get_akun, on_enter_lobby, on_daftar=None):
        super().__init__(master, fg_color="transparent")
        self.on_login = on_login
        self.get_akun = get_akun
        self.on_enter_lobby = on_enter_lobby
        self.on_daftar = on_daftar          # daftarkan pemain baru ke pemain.json
        self._masuk = False
        self._job_progres = None

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(2, weight=1)

        kolom = ctk.CTkFrame(self, fg_color="transparent")
        kolom.grid(row=1, column=1, padx=24, sticky="nsew")
        kolom.grid_columnconfigure(0, weight=1)

        # ---------- bar atas: logo ClassHunt ----------
        atas = ctk.CTkFrame(kolom, fg_color="transparent")
        atas.grid(row=0, column=0, sticky="ew", pady=(18, 0))
        atas.grid_columnconfigure(1, weight=1)
        self._logo(atas).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            atas, text="ClassHunt", font=ctk.CTkFont(size=17, weight="bold"),
            text_color=tema.BRIGHT,
        ).grid(row=0, column=1, padx=(10, 0), sticky="w")
        ctk.CTkLabel(
            atas, text="GUI  ·  Bagian 1", font=ctk.CTkFont(size=11),
            text_color=tema.FAINT, fg_color=tema.PANEL_DEEP, corner_radius=12,
            padx=10, pady=4,
        ).grid(row=0, column=2, sticky="e")

        # ---------- panggung animasi partikel ----------
        self.animasi = KacaPembesarPartikel(kolom, tinggi=236)
        self.animasi.grid(row=1, column=0, pady=(6, 0), sticky="ew")

        # ---------- judul ----------
        ctk.CTkLabel(
            kolom, text="Selamat Datang", font=ctk.CTkFont(size=36, weight="bold"),
            text_color=tema.BRIGHT,
        ).grid(row=2, column=0, pady=(2, 0))
        ctk.CTkLabel(
            kolom, text="Sembunyi, cari, dan bertahan di sekolahmu",
            font=ctk.CTkFont(size=14), text_color=tema.MUTED,
        ).grid(row=3, column=0, pady=(6, 0))

        # ---------- form ----------
        self.nickname_entry = ctk.CTkEntry(
            kolom, placeholder_text="Nickname pemain", width=460, height=52,
            corner_radius=16, font=ctk.CTkFont(size=15),
        )
        self.nickname_entry.grid(row=4, column=0, pady=(28, 0), padx=60)
        self.nickname_entry.bind("<Return>", self._handle_submit)
        self.nickname_entry.bind("<KeyRelease>", self._saat_ketik)
        self.nickname_entry.bind("<FocusIn>",
                                 lambda _e: self.nickname_entry.configure(border_color=tema.ACCENT))
        self.nickname_entry.bind("<FocusOut>", self._fokus_keluar)

        self.login_btn = ctk.CTkButton(
            kolom, text="Masuk ke Lobby", width=460, height=52, corner_radius=16,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color=tema.WHITE, text_color=tema.ON_WHITE,
            hover_color="#DCE8FF", command=self._handle_submit,
        )
        self.login_btn.grid(row=5, column=0, pady=(12, 0), padx=60)

        self.pilih_btn = ctk.CTkButton(
            kolom, text="Pilih dari akun terdaftar  ▾", width=460, height=52,
            corner_radius=16, font=ctk.CTkFont(size=14, weight="bold"),
            command=self._toggle_panel,
        )
        self.pilih_btn.grid(row=6, column=0, pady=(12, 0), padx=60)

        # ---------- panel akun terdaftar ----------
        self.panel = ctk.CTkFrame(kolom, corner_radius=16, fg_color=tema.PANEL_DEEP,
                                  width=460, border_width=1, border_color=tema.BORDER_SOFT)
        self._isi_chips()
        # (panel belum di-grid; muncul saat tombol ditekan)

        # ---------- panel daftar pemain baru (nickname belum terdaftar) ----------
        self.daftar_panel = ctk.CTkFrame(kolom, corner_radius=16, fg_color=tema.PANEL_DEEP,
                                         width=460, border_width=1, border_color=tema.AMBER)
        ctk.CTkLabel(
            self.daftar_panel, text="MAAF, AKUN INI BELUM TERDAFTAR — SILAKAN DAFTAR",
            font=ctk.CTkFont(size=11, weight="bold"), text_color=tema.AMBER,
            anchor="w", wraplength=420, justify="left",
        ).grid(row=0, column=0, padx=14, pady=(10, 2), sticky="ew")
        self.daftar_info = ctk.CTkLabel(
            self.daftar_panel, text="", font=ctk.CTkFont(size=12), text_color=tema.MUTED,
            anchor="w", wraplength=420, justify="left",
        )
        self.daftar_info.grid(row=1, column=0, padx=14, sticky="ew")
        self.daftar_btn = ctk.CTkButton(
            self.daftar_panel, text="Daftar sekarang", height=44, corner_radius=14,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=tema.AMBER, text_color="#1A1005", hover_color="#E6A318",
            command=self._daftar_sekarang,
        )
        self.daftar_btn.grid(row=2, column=0, padx=14, pady=(6, 12), sticky="ew")
        # (daftar_panel belum di-grid; muncul saat login gagal karena belum terdaftar)

        self.error_label = ctk.CTkLabel(
            kolom, text="", font=ctk.CTkFont(size=12), text_color=tema.DANGER,
            anchor="w", wraplength=460, justify="left",
        )
        self.error_label.grid(row=9, column=0, padx=60, pady=(8, 0), sticky="ew")

        # ---------- footer ----------
        footer = ctk.CTkFrame(kolom, fg_color="transparent")
        footer.grid(row=10, column=0, pady=(26, 16), sticky="ew")
        footer.grid_columnconfigure(0, weight=1)
        akun = self.get_akun()
        ctk.CTkLabel(
            footer,
            text="Akun terdaftar: " + ", ".join(p.nickname for p in akun),
            font=ctk.CTkFont(size=12), text_color=tema.MUTED, wraplength=460,
            justify="center",
        ).grid(row=0, column=0)
        ctk.CTkLabel(
            footer,
            text="Login cukup nickname (tanpa kata sandi) — nama harus terdaftar "
                 "di pemain.json dan tidak case-sensitive.",
            font=ctk.CTkFont(size=11), text_color=tema.FAINT, wraplength=460,
            justify="center",
        ).grid(row=1, column=0, pady=(6, 0))

        # ---------- overlay transisi setelah login sukses ----------
        self.overlay = ctk.CTkFrame(self, fg_color=tema.BG, corner_radius=0)
        ov_box = ctk.CTkFrame(self.overlay, fg_color="transparent")
        ov_box.place(relx=0.5, rely=0.44, anchor="center")
        self._logo(ov_box, ukuran=52).grid(row=0, column=0, pady=(0, 16))
        self.ov_nama = ctk.CTkLabel(
            ov_box, text="", font=ctk.CTkFont(size=24, weight="bold"),
            text_color=tema.BRIGHT,
        )
        self.ov_nama.grid(row=1, column=0)
        self.ov_tier = ctk.CTkLabel(ov_box, text="", font=ctk.CTkFont(size=13),
                                    text_color=tema.MUTED)
        self.ov_tier.grid(row=2, column=0, pady=(6, 0))
        self.ov_progres = ctk.CTkProgressBar(
            ov_box, width=210, height=4, corner_radius=2,
            fg_color=tema.PANEL, progress_color=tema.ACCENT,
        )
        self.ov_progres.grid(row=3, column=0, pady=(20, 0))
        self.ov_progres.set(0)
        # (overlay belum di-place; muncul saat login sukses)

    # ---------- pembantu tampilan ----------
    def _logo(self, parent, ukuran=30):
        """Chip logo amber dengan kaca pembesar digambar langsung."""
        cv = tk.Canvas(parent, width=ukuran, height=ukuran, highlightthickness=0,
                       bd=0, bg=tema.BG)
        cv.create_rectangle(0, 0, ukuran, ukuran, fill=tema.AMBER, width=0)
        m = ukuran * 0.26
        r = ukuran * 0.20
        cv.create_oval(m, m, m + 2 * r, m + 2 * r, outline=tema.ON_WHITE, width=max(2, ukuran // 11))
        hx = m + 2 * r * 0.71
        hy = m + 2 * r * 0.71
        cv.create_line(hx, hy, hx + ukuran * 0.22, hy + ukuran * 0.22,
                       fill=tema.ON_WHITE, width=max(2, ukuran // 11), capstyle="round")
        return cv

    def _isi_chips(self):
        for w in self.panel.winfo_children():
            w.destroy()
        ctk.CTkLabel(
            self.panel, text="  AKUN TERDAFTAR — KLIK UNTUK MENGISI NICKNAME",
            font=ctk.CTkFont(size=11, weight="bold"), text_color=tema.FAINT, anchor="w",
        ).grid(row=0, column=0, columnspan=3, padx=14, pady=(12, 4), sticky="ew")
        for i, p in enumerate(self.get_akun()):
            fg, bg = tema.warna_tier(p.rank_system.tier.name)
            chip = ctk.CTkFrame(self.panel, corner_radius=12, fg_color=tema.PANEL,
                                border_width=1, border_color=tema.BORDER_SOFT,
                                cursor="hand2")
            chip.grid(row=1 + i // 3, column=i % 3, padx=6, pady=5, sticky="ew")
            ctk.CTkLabel(
                chip, text=p.nickname[0].upper(), width=28, height=28,
                corner_radius=14, fg_color=tema.ACCENT_DIM, text_color=tema.BRIGHT,
                font=ctk.CTkFont(size=12, weight="bold"),
            ).grid(row=0, column=0, padx=(10, 6), pady=8)
            info = ctk.CTkFrame(chip, fg_color="transparent")
            info.grid(row=0, column=1, padx=(0, 10), pady=8, sticky="w")
            ctk.CTkLabel(info, text=p.nickname, font=ctk.CTkFont(size=13, weight="bold"),
                         text_color=tema.TEXT, anchor="w").grid(row=0, column=0, sticky="w")
            ctk.CTkLabel(info, text=p.rank_system.tier.name,
                         font=ctk.CTkFont(size=10, weight="bold"), fg_color=bg,
                         text_color=fg, corner_radius=9, padx=8, pady=1).grid(
                row=1, column=0, sticky="w", pady=(2, 0))
            ctk.CTkLabel(info, text=f"{p.rank_system.stars}★",
                         font=ctk.CTkFont(size=10), text_color=tema.MUTED).grid(
                row=1, column=1, sticky="w", padx=(6, 0), pady=(2, 0))
            for wdg in (chip, *chip.winfo_children(), *self._anak(info)):
                wdg.bind("<Button-1>", lambda _e, nama=p.nickname: self._pilih_akun(nama))

    @staticmethod
    def _anak(frame):
        for w in frame.winfo_children():
            yield w
            yield from LoginPage._anak(w)

    def _pilih_akun(self, nama: str):
        self.nickname_entry.delete(0, "end")
        self.nickname_entry.insert(0, nama)
        self.error_label.configure(text="")
        self._sembunyikan_daftar()
        self.nickname_entry.configure(border_color=tema.ACCENT)
        self.animasi.naik_energi()
        self._toggle_panel(tutup=True)
        self.nickname_entry.focus_set()

    def _toggle_panel(self, tutup=False):
        tampil = self.panel.winfo_ismapped()
        if tutup or tampil:
            self.panel.grid_remove()
        else:
            self.panel.grid(row=7, column=0, padx=60, pady=(12, 0))

    # ---------- daftar pemain baru → simpan ke pemain.json ----------
    def _saat_ketik(self, _e=None):
        self.animasi.naik_energi()
        self._sembunyikan_daftar()

    def _sembunyikan_daftar(self):
        if hasattr(self, "daftar_panel"):
            self.daftar_panel.grid_remove()

    def _tawarkan_daftar(self, nickname: str):
        """Tampilkan penawaran daftar untuk nickname yang belum terdaftar."""
        self.daftar_info.configure(
            text=f'Nickname "{nickname}" akan didaftarkan sebagai BRONZE 0★, langsung '
                 f"disimpan ke pemain.json lalu masuk lobby — lain kali tinggal "
                 f"login tanpa daftar ulang."
        )
        self.daftar_btn.configure(text=f'Daftar "{nickname}" sekarang')
        self.daftar_panel.grid(row=8, column=0, padx=60, pady=(12, 0), sticky="ew")

    def _daftar_sekarang(self):
        if self._masuk or self.on_daftar is None:
            return
        nickname = self.nickname_entry.get().strip()
        if not nickname:
            return
        ok, pesan = self.on_daftar(nickname)
        if not ok:
            self.nickname_entry.configure(border_color=self.BORDER_SALAH)
            self.error_label.configure(text=pesan)
            self.animasi.naik_energi()
            return
        # pemain baru tersimpan di pemain.json → langsung masuk seperti login biasa
        self._sembunyikan_daftar()
        self._sukses_masuk(nickname)

    def _fokus_keluar(self, _e=None):
        if not self.error_label.cget("text"):
            self.nickname_entry.configure(border_color=self.BORDER_BIASA)

    # ---------- alur login ----------
    def on_show(self):
        self._masuk = False
        self._batalkan_progres()
        self.overlay.place_forget()
        self.nickname_entry.delete(0, "end")
        self.nickname_entry.configure(border_color=self.BORDER_BIASA)
        self.error_label.configure(text="")
        self._isi_chips()               # segarkan chips — pemain baru ikut muncul
        self._sembunyikan_daftar()
        self.panel.grid_remove()
        self.animasi.pasang()
        self.nickname_entry.focus_set()

    def on_hide(self):
        self.animasi.berhenti()
        self._batalkan_progres()

    def destroy(self):
        self.on_hide()
        super().destroy()

    def _handle_submit(self, event=None):
        if self._masuk:
            return
        nickname = self.nickname_entry.get().strip()
        ok, pesan = self.on_login(nickname)
        if not ok:
            self.nickname_entry.configure(border_color=self.BORDER_SALAH)
            self.error_label.configure(text=pesan)
            self.animasi.naik_energi()
            # nickname diisi tapi tidak ada di pemain.json → tawarkan daftar
            if nickname and not any(
                p.nickname.lower() == nickname.lower() for p in self.get_akun()
            ):
                self._tawarkan_daftar(nickname)
            return

        # sukses → partikel meledak + overlay selamat datang, lalu masuk lobby
        self.error_label.configure(text="")
        self._sukses_masuk(nickname)

    def _sukses_masuk(self, nickname: str):
        self._masuk = True
        self.nickname_entry.configure(border_color=self.BORDER_BIASA)
        self.error_label.configure(text="")
        self.panel.grid_remove()
        self._sembunyikan_daftar()
        self.focus_set()
        self.animasi.ledakan()

        akun = next(
            (p for p in self.get_akun() if p.nickname.lower() == nickname.lower()), None
        )
        self.ov_nama.configure(text=f"Selamat datang, {akun.nickname}")
        self.ov_tier.configure(text=f"{akun.rank_system} — membuka lobby…")
        self.overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.ov_progres.set(0)
        self._animasi_progres(0.0)

    def _animasi_progres(self, nilai: float):
        self.ov_progres.set(min(nilai, 1.0))
        if nilai >= 1.0:
            self.overlay.place_forget()
            self.on_enter_lobby()
            return
        self._job_progres = self.after(28, lambda: self._animasi_progres(nilai + 0.033))

    def _batalkan_progres(self):
        if self._job_progres is not None:
            self.after_cancel(self._job_progres)
            self._job_progres = None
