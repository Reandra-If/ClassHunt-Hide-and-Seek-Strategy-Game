"""Animasi status, tombol, dan kejadian pada halaman pertandingan."""

import math
import tkinter as tk
from collections import deque
from time import monotonic
from typing import NamedTuple

from gui import tema
from gui.gambar import muat_gambar
from models.enums import State


KUNING = "#FFD064"
MERAH = "#FF786F"
HIJAU = "#65E6A1"


class Kejadian(NamedTuple):
    judul: str
    keterangan: str
    ikon: str
    warna: str
    durasi: float


KEJADIAN = {
    "MAP": ("", "generator", KUNING),
    "KABUR": ("", "pintu", HIJAU),
    "SELAMAT": ("Survivor diselamatkan", "tambah", HIJAU),
    "ACTION": ("Jebakan terpicu", "kilat", KUNING),
    "ATTACK": ("Hunter menyerang", "serang", MERAH),
    "IMPALE": ("Survivor tertangkap", "tancap", MERAH),
    "ELIMINATED": ("Survivor tereliminasi", "silang", MERAH),
    "SKILL": ("Skill digunakan", "kilat", tema.ACCENT),
    "ITEM": ("Item digunakan", "item", tema.ACCENT),
}


def _simbol(cv, jenis, x, y, r, warna, fase=0):
    def titik(*koordinat):
        return [pusat + nilai * r for pusat, nilai in zip((x, y) * (len(koordinat) // 2), koordinat)]

    def garis(*koordinat):
        cv.create_line(*titik(*koordinat), fill=warna, width=max(1, r / 6),
                       capstyle="round", joinstyle="round")

    if jenis == "kilat":
        cv.create_polygon(*titik(0.12, -1, -0.68, 0.1, -0.06, 0.1, -0.22, 1, 0.72, -0.22, 0.16, -0.22),
                          fill=warna)
    elif jenis == "waktu":
        cv.create_oval(*titik(-0.8, -0.8, 0.8, 0.8), outline=warna, width=max(1, r / 7))
        garis(0, 0, 0, -0.50)
        garis(0, 0, math.sin(fase) * 0.52, -math.cos(fase) * 0.52)
    elif jenis == "lari":
        langkah = 0.18 * math.sin(fase)
        cv.create_oval(*titik(0.21, -0.94, 0.58, -0.55), fill=warna, width=0)
        garis(-0.51, -0.14 + langkah, 0.01, -0.43, 0.33, -0.39, 0.69, -0.06 - langkah)
        garis(0.25, -0.41, -0.03, 0.14, 0.51, 0.36, 0.48, 0.82 - langkah)
        garis(-0.03, 0.14, -0.34, 0.57, -0.72, 0.65 + langkah)
    elif jenis == "generator":
        garis(-0.88, -0.63, 0.88, -0.63, 0.88, 0.63, -0.88, 0.63, -0.88, -0.63)
        terang = 0.6 + 0.4 * (1 + math.sin(fase)) / 2
        _simbol(cv, "kilat", x, y, r * 0.52, tema.campur(warna, tema.PANEL_DEEP, terang))
    elif jenis == "pintu":
        garis(-0.17, 0.78, -0.17, -0.83, 0.83, -0.83, 0.83, 0.78)
        _simbol(cv, "lari", x + r * (0.08 + 0.5 * min(1, fase / 8)), y + r * 0.18,
                r * 0.62, warna, fase)
    elif jenis == "tambah":
        garis(-0.7, 0, 0.7, 0)
        garis(0, -0.7, 0, 0.7)
    elif jenis == "silang":
        garis(-0.57, -0.57, 0.57, 0.57)
        garis(-0.57, 0.57, 0.57, -0.57)
    elif jenis == "serang":
        garis(-0.75, 0.49, 0.42, -0.84)
        garis(-0.38, 0.67, 0.78, -0.65)
        garis(0.13, 0.70, 0.85, -0.12)
    elif jenis == "tancap":
        cv.create_polygon(*titik(0, -0.9, 0.8, 0.65, -0.8, 0.65), outline=warna, fill="", width=2)
        garis(0, -0.34, 0, 0.22)
    elif jenis == "item":
        cv.create_polygon(*titik(0, -0.81, 0.72, -0.39, 0.72, 0.43, 0, 0.85, -0.72, 0.43, -0.72, -0.39),
                          outline=warna, fill="", width=2)
        garis(-0.72, -0.39, 0, 0.04, 0.72, -0.39)
        garis(0, 0.04, 0, 0.85)


def _kanvas(master, lebar, tinggi):
    return dict(master=master, width=lebar, height=tinggi, bg=tema.PANEL_DEEP,
                highlightthickness=1, highlightbackground=tema.BORDER_SOFT, bd=0)


class StatusPertandingan(tk.Canvas):
    """Jam, generator, dan pemain yang lolos divisualkan dengan ikon dan progres."""

    def __init__(self, master):
        super().__init__(**_kanvas(master, 262, 48))

    def gambar(self, match, kini, fase_tick):
        self.delete("all")
        sisa = max(0, 1 - (match.time + fase_tick) / match.TIME_LIMIT)
        warna_waktu = tema.ACCENT if sisa > 0.2 else MERAH
        self.create_oval(12, 9, 44, 41, outline=tema.BORDER, width=3)
        if sisa:
            self.create_arc(12, 9, 44, 41, start=90, extent=min(359.9, 360 * sisa),
                            style="arc", outline=warna_waktu, width=3)
        _simbol(self, "waktu", 28, 25, 10, warna_waktu, kini * 1.7)

        for x in (56, 169):
            self.create_line(x, 10, x, 39, fill=tema.BORDER_SOFT)

        generator = match.map.generators
        pulsa = (1 + math.sin(kini * 5)) / 2
        warna_kilat = tema.campur(KUNING, tema.PANEL_DEEP, 0.65 + 0.35 * pulsa)
        _simbol(self, "kilat", 77, 25, 12, HIJAU if all(g.done for g in generator) else warna_kilat)
        for i, gen in enumerate(generator):
            x1 = 94 + i * 69 / len(generator)
            x2 = 94 + (i + 1) * 69 / len(generator) - 4
            self.create_rectangle(x1, 22, x2, 29, fill=tema.BORDER, width=0)
            if gen.progress:
                akhir = x1 + (x2 - x1) * min(1, gen.progress / gen.needed)
                self.create_rectangle(x1, 22, akhir, 29, fill=HIJAU if gen.done else warna_kilat, width=0)

        kabur = sum(s.state == State.ESCAPED for s in match.survivors)
        warna_kabur = HIJAU if match.pintu_terbuka or kabur else tema.MUTED
        _simbol(self, "lari", 188, 25, 12, warna_kabur, kini * 10 if match.pintu_terbuka else 0)
        for i in range(len(match.survivors)):
            x = 207 + 10 * i
            warna = tema.campur(HIJAU, tema.PANEL_DEEP, 0.72 + 0.28 * pulsa) if i < kabur else tema.BORDER
            self.create_oval(x, 21, x + 7, 28, fill=warna, width=0)


class KontrolPertandingan(tk.Canvas):
    """Tombol mengikuti input, dengan progres cooldown pada setiap slot aktif."""

    def __init__(self, master):
        super().__init__(**_kanvas(master, 308, 175))
        self._ditekan = {}

    def reset(self):
        self._ditekan.clear()

    def tekan(self, tombol, diterima):
        self._ditekan[tombol] = (monotonic(), diterima)

    def _tombol(self, tombol, x, y, warna, kini):
        awal, diterima = self._ditekan.get(tombol, (-10, True))
        kilat = max(0.0, 1 - (kini - awal) / 0.34)
        warna = tema.campur(tema.BRIGHT if diterima else MERAH, warna, kilat)
        geser = 2 * kilat
        self.create_rectangle(x, y + 3, x + 22, y + 23, fill=tema.BG_DEEP, width=0)
        self.create_rectangle(x, y + geser, x + 22, y + 20 + geser,
                              fill=tema.campur(warna, tema.PANEL, 0.22 + kilat * 0.28), outline=warna)
        self.create_text(x + 11, y + 10 + geser, text=tombol, fill=tema.BRIGHT,
                         font=("TkDefaultFont", -12, "bold"))

    def gambar(self, match, kini, fase_tick):
        self.delete("all")
        lebar = max(308, self.winfo_width())
        pemain = match.controlled_player
        aktif = match.winner is None and pemain.state == State.FREE and not pemain.stunned_ticks
        warna_gerak = tema.ACCENT if match.winner is None and pemain.state == State.FREE else tema.FAINT
        for tombol, x, y in (("W", 35, 4), ("A", 10, 27), ("S", 35, 27), ("D", 60, 27)):
            self._tombol(tombol, x, y, warna_gerak, kini)
        self.create_text(96, 28, text="Gerak", fill=tema.TEXT, anchor="w",
                         font=("TkDefaultFont", -13, "bold"))

        for tombol, daftar, y in (("123", pemain.skills, 55), ("QER", pemain.items, 113)):
            sel = (lebar - 16) / 3
            for i, key in enumerate(tombol):
                x = 8 + i * sel
                aksi = daftar[i] if i < len(daftar) else None
                warna = tema.FAINT
                if aksi is not None:
                    warna = KUNING if not aksi.ready else HIJAU if aktif else tema.FAINT
                pulsa = (1 + math.sin(kini * 5 + i * 0.6)) / 2
                self.create_rectangle(x, y, x + sel - 5, y + 53, outline=warna, width=1,
                                      fill=tema.campur(warna, tema.PANEL_DEEP, 0.08 + 0.10 * pulsa))
                self._tombol(key, x + 5, y + 4, warna, kini)
                self.create_text(x + 5, y + 28, text=aksi.name if aksi else "Kosong",
                                 width=int(sel - 15), anchor="nw", fill=tema.TEXT if aksi else tema.MUTED,
                                 font=("TkDefaultFont", -11, "bold"))
                if aksi is not None:
                    isi = 1 - max(0, aksi.remaining - fase_tick) / aksi.cooldown
                    self.create_rectangle(x + 34, y + 12, x + sel - 10, y + 16, fill=tema.BORDER, width=0)
                    self.create_rectangle(x + 34, y + 12, x + 34 + (sel - 44) * isi, y + 16,
                                          fill=warna, width=0)


class AnimasiKejadian(tk.Canvas):
    """Undian peran dan kartu kejadian yang masuk bergiliran."""

    def __init__(self, master):
        super().__init__(**_kanvas(master, 308, 136))
        self._potret = {peran: muat_gambar(self, peran, 4) for peran in ("survivor", "hunter")}
        self._antrean = deque(maxlen=8)
        self._riwayat = deque(maxlen=3)
        self._aktif = None
        self._mulai = 0.0
        self._nama = ()

    def mulai(self, match, kini):
        self._antrean.clear()
        self._riwayat.clear()
        self._aktif = Kejadian("Peran kamu", match.controlled_player.ROLE.title(), "peran", KUNING, 2.65)
        self._mulai = kini
        self._nama = tuple(p.name for p in match.survivors) + (match.hunter.name,)
        self._antrean.append(Kejadian("Pertandingan dimulai", match.map.name, "lari", tema.ACCENT, 1.6))

    def catat(self, baris):
        # Log tersimpan tetap berasal dari Match; panel hanya memakai kategori kejadian.
        _, _, isi = baris.partition("] ")
        if not isi.startswith("["):
            return
        tanda, _, pesan = isi[1:].partition("] ")
        if tanda == "ACTION":
            if pesan.endswith("KABUR dari pintu keluar!"):
                tanda = "KABUR"
            elif not pesan.endswith("menginjak jebakan dan terkena stun!"):
                tanda = "SELAMAT"
        if tanda in KEJADIAN:
            judul, ikon, warna = KEJADIAN[tanda]
            if self._antrean and self._antrean[-1].ikon == ikon and self._antrean[-1].judul == judul:
                return
            self._antrean.append(Kejadian(judul, "", ikon, warna, 0.90))

    def selesai(self, match, kini, percepat=False):
        peran = match.winner.lower()
        hasil = Kejadian("Pemenang", peran.title(), peran, HIJAU if peran == "survivor" else MERAH, math.inf)
        lolos = next((k for k in reversed(self._antrean) if k.ikon == "pintu"), None)
        self._antrean.clear()
        if percepat:
            self._aktif = hasil
            self._mulai = kini
        else:
            if peran == "survivor" and lolos is not None:
                self._antrean.append(lolos)
            self._antrean.append(hasil)

    def gambar(self, match, kini):
        if self._antrean and kini - self._mulai >= self._aktif.durasi:
            if self._aktif.ikon != "peran":
                self._riwayat.appendleft((self._aktif.ikon, self._aktif.warna))
            self._aktif = self._antrean.popleft()
            self._mulai = kini

        self.delete("all")
        lebar, tinggi = self.winfo_width(), self.winfo_height()
        cx, cy = lebar / 2, max(38, tinggi * 0.37)
        judul, subjudul, ikon, warna, _ = self._aktif
        t = kini - self._mulai
        masuk = 1 - max(0, 1 - t / 0.27) ** 3
        cy -= (1 - masuk) * 19
        bob = 2 * math.sin(t * 6)
        self.create_oval(cx - 34, cy - 34, cx + 34, cy + 34,
                         outline=tema.campur(warna, tema.PANEL_DEEP, 0.4), width=2)
        for i in range(8):
            sudut = kini * 0.8 + i * math.tau / 8
            dx, dy = math.cos(sudut) * 41, math.sin(sudut) * 41
            cerah = 0.3 + 0.45 * ((1 + math.sin(t * 8 + i)) / 2)
            self.create_oval(cx + dx - 1, cy + dy - 1, cx + dx + 1, cy + dy + 1,
                             fill=tema.campur(warna, tema.PANEL_DEEP, cerah), width=0)

        if ikon == "peran":
            if t < 0.9:
                judul, subjudul = "Undian Hunter", self._nama[int(t * 13) % len(self._nama)]
                gambar = self._potret["hunter"]
            else:
                judul = f"Hunter · {match.hunter.name}"
                subjudul = f"Kamu · {subjudul}"
                gambar = self._potret[match.controlled_player.ROLE.lower()]
            self.create_image(cx, cy + bob, image=gambar)
        elif ikon in self._potret:
            self.create_image(cx, cy + bob, image=self._potret[ikon])
        else:
            _simbol(self, ikon, cx, cy + bob, 23, warna, t * 12)

        if judul:
            self.create_text(cx, cy + 40, text=judul, fill=tema.BRIGHT, width=max(1, lebar - 14),
                             font=("TkDefaultFont", -14, "bold"))
        if subjudul:
            self.create_text(cx, cy + 58, text=subjudul, fill=warna, width=max(1, lebar - 14),
                             font=("TkDefaultFont", -12))
        if tinggi >= cy + 92:
            for i, (lalu, tint) in enumerate(self._riwayat):
                _simbol(self, lalu, 23 + 25 * i, tinggi - 16, 7, tint)
