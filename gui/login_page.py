import math
import random
import tkinter as tk
from time import monotonic
from tkinter import font as tkfont

import customtkinter as ctk

from gui import tema
from gui.pesan import tampilkan_pesan
from gui.auth_dialogs import DialogRegistrasi, DialogResetPassword, popup_password_salah
from gui.tombol_musik import TombolMusik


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

    def __init__(self, master, on_login, get_akun, on_enter_lobby, auth_service, musik=None):
        super().__init__(master, fg_color="transparent")
        self.on_login = on_login
        self.get_akun = get_akun
        self.on_enter_lobby = on_enter_lobby
        self.auth = auth_service
        self.musik = musik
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
            kolom, text="Silahkan masukan username dan password akun anda",
            font=ctk.CTkFont(size=14), text_color=tema.MUTED,
        ).grid(row=3, column=0, pady=(6, 0))

        # ---------- form ----------
        self.nickname_entry = ctk.CTkEntry(
            kolom, placeholder_text="Nickname pemain", width=460, height=52,
            corner_radius=16, font=ctk.CTkFont(size=15),
        )
        self.nickname_entry.grid(row=4, column=0, pady=(28, 0), padx=60)
        self.nickname_entry.bind("<Return>", self._saat_enter)
        self.nickname_entry.bind("<KeyRelease>", self._saat_ketik)
        self.nickname_entry.bind("<FocusIn>",
                                 lambda _e: self.nickname_entry.configure(border_color=tema.ACCENT))
        self.nickname_entry.bind("<FocusOut>", self._fokus_keluar)

        self.password_entry = ctk.CTkEntry(
            kolom, placeholder_text="Password", width=460, height=52, show="*",
            corner_radius=16, font=ctk.CTkFont(size=15),
        )
        self.password_entry.grid(row=5, column=0, pady=(10, 0), padx=60)
        self.password_entry.bind("<Return>", self._saat_enter)

        self.login_btn = ctk.CTkButton(
            kolom, text="Masuk ke Lobby", width=460, height=52, corner_radius=16,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color=tema.WHITE, text_color=tema.ON_WHITE,
            hover_color="#DCE8FF", command=self._handle_submit,
        )
        self.login_btn.grid(row=6, column=0, pady=(12, 0), padx=60)

        baris_akun = ctk.CTkFrame(kolom, fg_color="transparent")
        baris_akun.grid(row=8, column=0, pady=(8, 12))
        for kolom_ke, (teks, aksi) in enumerate((
            ("Daftar akun baru", self._buka_daftar), ("Lupa password", self._buka_reset),
        )):
            ctk.CTkButton(
                baris_akun, text=teks, width=160, fg_color="transparent", border_width=1,
                border_color=tema.BORDER, text_color=tema.MUTED, hover_color=tema.HOVER_PANEL,
                command=aksi,
            ).grid(row=0, column=kolom_ke, padx=6)

        self.error_label = ctk.CTkLabel(
            kolom, text="", font=ctk.CTkFont(size=12), text_color=tema.DANGER,
            anchor="w", wraplength=460, justify="left",
        )
        self.error_label.grid(row=7, column=0, padx=60, pady=(8, 0), sticky="ew")

        if musik is not None:
            self.tombol_musik = TombolMusik(self, musik)
            self.tombol_musik.place(relx=1.0, x=-16, y=16, anchor="ne")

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

    def _saat_ketik(self, _event=None):
        self.animasi.naik_energi()

    # ---------- dialog akun ----------
    def _isi_username(self, username: str):
        self.nickname_entry.delete(0, "end")
        self.nickname_entry.insert(0, username)
        self.password_entry.delete(0, "end")
        tampilkan_pesan(self.error_label, "")
        self.password_entry.focus_set()

    def _buka_daftar(self):
        if not self._masuk:
            DialogRegistrasi(self.winfo_toplevel(), self.auth,
                             on_sukses=lambda akun: self._isi_username(akun["nickname"]))

    def _buka_reset(self, username: str = None):
        if not self._masuk:
            if username is None:
                username = self.nickname_entry.get().strip()
            DialogResetPassword(self.winfo_toplevel(), self.auth, username,
                                on_sukses=self._isi_username)

    def _fokus_keluar(self, _e=None):
        if not self.error_label.cget("text"):
            self.nickname_entry.configure(border_color=self.BORDER_BIASA)

    # ---------- alur login ----------
    def on_show(self):
        self._masuk = False
        self._batalkan_progres()
        self.overlay.place_forget()
        self.nickname_entry.delete(0, "end")
        self.password_entry.delete(0, "end")
        self.nickname_entry.configure(border_color=self.BORDER_BIASA)
        tampilkan_pesan(self.error_label, "")
        self.animasi.pasang()
        self.nickname_entry.focus_set()

    def on_hide(self):
        self.animasi.berhenti()
        self._batalkan_progres()

    def destroy(self):
        self.on_hide()
        super().destroy()

    def _saat_enter(self, event=None):
        if self.musik is not None and not self._masuk:
            self.musik.klik()
        self._handle_submit()

    def _handle_submit(self, event=None):
        if self._masuk:
            return
        nickname = self.nickname_entry.get().strip()
        password = self.password_entry.get()
        ok, pesan = self.on_login(nickname, password)
        if not ok:
            self.nickname_entry.configure(border_color=self.BORDER_SALAH)
            tampilkan_pesan(self.error_label, pesan)
            self.animasi.naik_energi()
            if pesan == "Password salah.":
                popup_password_salah(self.winfo_toplevel(), nickname, self._buka_reset)
            return

        # sukses → partikel meledak + overlay selamat datang, lalu masuk lobby
        tampilkan_pesan(self.error_label, "")
        self._sukses_masuk(nickname)

    def _sukses_masuk(self, nickname: str):
        self._masuk = True
        self.nickname_entry.configure(border_color=self.BORDER_BIASA)
        tampilkan_pesan(self.error_label, "")
        self.focus_set()
        self.animasi.ledakan()

        akun = next(
            (p for p in self.get_akun() if p.nickname == nickname), None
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
