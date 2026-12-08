"""Tema visual ClassHunt — hitam + biru dongker.

Semua halaman GUI memakai token di sini supaya warnanya konsisten
(sama dengan desain prototipe HTML: desain-login/desain-lobby ClassHunt).
Halaman hanya boleh mengimpor modul ini, bukan mengubahnya.
"""

# ---------- warna dasar (token dari desain HTML) ----------
BG = "#070D1F"            # dasar hitam-navy
BG_DEEP = "#05080F"       # blok lebih hitam
PANEL = "#0F1A3A"         # panel dongker
PANEL_DEEP = "#0B1226"
BORDER = "#24325E"
BORDER_SOFT = "#1A2748"
TEXT = "#EAF0FF"
MUTED = "#8FA0CC"
FAINT = "#66779F"
ACCENT = "#5CC8FF"        # aksen biru terang
ACCENT_DIM = "#2F4C9A"
BRIGHT = "#EEF5FF"
AMBER = "#FFB020"         # logo & penanda hunter
DANGER = "#FF8A8A"
OK = "#62D9A8"
WHITE = "#FFFFFF"
ON_WHITE = "#0A1128"      # teks di atas tombol putih
HOVER_PANEL = "#16224A"   # panel saat di-hover
GELAP = ("#a22931", "#ff8c86")      # pasangan pesan gagal
HIJAU = ("#1a6c40", "#54d18a")      # pasangan pesan sukses


def _campur(depan: str, belakang: str, alpha: float) -> str:
    """Campur dua warna hex; alpha=0 -> belakang, alpha=1 -> depan."""
    f = [int(depan[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(belakang[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(a * alpha + c * (1 - alpha)) for a, c in zip(f, b))


# ---------- lencana tier rank (fg, bg) ----------
# warna dasar tiap tier, ditumpuk tipis di atas PANEL agar nyaman dibaca
_DASAR_TIER = {
    "BRONZE": "#C98A4B",
    "SILVER": "#C9D4E4",
    "GOLD": "#FFC53D",
    "PLATINUM": "#6FD6FF",
    "DIAMOND": "#8FB4FF",
}


def warna_tier(tier_name: str) -> tuple[str, str]:
    """Warna (teks, latar) lencana untuk nama tier, mis. 'GOLD'."""
    dasar = _DASAR_TIER.get(str(tier_name).upper(), MUTED)
    return dasar, _campur(dasar, PANEL, 0.16)


def warna_aksen(nama: str) -> str:
    """Warna aksen stabil untuk satu nama (item/peran) — meniru palet katalog."""
    palet = ("#4c8dff", "#a06bff", "#ff7a59", "#2fbf8f", "#f5b83d", "#ef5da8", "#35b8d6")
    return palet[sum(ord(c) for c in str(nama)) % len(palet)]


# ---------- font (tutorial bab "fonts") ----------
# Family dicoba berurutan; yang pertama tersedia dipakai. Segoe UI untuk Windows,
# Helvetica sebagai jaring pengaman X11 murni.
KANDIDAT_FONT = ("Segoe UI", "Roboto", "SF Pro Text", "Noto Sans", "DejaVu Sans", "Helvetica")


def pastikan_familia(app) -> str:
    """Ganti family tema ke font yang benar-benar ada di sistem ini.

    Dipanggil di awal App sebelum widget dibuat. Tanpa ini, sistem tanpa
    Roboto/Segoe UI (mis. X11 murni) jatuh ke font bitmap "fixed" yang
    merender semua ukuran huruf salah. Kunci CTkFont di ThemeManager sudah
    diratakan per-OS saat set_default_color_theme(), jadi cukup ubah
    kunci "family" yang datar.
    """
    import tkinter.font as tkfont

    import customtkinter as _ctk

    ada = {f.lower(): f for f in tkfont.families(app)}
    for kandidat in KANDIDAT_FONT:
        asli = ada.get(kandidat.lower())
        if asli is not None:
            _ctk.ThemeManager.theme["CTkFont"]["family"] = asli
            return asli
    return "Roboto"
