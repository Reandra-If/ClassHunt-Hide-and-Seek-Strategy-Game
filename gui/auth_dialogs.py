from __future__ import annotations

from typing import Any, Callable

import customtkinter as ctk

from gui.pesan import tampilkan_pesan

from services.auth_service import (
    AuthError,
    AuthService,
    UsernameSudahDigunakanError,
)

WARNA_BG = "#121826"
WARNA_KARTU = "#1E293B"
WARNA_TEKS = "#F1F5F9"
WARNA_SUBTEKS = "#94A3B8"
WARNA_LINK_BIRU = "#3B82F6"
WARNA_LINK_HOVER = "#60A5FA"
WARNA_ERROR = "#F87171"
WARNA_SUKSES = "#4ADE80"


def _kunci_fokus(win: ctk.CTkToplevel) -> None:
    try:
        if win.winfo_exists():
            win.lift()
            win.focus_force()
            win.grab_set()
    except Exception:
        pass


def _tengah_di_parent(win: ctk.CTkToplevel, parent: Any, lebar: int, tinggi: int) -> None:
    win.update_idletasks()
    try:
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        x = px + max(0, (pw - lebar) // 2)
        y = py + max(0, (ph - tinggi) // 2)
        win.geometry(f"{lebar}x{tinggi}+{x}+{y}")
    except Exception:
        win.geometry(f"{lebar}x{tinggi}")


def _buat_modal(parent: Any, judul: str, lebar: int, tinggi: int) -> ctk.CTkToplevel:
    win = ctk.CTkToplevel(parent)
    win.title(judul)
    win.configure(fg_color=WARNA_BG)
    win.resizable(False, False)
    try:
        win.transient(parent)
    except Exception:
        pass
    _tengah_di_parent(win, parent, lebar, tinggi)
    win.after(20, lambda: _kunci_fokus(win))

    def tutup() -> None:
        win.destroy()
        if isinstance(parent, ctk.CTkToplevel):
            parent.after(10, lambda: _kunci_fokus(parent))

    win.protocol("WM_DELETE_WINDOW", tutup)
    win._tutup_aman = tutup  # type: ignore[attr-defined]
    return win


def popup_pesan(parent: Any, judul: str, pesan: str, warna_judul: str = WARNA_TEKS) -> None:
    win = _buat_modal(parent, judul, 380, 175)
    kotak = ctk.CTkFrame(win, fg_color=WARNA_KARTU, corner_radius=12)
    kotak.pack(fill="both", expand=True, padx=16, pady=16)
    if warna_judul == WARNA_ERROR:
        kotak.configure(border_width=2, border_color=WARNA_ERROR)
        judul = f"✖  {judul}"

    ctk.CTkLabel(
        kotak, text=judul, text_color=warna_judul, font=ctk.CTkFont(size=15, weight="bold")
    ).pack(pady=(16, 6), padx=16)
    ctk.CTkLabel(
        kotak, text=pesan, text_color=WARNA_TEKS, wraplength=320, justify="center"
    ).pack(pady=(0, 14), padx=16)
    ctk.CTkButton(kotak, text="OK", width=110, command=win._tutup_aman).pack(pady=(0, 14))  # type: ignore[attr-defined]


def popup_password_salah(
    parent: Any,
    username_awal: str,
    on_klik_reset: Callable[[str], None],
) -> None:
    """Popup saat login gagal karena password salah, dengan link biru 'Reset Password'."""
    win = _buat_modal(parent, "Password Salah", 410, 200)
    kotak = ctk.CTkFrame(win, fg_color=WARNA_KARTU, corner_radius=12,
                         border_width=2, border_color=WARNA_ERROR)
    kotak.pack(fill="both", expand=True, padx=16, pady=16)

    ctk.CTkLabel(
        kotak,
        text="✖  Password yang Anda masukkan salah.",
        text_color=WARNA_ERROR,
        font=ctk.CTkFont(size=14, weight="bold"),
    ).pack(pady=(18, 10), padx=16)

    baris_link = ctk.CTkFrame(kotak, fg_color="transparent")
    baris_link.pack(pady=(0, 18))

    ctk.CTkLabel(baris_link, text="Apakah Anda ingin ", text_color=WARNA_TEKS).pack(side="left")
    link_reset = ctk.CTkLabel(
        baris_link,
        text="Reset Password",
        text_color=WARNA_LINK_BIRU,
        font=ctk.CTkFont(size=13, underline=True),
        cursor="hand2",
    )
    link_reset.pack(side="left")
    ctk.CTkLabel(baris_link, text="?", text_color=WARNA_TEKS).pack(side="left")

    def buka_reset(_event: Any = None) -> None:
        win.destroy()
        parent.after(10, lambda: on_klik_reset(username_awal))

    link_reset.bind("<ButtonRelease-1>", buka_reset)  # beraksi saat dilepas agar bunyi klik sempat diputar
    link_reset.bind("<Enter>", lambda _e: link_reset.configure(text_color=WARNA_LINK_HOVER))
    link_reset.bind("<Leave>", lambda _e: link_reset.configure(text_color=WARNA_LINK_BIRU))

    ctk.CTkButton(kotak, text="Coba Lagi", width=120, command=win._tutup_aman).pack(pady=(0, 14))  # type: ignore[attr-defined]


class DialogRegistrasi(ctk.CTkToplevel):
    def __init__(
        self,
        parent: Any,
        auth_service: AuthService,
        on_sukses: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.parent_win = parent
        self.auth = auth_service
        self.on_sukses = on_sukses

        self.title("Daftar Akun Baru")
        self.configure(fg_color=WARNA_BG)
        self.resizable(False, False)
        try:
            self.transient(parent)
        except Exception:
            pass
        _tengah_di_parent(self, parent, 440, 620)
        self.after(20, lambda: _kunci_fokus(self))

        kotak = ctk.CTkFrame(self, fg_color=WARNA_KARTU, corner_radius=12)
        kotak.pack(fill="both", expand=True, padx=18, pady=18)

        ctk.CTkLabel(
            kotak, text="Daftar Akun ClassHunt", text_color=WARNA_TEKS,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(pady=(16, 4))
        ctk.CTkLabel(
            kotak,
            text="Min. 8 karakter, 1 huruf besar (A–Z), 1 angka, 1 simbol.\nSpasi boleh; huruf besar/kecil username dibedakan.",
            text_color=WARNA_SUBTEKS,
            font=ctk.CTkFont(size=11),
            justify="center",
        ).pack(pady=(0, 12), padx=14)

        self.ent_username = self._buat_input(kotak, "Username")
        self.ent_email = self._buat_input(kotak, "Email (boleh dipakai bersama)")
        self.ent_password = self._buat_input(kotak, "Password", show="*")
        self.ent_konfirmasi = self._buat_input(kotak, "Konfirmasi Password", show="*")

        self.var_lihat = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            kotak, text="Tampilkan password", variable=self.var_lihat,
            text_color=WARNA_SUBTEKS, command=self._toggle_password,
        ).pack(anchor="w", padx=28, pady=(4, 8))

        self.lbl_error = ctk.CTkLabel(
            kotak, text="", text_color=WARNA_ERROR, wraplength=360, justify="center"
        )
        self.lbl_error.pack(pady=(2, 8), padx=16)

        ctk.CTkButton(kotak, text="Buat Akun", width=220, command=self._submit).pack(pady=(0, 8))
        ctk.CTkButton(
            kotak, text="Batal", width=220, fg_color="transparent", border_width=1,
            command=self.destroy,
        ).pack(pady=(0, 14))

    def _buat_input(self, parent: Any, label: str, show: str = "") -> ctk.CTkEntry:
        ctk.CTkLabel(parent, text=label, text_color=WARNA_TEKS).pack(anchor="w", padx=28)
        ent = ctk.CTkEntry(parent, width=348, show=show)
        ent.pack(padx=28, pady=(2, 8))
        return ent

    def _toggle_password(self) -> None:
        simbol = "" if self.var_lihat.get() else "*"
        self.ent_password.configure(show=simbol)
        self.ent_konfirmasi.configure(show=simbol)

    def _submit(self) -> None:
        try:
            akun = self.auth.daftar(
                self.ent_username.get(),
                self.ent_email.get(),
                self.ent_password.get(),
                self.ent_konfirmasi.get(),
            )
        except UsernameSudahDigunakanError as exc:
            tampilkan_pesan(self.lbl_error, "")
            popup_pesan(self, "Username Sudah Digunakan", str(exc), warna_judul=WARNA_ERROR)
            return
        except AuthError as exc:
            tampilkan_pesan(self.lbl_error, str(exc))
            return
        except Exception as exc:
            tampilkan_pesan(self.lbl_error, f"Gagal menyimpan akun: {exc}")
            return

        parent_ref = self.parent_win
        callback = self.on_sukses
        self.destroy()
        popup_pesan(parent_ref, "Registrasi Berhasil", "Akun berhasil dibuat. Silakan login.")
        if callback is not None:
            callback(akun)


class DialogResetPassword(ctk.CTkToplevel):
    """Reset password lokal 2 tahap: username + email cocok -> form password baru."""

    def __init__(
        self,
        parent: Any,
        auth_service: AuthService,
        username_awal: str = "",
        on_sukses: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.parent_win = parent
        self.auth = auth_service
        self.on_sukses = on_sukses
        self._username_terverifikasi = ""
        self._email_terverifikasi = ""

        self.title("Reset Password")
        self.configure(fg_color=WARNA_BG)
        self.resizable(False, False)
        try:
            self.transient(parent)
        except Exception:
            pass
        _tengah_di_parent(self, parent, 430, 400)
        self.after(20, lambda: _kunci_fokus(self))

        self.kotak = ctk.CTkFrame(self, fg_color=WARNA_KARTU, corner_radius=12)
        self.kotak.pack(fill="both", expand=True, padx=18, pady=18)
        self._tampilkan_tahap_verifikasi(username_awal)

    def _bersihkan_kotak(self) -> None:
        for widget in self.kotak.winfo_children():
            widget.destroy()

    def _tampilkan_tahap_verifikasi(self, username_awal: str) -> None:
        self._bersihkan_kotak()
        ctk.CTkLabel(
            self.kotak, text="Reset Password", text_color=WARNA_TEKS,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(pady=(16, 4))
        ctk.CTkLabel(
            self.kotak,
            text="Masukkan username (persis) dan email terdaftar.\nTanpa kirim email — langsung ubah password lokal.",
            text_color=WARNA_SUBTEKS, font=ctk.CTkFont(size=11), justify="center",
        ).pack(pady=(0, 12), padx=14)

        ctk.CTkLabel(self.kotak, text="Username", text_color=WARNA_TEKS).pack(anchor="w", padx=28)
        self.ent_username = ctk.CTkEntry(self.kotak, width=338)
        self.ent_username.pack(padx=28, pady=(2, 8))
        if username_awal:
            self.ent_username.insert(0, username_awal)

        ctk.CTkLabel(self.kotak, text="Email", text_color=WARNA_TEKS).pack(anchor="w", padx=28)
        self.ent_email = ctk.CTkEntry(self.kotak, width=338)
        self.ent_email.pack(padx=28, pady=(2, 8))

        self.lbl_error = ctk.CTkLabel(
            self.kotak, text="", text_color=WARNA_ERROR, wraplength=350, justify="center"
        )
        self.lbl_error.pack(pady=(2, 8), padx=16)

        ctk.CTkButton(self.kotak, text="Verifikasi Akun", width=210, command=self._verifikasi).pack(pady=(0, 10))

    def _verifikasi(self) -> None:
        uname = self.ent_username.get()
        email = self.ent_email.get()
        try:
            self.auth.cek_reset_password(uname, email)
        except AuthError as exc:
            tampilkan_pesan(self.lbl_error, str(exc))
            return

        self._username_terverifikasi = uname
        self._email_terverifikasi = email
        self._tampilkan_tahap_password_baru()

    def _tampilkan_tahap_password_baru(self) -> None:
        self._bersihkan_kotak()
        _tengah_di_parent(self, self.parent_win, 430, 450)

        ctk.CTkLabel(
            self.kotak, text="Buat Password Baru", text_color=WARNA_TEKS,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(pady=(16, 4))
        ctk.CTkLabel(
            self.kotak,
            text=f"Akun terverifikasi: {self._username_terverifikasi.strip()}",
            text_color=WARNA_SUKSES, font=ctk.CTkFont(size=12),
        ).pack(pady=(0, 12))

        ctk.CTkLabel(self.kotak, text="Password Baru", text_color=WARNA_TEKS).pack(anchor="w", padx=28)
        self.ent_pw_baru = ctk.CTkEntry(self.kotak, width=338, show="*")
        self.ent_pw_baru.pack(padx=28, pady=(2, 8))

        ctk.CTkLabel(self.kotak, text="Konfirmasi Password Baru", text_color=WARNA_TEKS).pack(anchor="w", padx=28)
        self.ent_konfirmasi = ctk.CTkEntry(self.kotak, width=338, show="*")
        self.ent_konfirmasi.pack(padx=28, pady=(2, 6))

        self.var_lihat = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self.kotak, text="Tampilkan password", variable=self.var_lihat,
            text_color=WARNA_SUBTEKS, command=self._toggle_password,
        ).pack(anchor="w", padx=28, pady=(2, 6))

        self.lbl_error = ctk.CTkLabel(
            self.kotak, text="", text_color=WARNA_ERROR, wraplength=350, justify="center"
        )
        self.lbl_error.pack(pady=(2, 8), padx=16)

        ctk.CTkButton(self.kotak, text="Simpan Password Baru", width=210, command=self._simpan).pack(pady=(0, 12))

    def _toggle_password(self) -> None:
        simbol = "" if self.var_lihat.get() else "*"
        self.ent_pw_baru.configure(show=simbol)
        self.ent_konfirmasi.configure(show=simbol)

    def _simpan(self) -> None:
        try:
            self.auth.reset_password(
                self._username_terverifikasi,
                self._email_terverifikasi,
                self.ent_pw_baru.get(),
                self.ent_konfirmasi.get(),
            )
        except AuthError as exc:
            tampilkan_pesan(self.lbl_error, str(exc))
            return
        except Exception as exc:
            tampilkan_pesan(self.lbl_error, f"Gagal menyimpan password: {exc}")
            return

        parent_ref = self.parent_win
        uname = self._username_terverifikasi.strip()
        callback = self.on_sukses
        self.destroy()
        popup_pesan(parent_ref, "Berhasil", "Password berhasil diubah. Silakan login.")
        if callback is not None:
            callback(uname)


class DialogUbahPassword(ctk.CTkToplevel):
    """Dipasang pada tombol 'Ubah Password' di header Lobby."""

    def __init__(
        self,
        parent: Any,
        auth_service: AuthService,
        username_aktif: str,
    ) -> None:
        super().__init__(parent)
        self.parent_win = parent
        self.auth = auth_service
        self.username_aktif = username_aktif

        self.title("Ubah Password")
        self.configure(fg_color=WARNA_BG)
        self.resizable(False, False)
        try:
            self.transient(parent)
        except Exception:
            pass
        _tengah_di_parent(self, parent, 430, 470)
        self.after(20, lambda: _kunci_fokus(self))

        kotak = ctk.CTkFrame(self, fg_color=WARNA_KARTU, corner_radius=12)
        kotak.pack(fill="both", expand=True, padx=18, pady=18)

        ctk.CTkLabel(
            kotak, text="Ubah Password", text_color=WARNA_TEKS,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(pady=(16, 10))

        self.ent_lama = self._buat_input(kotak, "Password Lama")
        self.ent_baru = self._buat_input(kotak, "Password Baru")
        self.ent_konfirmasi = self._buat_input(kotak, "Konfirmasi Password Baru")

        self.var_lihat = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            kotak, text="Tampilkan password", variable=self.var_lihat,
            text_color=WARNA_SUBTEKS, command=self._toggle_password,
        ).pack(anchor="w", padx=28, pady=(2, 6))

        self.lbl_error = ctk.CTkLabel(
            kotak, text="", text_color=WARNA_ERROR, wraplength=350, justify="center"
        )
        self.lbl_error.pack(pady=(2, 8), padx=16)

        ctk.CTkButton(kotak, text="Simpan Perubahan", width=210, command=self._simpan).pack(pady=(0, 12))

    def _buat_input(self, parent: Any, label: str) -> ctk.CTkEntry:
        ctk.CTkLabel(parent, text=label, text_color=WARNA_TEKS).pack(anchor="w", padx=28)
        ent = ctk.CTkEntry(parent, width=338, show="*")
        ent.pack(padx=28, pady=(2, 8))
        return ent

    def _toggle_password(self) -> None:
        simbol = "" if self.var_lihat.get() else "*"
        self.ent_lama.configure(show=simbol)
        self.ent_baru.configure(show=simbol)
        self.ent_konfirmasi.configure(show=simbol)

    def _simpan(self) -> None:
        try:
            self.auth.ubah_password(
                self.username_aktif,
                self.ent_lama.get(),
                self.ent_baru.get(),
                self.ent_konfirmasi.get(),
            )
        except AuthError as exc:
            tampilkan_pesan(self.lbl_error, str(exc))
            return
        except Exception as exc:
            tampilkan_pesan(self.lbl_error, f"Gagal menyimpan password: {exc}")
            return

        parent_ref = self.parent_win
        self.destroy()
        popup_pesan(parent_ref, "Berhasil", "Password akun Anda telah diperbarui.")


class WidgetCariUndang(ctk.CTkFrame):
    """Pengganti dropdown 'Undang Teman' di Lobby (cocok persis case-sensitive).

    Callback on_undang(username) diharapkan mengembalikan (sukses: bool, pesan: str).
    """

    def __init__(
        self,
        parent: Any,
        auth_service: AuthService,
        on_undang: Callable[[str], tuple[bool, str]],
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self.auth = auth_service
        self.on_undang = on_undang

        baris = ctk.CTkFrame(self, fg_color="transparent")
        baris.pack(fill="x")

        self.entry_username = ctk.CTkEntry(
            baris, placeholder_text="Ketik username teman (persis)..."
        )
        self.entry_username.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_username.bind("<Return>", lambda _e: self._tangani_undang())

        ctk.CTkButton(baris, text="Undang", width=95, command=self._tangani_undang).pack(side="right")

        self.lbl_status = ctk.CTkLabel(
            self, text="", text_color=WARNA_SUBTEKS, font=ctk.CTkFont(size=12), anchor="w",
            justify="left", wraplength=320,
        )
        self.lbl_status.pack(fill="x", pady=(4, 0))

    def _tangani_undang(self) -> None:
        query = self.entry_username.get().strip()
        if not query:
            tampilkan_pesan(self.lbl_status, "Masukkan username teman terlebih dahulu.")
            return

        akun = self.auth.cari_pemain_persis(query)
        if akun is None:
            if self.auth.ada_hanya_beda_kapital(query):
                pesan = "Username tidak ditemukan (perhatikan huruf besar/kecil)."
            else:
                pesan = "Username tidak ditemukan."
            tampilkan_pesan(self.lbl_status, pesan)
            return

        ok, pesan = self.on_undang(query)
        tampilkan_pesan(self.lbl_status, pesan, "sukses" if ok else "salah")
        if ok:
            self.entry_username.delete(0, "end")