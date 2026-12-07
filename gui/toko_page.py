import customtkinter as ctk

from models.item_models import Item, KatalogItem


class TokoPage(ctk.CTkFrame):
    def __init__(self, master, get_user, on_buy, on_upgrade, on_back):
        super().__init__(master, fg_color="transparent")
        self.get_user = get_user
        self.on_buy = on_buy
        self.on_upgrade = on_upgrade
        self.baris = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        header = ctk.CTkFrame(self)
        header.grid(row=0, column=0, padx=20, pady=(16, 8), sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text="Toko Item", font=ctk.CTkFont(size=22, weight="bold")).grid(
            row=0, column=0, padx=16, pady=(8, 0), sticky="w",
        )
        self.saldo = ctk.CTkLabel(header, text="", anchor="w")
        self.saldo.grid(row=1, column=0, padx=16, pady=(0, 8), sticky="w")
        ctk.CTkButton(header, text="Kembali ke Lobby", command=on_back).grid(
            row=0, column=1, rowspan=2, padx=16, pady=8,
        )

        daftar = ctk.CTkScrollableFrame(self)
        daftar.grid(row=1, column=0, padx=20, pady=6, sticky="nsew")
        daftar.grid_columnconfigure(0, weight=1)

        for i, (nama, item) in enumerate(KatalogItem.SEMUA.items()):
            kartu = ctk.CTkFrame(daftar)
            kartu.grid(row=i, column=0, padx=6, pady=5, sticky="ew")
            kartu.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                kartu, text=f"{nama} · {item.PERAN}", font=ctk.CTkFont(size=15, weight="bold"),
            ).grid(row=0, column=0, padx=12, pady=(6, 0), sticky="w")
            ctk.CTkLabel(
                kartu, text=item.EFEK, anchor="w",
            ).grid(row=1, column=0, padx=12, sticky="w")
            detail = ctk.CTkLabel(kartu, text="", justify="left", anchor="w")
            detail.grid(row=2, column=0, padx=12, pady=(0, 6), sticky="w")
            tombol = ctk.CTkButton(kartu, width=165, command=lambda n=nama: self._transaksi(n))
            tombol.grid(row=0, column=1, rowspan=3, padx=12, pady=6)
            self.baris[nama] = detail, tombol

        self.status = ctk.CTkLabel(self, text="", anchor="w")
        self.status.grid(row=2, column=0, padx=24, pady=(4, 14), sticky="ew")

    def on_show(self):
        self.status.configure(text="")
        self._refresh()

    def _refresh(self):
        user = self.get_user()
        self.saldo.configure(text=f"Saldo {user.koin} koin")
        for nama, item in KatalogItem.SEMUA.items():
            detail, tombol = self.baris[nama]
            level = user.inventaris.get(nama)
            level_preview = level if level is not None else 0
            cooldown = item.cooldown_di(level_preview)
            cooldown_spesial = item.cooldown_di(level_preview, item.MAP_SPECIALTY)
            status = "Belum dimiliki" if level is None else f"Level {level}"
            detail.configure(text=f"{status} · Harga beli {item.HARGA} koin · Cooldown {cooldown} tick\n"
                                  f"{item.MAP_SPECIALTY} · Cooldown {cooldown_spesial} tick")
            if level is None:
                tombol.configure(text=f"Beli · {item.HARGA} koin", state="normal")
            elif level < len(Item.BIAYA_UPGRADE):
                tombol.configure(text=f"Upgrade · {Item.BIAYA_UPGRADE[level]} koin", state="normal")
            else:
                tombol.configure(text="Level maksimum", state="disabled")

    def _transaksi(self, nama):
        aksi = self.on_upgrade if nama in self.get_user().inventaris else self.on_buy
        ok, pesan = aksi(nama)
        self.status.configure(text=pesan, text_color=("#1a6c40", "#54d18a") if ok else ("#a22931", "#ff8c86"))
        self._refresh()
