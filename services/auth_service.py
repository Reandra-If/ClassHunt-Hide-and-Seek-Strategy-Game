from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from typing import Any, Callable

TIER_RANK: tuple[str, ...] = ("Bronze", "Silver", "Gold", "Platinum", "Diamond")
PASSWORD_DUMMY_DEFAULT = "ClassHunt1*"
DOMAIN_EMAIL_DUMMY = "classhunt.local"
ITERASI_PBKDF2 = 100_000
BATAS_USERNAME = 24


class AuthError(ValueError):
    """Kesalahan dasar autentikasi dan manajemen akun."""


class UsernameSudahDigunakanError(AuthError):
    """Muncul saat username persis (case-sensitive) sudah terdaftar."""


class PasswordTidakValidError(AuthError):
    """Muncul saat password tidak memenuhi aturan keamanan."""


class EmailTidakValidError(AuthError):
    """Muncul saat format email kosong atau tidak sah."""


class AkunTidakDitemukanError(AuthError):
    """Muncul saat username tidak ada di data pemain."""


class PasswordSalahError(AuthError):
    """Muncul saat password tidak cocok."""


class VerifikasiResetGagalError(AuthError):
    """Muncul saat pasangan username dan email tidak cocok."""


def normalisasi_username(username: str) -> str:
    """Rapikan spasi di tepi, pertahankan spasi tengah dan huruf besar/kecil."""
    return username.strip()


def normalisasi_email(email: str) -> str:
    """Rapikan email (email boleh dipakai bersama oleh beberapa akun)."""
    return email.strip().lower()


def buat_email_dummy(username: str) -> str:
    """Buat email dummy per akun, mis. 'Reandra Budi' -> 'reandra.budi@classhunt.local'."""
    slug = re.sub(r"[^a-z0-9]+", ".", username.strip().lower()).strip(".")
    if not slug:
        slug = "pemain"
    return f"{slug}@{DOMAIN_EMAIL_DUMMY}"


def validasi_email(email: str) -> str:
    bersih = normalisasi_email(email)
    if not bersih or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", bersih):
        raise EmailTidakValidError("Format email tidak valid.")
    return bersih


def validasi_password(password: str) -> list[str]:
    """Kembalikan daftar syarat yang belum terpenuhi (kosong berarti valid).

    Spasi tetap diperbolehkan di password, tetapi tidak dihitung sebagai
    karakter khusus. Contoh valid: 'Reandra1234*'.
    """
    kurang: list[str] = []
    if len(password) < 8:
        kurang.append("minimal 8 karakter")
    if not re.search(r"[A-Z]", password):
        kurang.append("minimal 1 huruf besar (A-Z)")
    if not re.search(r"[0-9]", password):
        kurang.append("minimal 1 angka (0-9)")
    if not re.search(r"[^A-Za-z0-9\s]", password):
        kurang.append("minimal 1 karakter khusus (mis. *, !, @, #)")
    return kurang


def pastikan_password_valid(password: str) -> None:
    kurang = validasi_password(password)
    if kurang:
        raise PasswordTidakValidError("Password wajib: " + ", ".join(kurang) + ".")


def hash_password(password: str, iterasi: int = ITERASI_PBKDF2) -> str:
    salt_hex = secrets.token_hex(16)
    digest_hex = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        iterasi,
    ).hex()
    return f"pbkdf2_sha256${iterasi}${salt_hex}${digest_hex}"


def verifikasi_password(password: str, stored_hash: str) -> bool:
    if not stored_hash or not isinstance(stored_hash, str):
        return False
    bagian = stored_hash.split("$")
    if len(bagian) != 4 or bagian[0] != "pbkdf2_sha256":
        return False
    try:
        iterasi = int(bagian[1])
        salt_bytes = bytes.fromhex(bagian[2])
        expected_hex = bagian[3]
    except ValueError:
        return False
    if iterasi <= 0:
        return False
    actual_hex = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_bytes,
        iterasi,
    ).hex()
    return hmac.compare_digest(actual_hex, expected_hex)


