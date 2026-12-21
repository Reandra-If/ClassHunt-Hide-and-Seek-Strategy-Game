"""Halaman Pengaturan: username, email, musik, ubah password, dan logout."""
from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from gui import tema
from gui.header_halaman import buat_header
from gui.pesan import tampilkan_pesan
from gui.tombol_musik import TombolMusik
from services.auth_service import AuthError, AuthService


def _kartu(parent, judul: str) -> ctk.CTkFrame:
    kartu = ctk.CTkFrame(parent, corner_radius=16, border_width=1, border_color=tema.BORDER_SOFT)
    kartu.grid_columnconfigure(0, weight=1)
    ctk.CTkLabel(kartu, text=judul, font=ctk.CTkFont(size=16, weight="bold"), text_color=tema.BRIGHT,
                 anchor="w").grid(row=0, column=0, columnspan=2, padx=18, pady=(14, 8), sticky="w")
    return kartu


class PengaturanPage(ctk.CTkFrame):
    def __init__(
        self,
        master,
        get_user,
        auth_service: AuthService,
        musik,
        on_ganti_username: Callable[[str], tuple[bool, str]],
        on_logout: Callable[[], None],
        on_back: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.get_user = get_user
        self.auth = auth_service
        self.on_ganti_username = on_ganti_username

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        buat_header(self, "⚙", "Pengaturan", "Akun, suara, dan keamanan", on_back)

        isi = ctk.CTkFrame(self, fg_color="transparent")
        isi.grid(row=1, column=0, padx=20, pady=4, sticky="nsew")
        isi.grid_columnconfigure((0, 1), weight=1, uniform="kolom")

        # ---------- kiri: akun + musik + logout ----------
        kiri = ctk.CTkFrame(isi, fg_color="transparent")
        kiri.grid(row=0, column=0, padx=(0, 8), sticky="nsew")
        kiri.grid_columnconfigure(0, weight=1)

        akun = _kartu(kiri, "Akun")
        akun.grid(row=0, column=0, pady=(0, 12), sticky="ew")
        ctk.CTkLabel(akun, text="Username", text_color=tema.TEXT, anchor="w").grid(
            row=1, column=0, columnspan=2, padx=18, sticky="w")
        self.ent_username = ctk.CTkEntry(akun, height=36)
        self.ent_username.grid(row=2, column=0, padx=(18, 6), pady=(2, 4), sticky="ew")
        self.ent_username.bind("<Return>", lambda _e: self._simpan_username())
        ctk.CTkButton(akun, text="Simpan", width=84, height=36, command=self._simpan_username).grid(
            row=2, column=1, padx=(0, 18), pady=(2, 4))
        self.lbl_username = ctk.CTkLabel(akun, text="", corner_radius=8, wraplength=380,
                                         justify="left", anchor="w",
                                         font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_username.grid(row=3, column=0, columnspan=2, padx=18, pady=(0, 6), sticky="w")
        ctk.CTkLabel(akun, text="Email", text_color=tema.TEXT, anchor="w").grid(
            row=4, column=0, columnspan=2, padx=18, sticky="w")
        self.ent_email = ctk.CTkEntry(akun, height=36, text_color=tema.MUTED)
        self.ent_email.grid(row=5, column=0, columnspan=2, padx=18, pady=(2, 16), sticky="ew")

        suara = _kartu(kiri, "Suara")
        suara.grid(row=1, column=0, pady=(0, 12), sticky="ew")
        ctk.CTkLabel(suara, text="Musik latar", text_color=tema.TEXT, anchor="w").grid(
            row=1, column=0, padx=18, pady=(0, 16), sticky="w")
        self.tombol_musik = TombolMusik(suara, musik)
        self.tombol_musik.grid(row=1, column=1, padx=18, pady=(0, 16), sticky="e")

        self.tombol_logout = ctk.CTkButton(
            kiri, text="Logout", height=42, corner_radius=21, fg_color="#5A2830",
            hover_color="#7A323C", text_color=tema.DANGER,
            font=ctk.CTkFont(size=14, weight="bold"), command=on_logout)
        self.tombol_logout.grid(row=2, column=0, sticky="ew")

        # ---------- kanan: ubah password ----------
        kanan = _kartu(isi, "Ubah Password")
        kanan.grid(row=0, column=1, padx=(8, 0), sticky="new")
        self.ent_lama = self._input(kanan, 1, "Password lama")
        self.ent_baru = self._input(kanan, 3, "Password baru")
        self.ent_konfirmasi = self._input(kanan, 5, "Konfirmasi password baru")
        self.var_lihat = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(kanan, text="Tampilkan password", variable=self.var_lihat,
                        text_color=tema.MUTED, command=self._toggle_password).grid(
            row=7, column=0, padx=18, pady=(4, 8), sticky="w")
        self.lbl_password = ctk.CTkLabel(kanan, text="", corner_radius=8, wraplength=380,
                                         justify="left", anchor="w",
                                         font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_password.grid(row=8, column=0, padx=18, pady=(0, 6), sticky="w")
        self.tombol_password = ctk.CTkButton(kanan, text="Simpan Password", height=38,
                                             command=self._simpan_password)
        self.tombol_password.grid(row=9, column=0, padx=18, pady=(2, 18), sticky="ew")

    def _input(self, parent, baris: int, label: str) -> ctk.CTkEntry:
        ctk.CTkLabel(parent, text=label, text_color=tema.TEXT, anchor="w").grid(
            row=baris, column=0, padx=18, sticky="w")
        ent = ctk.CTkEntry(parent, height=36, show="*")
        ent.grid(row=baris + 1, column=0, padx=18, pady=(2, 8), sticky="ew")
        return ent

    # ---------- siklus halaman ----------
    def on_show(self) -> None:
        user = self.get_user()
        if user is None:
            return
        self.ent_username.delete(0, "end")
        self.ent_username.insert(0, user.nickname)
        self.ent_email.configure(state="normal")
        self.ent_email.delete(0, "end")
        self.ent_email.insert(0, user.email or "-")
        self.ent_email.configure(state="disabled")
        for ent in (self.ent_lama, self.ent_baru, self.ent_konfirmasi):
            ent.delete(0, "end")
        self.var_lihat.set(False)
        self._toggle_password()
        tampilkan_pesan(self.lbl_username, "")
        tampilkan_pesan(self.lbl_password, "")

    # ---------- aksi ----------
    def _simpan_username(self) -> None:
        ok, pesan = self.on_ganti_username(self.ent_username.get())
        tampilkan_pesan(self.lbl_username, pesan, "sukses" if ok else "salah")
        if ok:
            self.ent_username.delete(0, "end")
            self.ent_username.insert(0, self.get_user().nickname)

    def _toggle_password(self) -> None:
        simbol = "" if self.var_lihat.get() else "*"
        for ent in (self.ent_lama, self.ent_baru, self.ent_konfirmasi):
            ent.configure(show=simbol)

    def _simpan_password(self) -> None:
        user = self.get_user()
        try:
            self.auth.ubah_password(user.nickname, self.ent_lama.get(), self.ent_baru.get(),
                                    self.ent_konfirmasi.get())
        except AuthError as exc:
            tampilkan_pesan(self.lbl_password, str(exc))
            return
        except Exception as exc:
            tampilkan_pesan(self.lbl_password, f"Gagal menyimpan password: {exc}")
            return
        for ent in (self.ent_lama, self.ent_baru, self.ent_konfirmasi):
            ent.delete(0, "end")
        tampilkan_pesan(self.lbl_password, "Password akun Anda telah diperbarui.", "sukses")
