"""Audio ClassHunt: lagu tema login, lobby, dan pertandingan, serta efek suara tombol (butuh pygame).

Pemutar dipilih otomatis: pygame (volume + fade) -> winsound (hanya Windows, tanpa volume) -> diam.
Bila tidak ada pemutar yang bisa dipakai, game tetap jalan normal tanpa suara dan tanpa error.
Matikan total lewat variabel lingkungan CLASSHUNT_MUSIK=off (dipakai oleh tes agar tidak bersuara).
"""
import os
import sys
from pathlib import Path

FOLDER_MUSIK = Path(__file__).resolve().parent.parent / "assets" / "musik"


EFEK_KLIK = "klik.wav"
VOLUME_EFEK = 0.7

EFEK_HASIL = {
    "menang": "menang.wav",
    "kalah": "kalah.wav",
}
VOLUME_HASIL = 0.85
EFEK_INTERACT = "interact.wav"
VOLUME_INTERACT = 0.86


LAGU = {
    "login": ("login_theme.wav", 1.0),
    "lobby": ("lobby_theme.wav", 1.0),
    "game": ("game_theme.wav", 0.85),
}
VOLUME_AWAL = 0.5
FADE_MS = 700


class _PemutarKosong:
    nama = "tanpa suara"
    bisa_volume = False

    def __init__(self, alasan=""):
        self.alasan = alasan

    def putar(self, path, volume):
        pass

    def efek(self, path, volume):
        pass

    def henti(self):
        pass

    def atur_volume(self, volume):
        pass

    def tutup(self):
        pass


class _PemutarPygame:
    nama = "pygame"
    bisa_volume = True

    def __init__(self):
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame

        self._mixer = pygame.mixer
        self._mixer.init()
        self._efek = {}

    def efek(self, path, volume):
        suara = self._efek.get(path)
        if suara is None:
            suara = self._efek[path] = self._mixer.Sound(str(path))
        suara.set_volume(volume)
        suara.play()

    def putar(self, path, volume):
        self._mixer.music.load(str(path))
        self._mixer.music.set_volume(volume)
        self._mixer.music.play(loops=-1, fade_ms=FADE_MS)

    def henti(self):
        self._mixer.music.stop()

    def atur_volume(self, volume):
        self._mixer.music.set_volume(volume)

    def tutup(self):
        self._mixer.quit()


class _PemutarWinsound:
    nama = "winsound"
    bisa_volume = False

    def __init__(self):
        import winsound

        self._ws = winsound

    def putar(self, path, volume):
        self._ws.PlaySound(str(path), self._ws.SND_FILENAME | self._ws.SND_ASYNC | self._ws.SND_LOOP)

    def efek(self, path, volume):
        pass  # winsound hanya bisa satu suara; efek akan memutus musik

    def efek_tunggal(self, path, volume):
        self._ws.PlaySound(str(path), self._ws.SND_FILENAME | self._ws.SND_ASYNC)

    def henti(self):
        self._ws.PlaySound(None, self._ws.SND_PURGE)

    def atur_volume(self, volume):
        pass

    def tutup(self):
        self.henti()


def pilih_pemutar():
    if os.environ.get("CLASSHUNT_MUSIK", "").strip().lower() in ("off", "0", "mati", "tidak"):
        return _PemutarKosong("dimatikan lewat CLASSHUNT_MUSIK")
    try:
        return _PemutarPygame()
    except Exception:
        pass
    if sys.platform == "win32":
        try:
            return _PemutarWinsound()
        except Exception:
            pass
    return _PemutarKosong("pygame belum terpasang (pip install pygame-ce)")


class PengelolaMusik:
    def __init__(self, pemutar=None, folder=FOLDER_MUSIK, volume=VOLUME_AWAL, aktif=True):
        self.pemutar = pemutar if pemutar is not None else pilih_pemutar()
        self.folder = Path(folder)
        self.volume = volume
        self.aktif = aktif
        self.lagu_dipilih = None  
        self._lagu_berbunyi = None
        self._pendengar = []

    @property
    def tersedia(self) -> bool:
        return not isinstance(self.pemutar, _PemutarKosong)

    def tambah_pendengar(self, fungsi):
        self._pendengar.append(fungsi)

    def hapus_pendengar(self, fungsi):
        if fungsi in self._pendengar:
            self._pendengar.remove(fungsi)

    def _kabari(self):
        for fungsi in list(self._pendengar):
            fungsi()

    def _volume_efektif(self, nama):
        return max(0.0, min(1.0, self.volume * LAGU[nama][1]))

    def putar(self, nama):
        """Memutar lagu `nama` ('lobby' / 'game'); None menghentikan musik. Lagu yang sama tidak diulang dari awal."""
        self.lagu_dipilih = nama
        if nama is None or not self.aktif:
            self._hentikan_bunyi()
            return
        if nama == self._lagu_berbunyi:
            return
        path = self.folder / LAGU[nama][0]
        if not path.exists():
            self._hentikan_bunyi()
            return
        try:
            self.pemutar.putar(path, self._volume_efektif(nama))
            self._lagu_berbunyi = nama
        except Exception:
            self._lagu_berbunyi = None  

    def klik(self):
        """Bunyi tombol. Tetap terdengar walau musik dimatikan; CLASSHUNT_MUSIK=off mematikan semuanya."""
        try:
            self.pemutar.efek(self.folder / EFEK_KLIK, VOLUME_EFEK)
        except Exception:
            pass

    def interact(self):
        """Efek suara interaksi/aksi di dalam game."""
        path = self.folder / EFEK_INTERACT
        if not path.exists():
            return
        try:
            self.pemutar.efek(path, VOLUME_INTERACT)
        except Exception:
            pass


    def putar_hasil(self, nama: str, hentikan_musik: bool = True):
        """Memutar suara notifikasi akhir match ('menang' / 'kalah') sekali putar.

        Secara bawaan menghentikan musik latar dulu agar jingle terdengar jelas.
        Tetap terdengar walau tombol musik dimatikan; CLASSHUNT_MUSIK=off mematikan semuanya.
        """

        nama_file = EFEK_HASIL.get(nama)
        if not nama_file:
            return
        path = self.folder / nama_file
        if not path.exists():
            return
        if hentikan_musik:
            self.putar(None)
        try:
            if isinstance(self.pemutar, _PemutarWinsound):
                if self._lagu_berbunyi is None:
                    self.pemutar.efek_tunggal(path, VOLUME_HASIL)
            else:
                self.pemutar.efek(path, VOLUME_HASIL)
        except Exception:
            pass

    def _hentikan_bunyi(self):
        if self._lagu_berbunyi is not None:
            try:
                self.pemutar.henti()
            except Exception:
                pass
        self._lagu_berbunyi = None

    def atur_volume(self, volume):
        self.volume = max(0.0, min(1.0, volume))
        if self._lagu_berbunyi:
            try:
                self.pemutar.atur_volume(self._volume_efektif(self._lagu_berbunyi))
            except Exception:
                pass
        self._kabari()

    def atur_aktif(self, aktif: bool):
        self.aktif = aktif
        self.putar(self.lagu_dipilih)  
        self._kabari()

    def toggle(self) -> bool:
        self.atur_aktif(not self.aktif)
        return self.aktif

    def tutup(self):
        self._hentikan_bunyi()
        try:
            self.pemutar.tutup()
        except Exception:
            pass