class AuthService:
    """Layanan login, daftar, reset lokal, ubah password, dan pencarian akun.

    Terhubung ke storage.py lewat dua callback:
    - muat_daftar() -> list[dict[str, Any]]
    - simpan_daftar(daftar) -> None
    """

    def __init__(
        self,
        muat_daftar: Callable[[], list[dict[str, Any]]],
        simpan_daftar: Callable[[list[dict[str, Any]]], None],
        field_username: str = "nickname",
        field_email: str = "email",
        field_password_hash: str = "password_hash",
        password_dummy: str = PASSWORD_DUMMY_DEFAULT,
        buat_record_baru: Callable[[str], dict[str, Any]] | None = None,
    ) -> None:
        self.muat_daftar = muat_daftar
        self.simpan_daftar = simpan_daftar
        self.field_username = field_username
        self.field_email = field_email
        self.field_password_hash = field_password_hash
        self.password_dummy = password_dummy
        self.buat_record_baru = buat_record_baru

    def _cari_index(self, daftar: list[dict[str, Any]], username: str) -> int | None:
        target = normalisasi_username(username)
        for idx, akun in enumerate(daftar):
            nama_akun = normalisasi_username(str(akun.get(self.field_username, "")))
            if nama_akun == target:
                return idx
        return None

    def lengkapi_kredensial_lama(self, akun: dict[str, Any]) -> bool:
        """Lengkapi email & password_hash dummy untuk akun lama tanpa menghapus progres."""
        diubah = False
        username = normalisasi_username(str(akun.get(self.field_username, "")))
        if not str(akun.get(self.field_email, "") or "").strip():
            akun[self.field_email] = buat_email_dummy(username)
            diubah = True
        if not str(akun.get(self.field_password_hash, "") or "").strip():
            akun[self.field_password_hash] = hash_password(self.password_dummy)
            diubah = True
        return diubah

    def login(self, username: str, password: str) -> dict[str, Any]:
        uname = normalisasi_username(username)
        if not uname:
            raise AuthError("Username wajib diisi.")
        if not password:
            raise AuthError("Password wajib diisi.")

        daftar = self.muat_daftar()
        idx = self._cari_index(daftar, uname)
        if idx is None:
            raise AkunTidakDitemukanError("Username tidak ditemukan.")

        akun = daftar[idx]
        if self.lengkapi_kredensial_lama(akun):
            self.simpan_daftar(daftar)

        if not verifikasi_password(password, str(akun.get(self.field_password_hash, ""))):
            raise PasswordSalahError("Password salah.")
        return akun

    def daftar(
        self,
        username: str,
        email: str,
        password: str,
        konfirmasi: str,
    ) -> dict[str, Any]:
        uname = normalisasi_username(username)
        if not uname:
            raise AuthError("Username wajib diisi.")

        daftar = self.muat_daftar()
        if self._cari_index(daftar, uname) is not None:
            raise UsernameSudahDigunakanError("Username akun telah digunakan")

        email_norm = validasi_email(email)
        pastikan_password_valid(password)
        if password != konfirmasi:
            raise PasswordTidakValidError("Konfirmasi password tidak cocok.")

        if self.buat_record_baru is not None:
            akun = dict(self.buat_record_baru(uname))
        else:
            akun = {
                self.field_username: uname,
                "rank": TIER_RANK[0],
                "poin_rank": 0,
                "koin": 0,
                "xp": 0,
                "menang": 0,
                "kalah": 0,
                "inventaris": {},
                "riwayat_peran": [],
            }

        akun[self.field_username] = uname
        akun[self.field_email] = email_norm
        akun[self.field_password_hash] = hash_password(password)

        daftar.append(akun)
        self.simpan_daftar(daftar)
        return akun

    def cek_reset_password(self, username: str, email: str) -> dict[str, Any]:
        """Langkah 1 lupa password lokal: cocokkan username (case-sensitive) + email."""
        uname = normalisasi_username(username)
        if not uname or not email.strip():
            raise VerifikasiResetGagalError("Username dan email wajib diisi.")
        email_norm = normalisasi_email(email)

        daftar = self.muat_daftar()
        idx = self._cari_index(daftar, uname)
        if idx is None:
            raise VerifikasiResetGagalError("Username dan email tidak cocok.")

        akun = daftar[idx]
        if self.lengkapi_kredensial_lama(akun):
            self.simpan_daftar(daftar)

        email_akun = normalisasi_email(str(akun.get(self.field_email, "")))
        if email_akun != email_norm:
            raise VerifikasiResetGagalError("Username dan email tidak cocok.")
        return akun

    def reset_password(
        self,
        username: str,
        email: str,
        password_baru: str,
        konfirmasi: str,
    ) -> dict[str, Any]:
        """Langkah 2 lupa password lokal: simpan hash password baru setelah terverifikasi."""
        uname = normalisasi_username(username)
        email_norm = normalisasi_email(email)

        daftar = self.muat_daftar()
        idx = self._cari_index(daftar, uname)
        if idx is None:
            raise VerifikasiResetGagalError("Username dan email tidak cocok.")

        akun = daftar[idx]
        self.lengkapi_kredensial_lama(akun)
        if normalisasi_email(str(akun.get(self.field_email, ""))) != email_norm:
            raise VerifikasiResetGagalError("Username dan email tidak cocok.")

        pastikan_password_valid(password_baru)
        if password_baru != konfirmasi:
            raise PasswordTidakValidError("Konfirmasi password tidak cocok.")

        akun[self.field_password_hash] = hash_password(password_baru)
        self.simpan_daftar(daftar)
        return akun

    def ubah_password(
        self,
        username: str,
        password_lama: str,
        password_baru: str,
        konfirmasi: str,
    ) -> dict[str, Any]:
        """Ubah password untuk pemain yang sudah login (wajib password lama)."""
        uname = normalisasi_username(username)
        daftar = self.muat_daftar()
        idx = self._cari_index(daftar, uname)
        if idx is None:
            raise AkunTidakDitemukanError("Username tidak ditemukan.")

        akun = daftar[idx]
        if self.lengkapi_kredensial_lama(akun):
            self.simpan_daftar(daftar)

        if not verifikasi_password(password_lama, str(akun.get(self.field_password_hash, ""))):
            raise PasswordSalahError("Password lama salah.")

        pastikan_password_valid(password_baru)
        if password_baru != konfirmasi:
            raise PasswordTidakValidError("Konfirmasi password tidak cocok.")

        akun[self.field_password_hash] = hash_password(password_baru)
        self.simpan_daftar(daftar)
        return akun

    def validasi_username_baru(self, username_lama: str, username_baru: str) -> str:
        """Periksa username baru (case-sensitive, seperti saat daftar) dan kembalikan bentuk rapinya."""
        baru = normalisasi_username(username_baru)
        if not baru:
            raise AuthError("Username wajib diisi.")
        if len(baru) > BATAS_USERNAME:
            raise AuthError(f"Username maksimal {BATAS_USERNAME} karakter.")
        if baru == normalisasi_username(username_lama):
            raise AuthError("Username baru sama dengan username sekarang.")
        if self._cari_index(self.muat_daftar(), baru) is not None:
            raise UsernameSudahDigunakanError("Username akun telah digunakan")
        return baru

    def cari_pemain_persis(self, username: str) -> dict[str, Any] | None:
        """Pencarian exact case-sensitive untuk fitur Undang Teman di Lobby."""
        uname = normalisasi_username(username)
        if not uname:
            return None
        daftar = self.muat_daftar()
        idx = self._cari_index(daftar, uname)
        return daftar[idx] if idx is not None else None

    def ada_hanya_beda_kapital(self, username: str) -> bool:
        """Membantu memberi pesan saran bila user salah huruf besar/kecil."""
        target = normalisasi_username(username)
        if not target:
            return False
        daftar = self.muat_daftar()
        for akun in daftar:
            nama_akun = normalisasi_username(str(akun.get(self.field_username, "")))
            if nama_akun != target and nama_akun.lower() == target.lower():
                return True
        return False