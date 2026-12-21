"""Dialog riwayat session pemain: session yang berjalan dan yang sudah selesai."""
from __future__ import annotations

import customtkinter as ctk

from gui import tema
from gui.header_halaman import buat_header

WARNA_TEKS = tema.TEXT


def _baris_map(kartu, nomor: int, nama: str, hasil: dict | None, aktif: bool):
    baris = ctk.CTkFrame(kartu, fg_color=tema.PANEL_DEEP, corner_radius=8)
    baris.grid_columnconfigure(1, weight=1)
    ctk.CTkLabel(baris, text=f"{nomor}. {nama}", text_color=WARNA_TEKS, anchor="w",
                 font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=0, padx=(10, 8), pady=6, sticky="w")
    if hasil is None:
        teks, warna = ("Giliran berikutnya", tema.ACCENT) if aktif else ("Belum dimainkan", tema.FAINT)
        ctk.CTkLabel(baris, text=teks, text_color=warna, anchor="e",
                     font=ctk.CTkFont(size=12)).grid(row=0, column=1, padx=10, sticky="e")
    else:
        menang = hasil["menang"]
        ctk.CTkLabel(
            baris, text="MENANG" if menang else "KALAH", corner_radius=6, padx=8,
            text_color=tema.OK if menang else tema.DANGER,
            fg_color="#14392A" if menang else "#4A1F27",
            font=ctk.CTkFont(size=11, weight="bold"),
        ).grid(row=0, column=1, padx=6, sticky="e")
        ctk.CTkLabel(
            baris, anchor="e", text_color=tema.MUTED, font=ctk.CTkFont(size=11),
            text=f"{hasil['peran'].title()} · {hasil['poin_rank']:+} poin · +{hasil['koin']} koin · +{hasil['xp']} XP",
        ).grid(row=0, column=2, padx=(0, 10), sticky="e")
    return baris


def _kartu_session(parent, ringkasan: dict, aktif: bool):
    kartu = ctk.CTkFrame(parent, corner_radius=12, border_width=1,
                         border_color=tema.ACCENT if aktif else tema.BORDER_SOFT)
    kartu.grid_columnconfigure(0, weight=1, minsize=720)
    judul = f"Session #{ringkasan['nomor']}"
    ctk.CTkLabel(kartu, text=judul + ("  ·  sedang berjalan" if aktif else ""), anchor="w",
                 text_color=tema.ACCENT if aktif else tema.BRIGHT,
                 font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, padx=12, pady=(10, 0), sticky="w")
    hasil, maps = ringkasan["hasil"], ringkasan["maps"]
    if aktif:
        ringkas = f"{len(hasil)}/{len(maps)} map dimainkan · {ringkasan['kemenangan']} menang · rank awal {ringkasan['rank_awal']}"
    else:
        ringkas = (f"{ringkasan['kemenangan']}/{len(maps)} menang · {ringkasan['rank_awal']} → {ringkasan['rank_akhir']}"
                   f" · bonus +{ringkasan['bonus_koin']} koin, +{ringkasan['bonus_xp']} XP")
    ctk.CTkLabel(kartu, text=ringkas, anchor="w", text_color=tema.MUTED,
                 font=ctk.CTkFont(size=12)).grid(row=1, column=0, padx=12, pady=(0, 6), sticky="w")
    for i, nama in enumerate(maps):
        _baris_map(kartu, i + 1, nama, hasil[i] if i < len(hasil) else None, aktif and i == len(hasil)).grid(
            row=2 + i, column=0, padx=10, pady=(0, 5 if i < len(maps) - 1 else 10), sticky="ew")
    return kartu


class RiwayatSessionPage(ctk.CTkFrame):
    def __init__(self, master, get_user, on_back) -> None:
        super().__init__(master, fg_color="transparent")
        self.get_user = get_user
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        _, self.subjudul = buat_header(self, "📜", "Riwayat Session", "", on_back)
        self.daftar = ctk.CTkScrollableFrame(self)  # warna dari tema_classhunt.json
        self.daftar.grid(row=1, column=0, padx=14, pady=(4, 14), sticky="nsew")
        self.daftar.grid_columnconfigure(0, weight=1)

    def on_show(self) -> None:
        user = self.get_user()
        if user is None:
            return
        for anak in self.daftar.winfo_children():
            anak.destroy()
        selesai = list(reversed(user.riwayat_sesi))
        menang = sum(s["kemenangan"] for s in selesai)
        total = sum(len(s["maps"]) for s in selesai)
        self.subjudul.configure(
            text=f"{user.nickname} · {len(selesai)} session selesai · {menang}/{total} map dimenangkan"
            if selesai else f"{user.nickname} · belum ada session yang selesai")
        baris = 0
        sesi = user.sesi
        if sesi is not None and not sesi.selesai:
            _kartu_session(self.daftar, sesi.ringkasan(str(user.rank_system)), True).grid(
                row=baris, column=0, padx=4, pady=6)
            baris += 1
        for ringkasan in selesai:
            _kartu_session(self.daftar, ringkasan, False).grid(row=baris, column=0, padx=4, pady=6)
            baris += 1
        if not selesai:
            ctk.CTkLabel(self.daftar, text="Selesaikan ketiga map dalam satu session untuk\nmelihat ringkasannya di sini.",
                         text_color=tema.FAINT, justify="center").grid(row=baris, column=0, pady=24)
