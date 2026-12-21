"""Header seragam untuk halaman penuh (Pengaturan, Riwayat Session) dengan tombol kembali ke lobby."""
import customtkinter as ctk

from gui import tema


def buat_header(halaman, ikon: str, judul: str, subjudul: str, on_back, label_back="← Kembali ke Lobby"):
    header = ctk.CTkFrame(halaman, corner_radius=16, border_width=1, border_color=tema.BORDER_SOFT)
    header.grid(row=0, column=0, padx=20, pady=(16, 8), sticky="ew")
    header.grid_columnconfigure(1, weight=1)
    ctk.CTkLabel(header, text=ikon, font=ctk.CTkFont(size=30)).grid(
        row=0, column=0, rowspan=2, padx=(18, 6), pady=12)
    ctk.CTkLabel(header, text=judul, font=ctk.CTkFont(size=22, weight="bold"),
                 text_color=tema.BRIGHT, anchor="w").grid(row=0, column=1, pady=(12, 0), sticky="sw")
    sub = ctk.CTkLabel(header, text=subjudul, text_color=tema.MUTED, anchor="w",
                       font=ctk.CTkFont(size=12))
    sub.grid(row=1, column=1, pady=(0, 12), sticky="nw")
    ctk.CTkButton(
        header, text=label_back, command=on_back, height=38, corner_radius=19,
        fg_color="transparent", border_width=1, border_color=tema.BORDER,
        text_color=tema.MUTED, hover_color=tema.HOVER_PANEL,
        font=ctk.CTkFont(size=13, weight="bold"),
    ).grid(row=0, column=2, rowspan=2, padx=(0, 16), pady=12)
    return header, sub
