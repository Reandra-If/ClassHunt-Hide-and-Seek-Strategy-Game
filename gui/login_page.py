import math
import random
import tkinter as tk
from time import monotonic
from tkinter import font as tkfont

import customtkinter as ctk

from gui import tema


class JudulClassHunt(tk.Canvas):
    """Judul bergaya arkade dengan cahaya dan partikel yang bergerak."""

    KUNING = "#FFE16B"
    MERAH = "#FF6C57"

    def __init__(self, master, tinggi=224):
        super().__init__(master, width=580, height=tinggi, bg=tema.BG, bd=0,
                         highlightthickness=0)
        keluarga = {nama.lower(): nama for nama in tkfont.families(self)}
        self._font = next((keluarga[n] for n in ("archivo black", "impact", "bahnschrift")
                           if n in keluarga), "TkDefaultFont")
        self._job = None
        self._mulai = 0.0
        self._energi = 0.0
        self._ledak = None
        acak = random.Random(17)
        self._bintang = [
            (acak.uniform(-0.46, 0.46), acak.uniform(-0.43, 0.43), acak.random() * math.tau)
            for _ in range(30)
        ]

    def pasang(self):
        self.berhenti()
        self._mulai = monotonic()
        self._ledak = None
        self._energi = 0.0
        self._loop()

    def naik_energi(self):
        self._energi = min(1.0, self._energi + 0.35)

    def ledakan(self):
        self._ledak = monotonic()

    def berhenti(self):
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None

    def _loop(self):
        kini = monotonic()
        t = kini - self._mulai
        lebar, tinggi = self.winfo_width(), self.winfo_height()
        cx, cy = lebar / 2, tinggi / 2
        skala = min(lebar / 580, tinggi / 224)
        self._energi *= 0.90
        self.delete("all")

        for i, (dx, dy, fase) in enumerate(self._bintang):
            pulsa = (1 + math.sin(t * 2.6 + fase)) / 2
            ledak = 1.0 if self._ledak is None else 1 + (kini - self._ledak) * 3.5
            x = cx + dx * lebar * ledak
            y = cy + (dy * tinggi + math.sin(t + fase) * 8) * ledak
            warna = self.KUNING if i % 3 else self.MERAH
            cerah = 0.18 + 0.52 * pulsa + 0.25 * self._energi
            r = (1.5 + 3 * pulsa) * skala
            self.create_polygon(x, y - r, x + r, y, x, y + r, x - r, y,
                                fill=tema.campur(warna, tema.BG, cerah))

        muncul = 1 - max(0, 1 - t / 0.55) ** 3
        ayun = math.sin(t * 2.4) * 3 - (1 - muncul) * 42 - self._energi * 5
        for teks, y, ukuran, warna, bayangan in (
            ("ClassHunt", cy - 27 * skala, 86, self.KUNING, "#B03822"),
            ("Hide and Seek", cy + 43 * skala, 43, self.MERAH, "#791D36"),
        ):
            font = (self._font, -max(1, round(ukuran * skala)), "bold")
            y += ayun * skala
            for dx, dy in ((-3, 2), (3, 2), (0, 7)):
                self.create_text(cx + dx * skala, y + dy * skala, text=teks,
                                 fill=tema.campur(bayangan, tema.BG, muncul), font=font)
            self.create_text(cx, y, text=teks, font=font,
                             fill=tema.campur(warna, tema.BG, muncul))

        self._job = self.after(33, self._loop)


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

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(2, weight=1)

        kolom = ctk.CTkFrame(self, fg_color="transparent")
        kolom.grid(row=1, column=1, padx=24, sticky="nsew")
        kolom.grid_columnconfigure(0, weight=1)

        self.animasi = JudulClassHunt(kolom)
        self.animasi.grid(row=1, column=0, pady=(18, 0), sticky="ew")

        # ---------- judul ----------
        ctk.CTkLabel(
            kolom, text="Selamat Datang", font=ctk.CTkFont(size=36, weight="bold"),
            text_color=tema.BRIGHT,
        ).grid(row=2, column=0, pady=(2, 0))
        ctk.CTkLabel(
            kolom, text="Silahkan masukan username akun anda",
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

        # ---------- panel daftar pemain baru (nickname belum terdaftar) ----------
        self.daftar_panel = ctk.CTkFrame(kolom, corner_radius=16, fg_color=tema.PANEL_DEEP,
                                         width=460, border_width=1, border_color=tema.AMBER)
        ctk.CTkLabel(
            self.daftar_panel, text="MAAF, AKUN INI BELUM TERDAFTAR, SILAKAN DAFTAR",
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
        self.error_label.grid(row=7, column=0, padx=60, pady=(8, 0), sticky="ew")

        # ---------- overlay transisi setelah login sukses ----------
        self.overlay = ctk.CTkFrame(self, fg_color=tema.BG, corner_radius=0)
        ov_box = ctk.CTkFrame(self.overlay, fg_color="transparent")
        ov_box.place(relx=0.5, rely=0.44, anchor="center")
        ctk.CTkLabel(ov_box, text="ClassHunt", text_color=JudulClassHunt.KUNING,
                     font=ctk.CTkFont(size=34, weight="bold")).grid(row=0, column=0, pady=(0, 16))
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

    # ---------- daftar pemain baru → simpan ke pemain.json ----------
    def _saat_ketik(self, event=None):
        self.animasi.naik_energi()
        # Enter tidak dianggap "mengetik": panel daftar tetap tampil setelah Enter
        if event is not None and getattr(event, "keysym", "") in ("Return", "KP_Enter"):
            return
        self._sembunyikan_daftar()

    def _sembunyikan_daftar(self):
        if hasattr(self, "daftar_panel"):
            self.daftar_panel.grid_remove()

    def _tawarkan_daftar(self, nickname: str):
        """Tampilkan penawaran daftar untuk nickname yang belum terdaftar."""
        self.daftar_info.configure(
            text=f'Nickname "{nickname}" akan didaftarkan sebagai BRONZE 0★, langsung '
                 f"disimpan ke pemain.json lalu masuk lobby. Lain kali tinggal login "
                 f"tanpa daftar ulang. Tekan tombol Daftar atau Enter lagi."
        )
        self.daftar_btn.configure(text=f'Daftar "{nickname}" sekarang')
        self.daftar_panel.grid(row=6, column=0, padx=60, pady=(12, 0), sticky="ew")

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
            self._sembunyikan_daftar()      # supaya Enter berikutnya mencoba login lagi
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
        self._sembunyikan_daftar()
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
        # panel daftar sedang tampil dan tombol Enter ditekan → langsung daftarkan
        if event is not None and self.daftar_panel.winfo_ismapped():
            self._daftar_sekarang()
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
        self._sembunyikan_daftar()
        self.focus_set()
        self.animasi.ledakan()

        akun = next(
            (p for p in self.get_akun() if p.nickname.lower() == nickname.lower()), None
        )
        self.ov_nama.configure(text=f"Selamat datang, {akun.nickname}")
        self.ov_tier.configure(text=f"{akun.rank_system} — membuka lobby…")
        self._job_progres = self.after(240, self._mulai_overlay)

    def _mulai_overlay(self):
        self.animasi.berhenti()
        self.overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._animasi_progres(0.0)

    def _animasi_progres(self, nilai: float):
        self._job_progres = None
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
