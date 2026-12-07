import customtkinter as ctk

from models.item_models import Item, KatalogItem


PALET_AKSEN = [
    "#4c8dff", "#a06bff", "#ff7a59", "#2fbf8f", "#f5b83d", "#ef5da8", "#35b8d6",
]

WARNA_KARTU = ("#f4f5f8", "#23262e")
WARNA_KARTU_HOVER = ("#e9ecf3", "#2b2f39")
WARNA_CHIP = ("#e1e4ec", "#323744")
WARNA_TEKS_REDUP = ("#5b6272", "#9aa3b5")
WARNA_PIP_KOSONG = ("#cfd3de", "#3a3f4c")

EMAS = ("#d99a00", "#ffc93c")
HIJAU = ("#1f9d5b", "#2fbf7a")
HIJAU_HOVER = ("#17814a", "#259e63")
AMBER = ("#e0860b", "#f09a1e")
AMBER_HOVER = ("#bf7109", "#d4850f")
ABU = ("#9aa0ae", "#4a4f5c")


def warna_peran(peran):
    return PALET_AKSEN[sum(ord(c) for c in str(peran)) % len(PALET_AKSEN)]


class TokoPage(ctk.CTkFrame):
    def __init__(self, master, get_user, on_buy, on_upgrade, on_back):
        super().__init__(master, fg_color="transparent")
        self.get_user = get_user
        self.on_buy = on_buy
        self.on_upgrade = on_upgrade
        self.baris = {}
        self._toast_job = None
        self.level_maks = len(Item.BIAYA_UPGRADE)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._buat_header(on_back)
        self._buat_daftar()

        
        self.status = ctk.CTkLabel(
            self, text="", corner_radius=10, anchor="w",
            font=ctk.CTkFont(size=13, weight="bold"), height=36,
        )
        self.status.grid(row=2, column=0, padx=24, pady=(6, 16), sticky="ew")
        self.status.grid_remove()

    
    def _buat_header(self, on_back):
        header = ctk.CTkFrame(self, corner_radius=16)
        header.grid(row=0, column=0, padx=20, pady=(16, 8), sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(header, text="🛒", font=ctk.CTkFont(size=34)).grid(
            row=0, column=0, rowspan=2, padx=(18, 8), pady=12,
        )
        ctk.CTkLabel(
            header, text="Toko Item", font=ctk.CTkFont(size=24, weight="bold"), anchor="w",
        ).grid(row=0, column=1, pady=(12, 0), sticky="sw")
        ctk.CTkLabel(
            header, text="Beli item baru atau tingkatkan levelnya",
            text_color=WARNA_TEKS_REDUP, anchor="w", font=ctk.CTkFont(size=12),
        ).grid(row=1, column=1, pady=(0, 12), sticky="nw")

        # Lencana saldo koin
        self.saldo = ctk.CTkLabel(
            header, text="", corner_radius=20, fg_color=WARNA_CHIP, text_color=EMAS,
            font=ctk.CTkFont(size=15, weight="bold"), padx=16, pady=6,
        )
        self.saldo.grid(row=0, column=2, rowspan=2, padx=8, pady=12)

        ctk.CTkButton(
            header, text="← Kembali ke Lobby", command=on_back, height=36,
            corner_radius=18, fg_color="transparent", border_width=2,
            border_color=ABU, text_color=("#2b2f39", "#e6e9f0"),
            hover_color=WARNA_KARTU_HOVER,
        ).grid(row=0, column=3, rowspan=2, padx=(0, 18), pady=12)

    def _buat_daftar(self):
        daftar = ctk.CTkScrollableFrame(self, fg_color="transparent")
        daftar.grid(row=1, column=0, padx=14, pady=4, sticky="nsew")
        daftar.grid_columnconfigure(0, weight=1)

        for i, (nama, item) in enumerate(KatalogItem.SEMUA.items()):
            self.baris[nama] = self._buat_kartu(daftar, i, nama, item)

    def _buat_kartu(self, parent, i, nama, item):
        aksen = warna_peran(item.PERAN)

        kartu = ctk.CTkFrame(parent, corner_radius=14, fg_color=WARNA_KARTU)
        kartu.grid(row=i, column=0, padx=6, pady=6, sticky="ew")
        kartu.grid_columnconfigure(1, weight=1)

        
        ctk.CTkFrame(kartu, width=6, corner_radius=3, fg_color=aksen).grid(
            row=0, column=0, rowspan=4, padx=(10, 0), pady=12, sticky="ns",
        )

        
        judul = ctk.CTkFrame(kartu, fg_color="transparent")
        judul.grid(row=0, column=1, padx=(14, 8), pady=(12, 0), sticky="w")
        ctk.CTkLabel(judul, text=nama, font=ctk.CTkFont(size=17, weight="bold")).grid(
            row=0, column=0, sticky="w",
        )
        ctk.CTkLabel(
            judul, text=str(item.PERAN).upper(), corner_radius=8, fg_color=aksen,
            text_color="white", font=ctk.CTkFont(size=10, weight="bold"), padx=8, pady=1,
        ).grid(row=0, column=1, padx=(10, 0), sticky="w")

        
        ctk.CTkLabel(
            kartu, text=item.EFEK, anchor="w", justify="left", wraplength=430,
            text_color=WARNA_TEKS_REDUP, font=ctk.CTkFont(size=12),
        ).grid(row=1, column=1, padx=(14, 8), pady=(2, 0), sticky="w")

        
        level_frame = ctk.CTkFrame(kartu, fg_color="transparent")
        level_frame.grid(row=2, column=1, padx=(14, 8), pady=(8, 0), sticky="w")
        pips = []
        for k in range(max(self.level_maks, 1)):
            pip = ctk.CTkFrame(level_frame, width=26, height=8, corner_radius=4, fg_color=WARNA_PIP_KOSONG)
            pip.grid(row=0, column=k, padx=(0, 4))
            pips.append(pip)
        teks_level = ctk.CTkLabel(
            level_frame, text="", font=ctk.CTkFont(size=12, weight="bold"), text_color=aksen,
        )
        teks_level.grid(row=0, column=len(pips), padx=(8, 0))

        
        chips = ctk.CTkFrame(kartu, fg_color="transparent")
        chips.grid(row=3, column=1, padx=(14, 8), pady=(8, 12), sticky="w")
        chip_cd = ctk.CTkLabel(
            chips, text="", corner_radius=8, fg_color=WARNA_CHIP,
            font=ctk.CTkFont(size=11), padx=10, pady=2,
        )
        chip_cd.grid(row=0, column=0, padx=(0, 6))
        chip_spesial = ctk.CTkLabel(
            chips, text="", corner_radius=8, fg_color=WARNA_CHIP,
            font=ctk.CTkFont(size=11), padx=10, pady=2,
        )
        chip_spesial.grid(row=0, column=1)

       
        tombol = ctk.CTkButton(
            kartu, width=170, height=44, corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda n=nama: self._transaksi(n),
        )
        tombol.grid(row=0, column=2, rowspan=4, padx=14, pady=12)

        
        def masuk(_e, k=kartu):
            k.configure(fg_color=WARNA_KARTU_HOVER)

        def keluar(_e, k=kartu):
            k.configure(fg_color=WARNA_KARTU)

        kartu.bind("<Enter>", masuk)
        kartu.bind("<Leave>", keluar)

        return {
            "pips": pips, "teks_level": teks_level, "chip_cd": chip_cd,
            "chip_spesial": chip_spesial, "tombol": tombol, "aksen": aksen,
        }

    
    def on_show(self):
        self._sembunyikan_status()
        self._refresh()

    def _refresh(self):
        user = self.get_user()
        self.saldo.configure(text=f"🪙  {user.koin} koin")

        for nama, item in KatalogItem.SEMUA.items():
            w = self.baris[nama]
            level = user.inventaris.get(nama)
            level_preview = level if level is not None else 0
            cooldown = item.cooldown_di(level_preview)
            cooldown_spesial = item.cooldown_di(level_preview, item.MAP_SPECIALTY)

            # Pip level
            terisi = level if level is not None else 0
            for k, pip in enumerate(w["pips"]):
                pip.configure(fg_color=w["aksen"] if k < terisi else WARNA_PIP_KOSONG)

            if level is None:
                w["teks_level"].configure(text="Belum dimiliki", text_color=WARNA_TEKS_REDUP)
            elif level >= self.level_maks:
                w["teks_level"].configure(text=f"Level {level} · MAX", text_color=w["aksen"])
            else:
                w["teks_level"].configure(text=f"Level {level}", text_color=w["aksen"])

            w["chip_cd"].configure(text=f"⏱ Cooldown {cooldown} tick")
            w["chip_spesial"].configure(text=f"★ {item.MAP_SPECIALTY} · {cooldown_spesial} tick")

            
            tombol = w["tombol"]
            if level is None:
                harga = item.HARGA
                mampu = user.koin >= harga
                tombol.configure(
                    text=f"Beli · {harga} 🪙", state="normal",
                    fg_color=HIJAU if mampu else ABU,
                    hover_color=HIJAU_HOVER if mampu else ABU,
                    text_color="white",
                )
            elif level < self.level_maks:
                harga = Item.BIAYA_UPGRADE[level]
                mampu = user.koin >= harga
                tombol.configure(
                    text=f"⬆ Upgrade · {harga} 🪙", state="normal",
                    fg_color=AMBER if mampu else ABU,
                    hover_color=AMBER_HOVER if mampu else ABU,
                    text_color="white",
                )
            else:
                tombol.configure(
                    text="✔ Level maksimum", state="disabled",
                    fg_color=ABU, text_color_disabled="white",
                )

    def _transaksi(self, nama):
        aksi = self.on_upgrade if nama in self.get_user().inventaris else self.on_buy
        ok, pesan = aksi(nama)
        self._tampilkan_status(pesan, ok)
        self._refresh()

    
    def _tampilkan_status(self, pesan, ok):
        ikon = "✔" if ok else "✖"
        self.status.configure(
            text=f"  {ikon}  {pesan}",
            fg_color=("#d6f2e3", "#1c3b2c") if ok else ("#f9d9d7", "#442425"),
            text_color=("#1a6c40", "#54d18a") if ok else ("#a22931", "#ff8c86"),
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
