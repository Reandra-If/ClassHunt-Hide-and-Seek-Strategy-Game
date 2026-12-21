import tkinter as tk

import customtkinter as ctk

from gui import tema
from gui.gambar import muat_gambar
from gui.tombol_musik import TombolMusik
from models.item_models import Item, KatalogItem


class TokoPage(ctk.CTkFrame):
    """Toko item (desain baru): kartu ber-aksen, pip level, chip cooldown,
    tombol beli hijau / upgrade amber, dan status transaksi sementara."""

    def __init__(self, master, get_user, on_buy, on_upgrade, on_back, musik=None):
        super().__init__(master, fg_color="transparent")
        self.get_user = get_user
        self.on_buy = on_buy
        self.on_upgrade = on_upgrade
        self.baris = {}
        self._musik = musik
        self._toast_job = None
        self.level_maks = len(Item.BIAYA_UPGRADE)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._buat_header(on_back)
        self._buat_daftar()

        self.status = ctk.CTkLabel(
            self, text="", corner_radius=10, anchor="w", height=36,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.status.grid(row=2, column=0, padx=24, pady=(6, 16), sticky="ew")
        self.status.grid_remove()

    # ---------- susun tampilan ----------
    def _buat_header(self, on_back):
        header = ctk.CTkFrame(self, corner_radius=16, border_width=1,
                              border_color=tema.BORDER_SOFT)
        header.grid(row=0, column=0, padx=20, pady=(16, 8), sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(header, text="🛒", font=ctk.CTkFont(size=30)).grid(
            row=0, column=0, rowspan=2, padx=(18, 6), pady=12,
        )
        ctk.CTkLabel(
            header, text="Toko Item", font=ctk.CTkFont(size=22, weight="bold"),
            text_color=tema.BRIGHT, anchor="w",
        ).grid(row=0, column=1, pady=(12, 0), sticky="sw")
        ctk.CTkLabel(
            header, text="Beli item baru atau tingkatkan levelnya",
            text_color=tema.MUTED, anchor="w", font=ctk.CTkFont(size=12),
        ).grid(row=1, column=1, pady=(0, 12), sticky="nw")

        self.saldo = ctk.CTkLabel(
            header, text="", corner_radius=18, fg_color=tema.PANEL_DEEP,
            text_color=tema.AMBER, font=ctk.CTkFont(size=14, weight="bold"),
            padx=14, pady=6, border_width=1, border_color=tema.BORDER_SOFT,
        )
        self.saldo.grid(row=0, column=2, rowspan=2, padx=8, pady=12)

        ctk.CTkButton(
            header, text="← Kembali ke Lobby", command=on_back, height=38,
            corner_radius=19, fg_color="transparent", border_width=1,
            border_color=tema.BORDER, text_color=tema.MUTED,
            hover_color=tema.HOVER_PANEL,
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=3, rowspan=2, padx=(0, 16 if self._musik is None else 8), pady=12)
        if self._musik is not None:
            self.tombol_musik = TombolMusik(header, self._musik)
            self.tombol_musik.grid(row=0, column=4, rowspan=2, padx=(0, 16), pady=12)

    def _buat_daftar(self):
        daftar = ctk.CTkScrollableFrame(self)  # warna dari tema_classhunt.json
        daftar.grid(row=1, column=0, padx=14, pady=4, sticky="nsew")
        daftar.grid_columnconfigure(0, weight=1)

        for i, (nama, item) in enumerate(KatalogItem.SEMUA.items()):
            self.baris[nama] = self._buat_kartu(daftar, i, nama, item)

    def _buat_kartu(self, parent, i, nama, item):
        aksen = tema.warna_aksen(item.PERAN)

        kartu = ctk.CTkFrame(parent, corner_radius=14, border_width=1,
                             border_color=tema.BORDER_SOFT)
        kartu.grid(row=i, column=0, padx=6, pady=6, sticky="ew")
        kartu.grid_columnconfigure(1, weight=1)

        ilustrasi = muat_gambar(kartu, nama.lower().replace(" ", "-"), skala=2)
        pratinjau = tk.Label(kartu, image=ilustrasi, bd=0, bg=tema.PANEL_DEEP,
                             highlightthickness=1, highlightbackground=aksen)
        pratinjau.image = ilustrasi
        pratinjau.grid(row=0, column=0, rowspan=4, padx=(14, 0), pady=12)

        judul = ctk.CTkFrame(kartu, fg_color="transparent")
        judul.grid(row=0, column=1, padx=(14, 8), pady=(12, 0), sticky="w")
        ctk.CTkLabel(judul, text=nama, font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=tema.BRIGHT).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            judul, text=item.PERAN.upper(), corner_radius=8, fg_color=aksen,
            text_color="white", font=ctk.CTkFont(size=10, weight="bold"), padx=8, pady=1,
        ).grid(row=0, column=1, padx=(10, 0), sticky="w")

        ctk.CTkLabel(
            kartu, text=item.EFEK, anchor="w", justify="left", wraplength=430,
            text_color=tema.MUTED, font=ctk.CTkFont(size=12),
        ).grid(row=1, column=1, padx=(14, 8), pady=(2, 0), sticky="w")

        level_frame = ctk.CTkFrame(kartu, fg_color="transparent")
        level_frame.grid(row=2, column=1, padx=(14, 8), pady=(8, 0), sticky="w")
        pips = []
        for k in range(max(self.level_maks, 1)):
            pip = ctk.CTkFrame(level_frame, width=26, height=8, corner_radius=4,
                               fg_color=tema.BORDER_SOFT, border_width=0)
            pip.grid(row=0, column=k, padx=(0, 4))
            pips.append(pip)
        teks_level = ctk.CTkLabel(level_frame, text="", font=ctk.CTkFont(size=12, weight="bold"),
                                  text_color=aksen)
        teks_level.grid(row=0, column=len(pips), padx=(8, 0))

        chips = ctk.CTkFrame(kartu, fg_color="transparent")
        chips.grid(row=3, column=1, padx=(14, 8), pady=(8, 12), sticky="w")
        chip_cd = ctk.CTkLabel(
            chips, text="", corner_radius=8, fg_color=tema.PANEL_DEEP,
            text_color=tema.MUTED, font=ctk.CTkFont(size=11), padx=10, pady=2,
        )
        chip_cd.grid(row=0, column=0, padx=(0, 6))
        chip_spesial = ctk.CTkLabel(
            chips, text="", corner_radius=8, fg_color=tema.PANEL_DEEP,
            text_color=tema.ACCENT, font=ctk.CTkFont(size=11), padx=10, pady=2,
        )
        chip_spesial.grid(row=0, column=1)

        tombol = ctk.CTkButton(
            kartu, width=170, height=44, corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda n=nama: self._transaksi(n),
        )
        tombol.grid(row=0, column=2, rowspan=4, padx=14, pady=12)

        def masuk(_e, k=kartu):
            k.configure(fg_color=tema.HOVER_PANEL)

        def keluar(_e, k=kartu):
            k.configure(fg_color=tema.PANEL)

        kartu.bind("<Enter>", masuk)
        kartu.bind("<Leave>", keluar)

        info = {"pips": pips, "teks_level": teks_level, "chip_cd": chip_cd,
                "chip_spesial": chip_spesial, "aksen": aksen}
        return info, tombol

    # ---------- siklus halaman ----------
    def on_show(self):
        self._sembunyikan_status()
        self._refresh()

    def _refresh(self):
        user = self.get_user()
        self.saldo.configure(text=f"🪙  {user.koin} koin")

        for nama, item in KatalogItem.SEMUA.items():
            info, tombol = self.baris[nama]
            level = user.inventaris.get(nama)
            level_preview = level if level is not None else 0
            cooldown = item.cooldown_di(level_preview)
            cooldown_spesial = item.cooldown_di(level_preview, item.MAP_SPECIALTY)

            terisi = level if level is not None else 0
            for k, pip in enumerate(info["pips"]):
                pip.configure(fg_color=info["aksen"] if k < terisi else tema.BORDER_SOFT)

            if level is None:
                info["teks_level"].configure(text="Belum dimiliki", text_color=tema.FAINT)
            elif level >= self.level_maks:
                info["teks_level"].configure(
                    text=f"Level {level} · MAX", text_color=info["aksen"],
                )
            else:
                info["teks_level"].configure(text=f"Level {level}", text_color=info["aksen"])

            info["chip_cd"].configure(text=f"⏱ Cooldown {cooldown} tick")
            info["chip_spesial"].configure(
                text=f"★ {item.MAP_SPECIALTY} · {cooldown_spesial} tick",
            )

            if level is None:
                harga = item.HARGA
                mampu = user.koin >= harga
                tombol.configure(
                    text=f"Beli · {harga} 🪙", state="normal",
                    fg_color="#1F8B4C" if mampu else "#3A3F4C",
                    hover_color="#176B3A" if mampu else "#3A3F4C",
                    text_color="white",
                )
            elif level < self.level_maks:
                harga = Item.BIAYA_UPGRADE[level]
                mampu = user.koin >= harga
                tombol.configure(
                    text=f"⬆ Upgrade · {harga} 🪙", state="normal",
                    fg_color=tema.AMBER if mampu else "#3A3F4C",
                    hover_color="#D4850F" if mampu else "#3A3F4C",
                    text_color=tema.ON_WHITE if mampu else "white",
                )
            else:
                tombol.configure(
                    text="✔ Level maksimum", state="disabled",
                    fg_color="#3A3F4C", text_color_disabled="white",
                )

    def _transaksi(self, nama):
        aksi = self.on_upgrade if nama in self.get_user().inventaris else self.on_buy
        ok, pesan = aksi(nama)
        if ok and self._musik is not None:
            self._musik.koin()
        self._tampilkan_status(pesan, ok)
        self._refresh()

    def _tampilkan_status(self, pesan, ok):
        ikon = "✔" if ok else "✖"
        self.status.configure(
            text=f"  {ikon}  {pesan}",
            fg_color="#1C3B2C" if ok else "#442425",
            text_color=tema.HIJAU[1] if ok else tema.GELAP[1],
        )
        self.status.grid()
        if self._toast_job is not None:
            self.after_cancel(self._toast_job)
        self._toast_job = self.after(4000, self._sembunyikan_status)

    def _sembunyikan_status(self):
        if self._toast_job is not None:
            self.after_cancel(self._toast_job)
            self._toast_job = None
        self.status.grid_remove()
