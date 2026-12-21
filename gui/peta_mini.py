"""Gambaran mini ketiga map dalam satu session, ditampilkan di lobby."""
import tkinter as tk

from gui import tema
from gui.match_page import TEMA_DEFAULT, TEMA_MAP
from models.map_models import KatalogMap

TINGGI_PETA = 100
LEGENDA = (("Generator", "#FFD064"), ("Pintu keluar", "#65E6A1"),
           ("Sembunyi", "#4C8DFF"), ("Tancap", "#FF786F"))


class PratinjauSesi(tk.Canvas):
    def __init__(self, master):
        super().__init__(master, width=300, height=TINGGI_PETA + 70, bg=tema.PANEL,
                         highlightthickness=0, bd=0)
        self._data = ((), 0)
        self.bind("<Configure>", lambda _e: self._gambar())

    def tampilkan(self, maps, indeks):
        self._data = (tuple(maps), indeks)
        self._gambar()

    def _gambar(self):
        self.delete("all")
        maps, indeks = self._data
        if not maps:
            return
        lebar = self.winfo_width() if self.winfo_width() > 1 else 300
        kolom = lebar / len(maps)
        for i, nama in enumerate(maps):
            peta = KatalogMap.buat(nama)
            warna = TEMA_MAP.get(nama, TEMA_DEFAULT)
            u = min((kolom - 10) / peta.width, TINGGI_PETA / peta.height)
            kiri = i * kolom + (kolom - u * peta.width) / 2
            atas = 3 + (TINGGI_PETA - u * peta.height) / 2

            def petak(x, y, isi, susut=0.0):
                x1, y1 = kiri + (x + susut) * u, atas + (y + susut) * u
                sisi = u * (1 - 2 * susut)
                self.create_rectangle(x1, y1, x1 + sisi, y1 + sisi, fill=isi, width=0)

            self.create_rectangle(kiri, atas, kiri + u * peta.width, atas + u * peta.height,
                                  fill=warna["lantai"][0], width=0)
            for x, y in peta.obstacles:
                petak(x, y, warna["perabot"])
            for titik, isi in ((peta.hiding_spots, "#4C8DFF"), (peta.impale_points, "#FF786F"),
                               ([(g.x, g.y) for g in peta.generators], "#FFD064"),
                               ([peta.exit_pos], "#65E6A1")):
                for x, y in titik:
                    petak(x, y, isi, -0.1)

            status, sorot = (("Aktif", tema.ACCENT) if i == indeks else
                             ("Selesai", tema.OK) if i < indeks else ("Berikutnya", tema.BORDER))
            self.create_rectangle(kiri - 2, atas - 2, kiri + u * peta.width + 2,
                                  atas + u * peta.height + 2, outline=sorot,
                                  width=2 if i == indeks else 1)
            tengah = i * kolom + kolom / 2
            teks = self.create_text(tengah, TINGGI_PETA + 9, anchor="n", justify="center",
                                    width=kolom - 4, text=f"{i + 1}. {nama}", fill=tema.TEXT,
                                    font=("TkDefaultFont", -11))
            self.create_text(tengah, self.bbox(teks)[3], anchor="n", text=status,
                             fill=tema.MUTED if status == "Berikutnya" else sorot,
                             font=("TkDefaultFont", -11, "bold"))

        bagian = lebar / len(LEGENDA)
        y = TINGGI_PETA + 62
        for i, (nama, isi) in enumerate(LEGENDA):
            x = i * bagian + 4
            self.create_rectangle(x, y - 4, x + 8, y + 4, fill=isi, width=0)
            self.create_text(x + 12, y, anchor="w", text=nama, fill=tema.MUTED,
                             font=("TkDefaultFont", -10))
