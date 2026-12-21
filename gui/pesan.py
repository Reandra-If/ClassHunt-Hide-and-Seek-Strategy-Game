"""Gaya pesan status: kesalahan dibuat mencolok agar beda dari info biasa."""
from gui import tema

_GAYA = {  # jenis: (ikon, latar, warna teks)
    "salah": ("✖  ", "#6B1D27", "#FFE1E1"),
    "sukses": ("✔  ", "#14392A", "#7EE8B4"),
    "info": ("", "transparent", tema.MUTED),
}


def tampilkan_pesan(label, teks: str, jenis: str = "salah"):
    """Isi `label` dengan pesan bergaya; teks kosong menghapus kotaknya."""
    ikon, latar, warna = _GAYA[jenis if teks else "info"]
    label.configure(text=f"{ikon}{teks}" if teks else "", fg_color=latar,
                    text_color=warna, corner_radius=8)
