"""Membuat dua lagu tema ClassHunt (orisinal, disintesis lewat kode) sebagai file WAV yang bisa di-loop.

    python assets/musik/buat_musik.py

Hasil: lobby_theme.wav (hangat, C mayor, 96 BPM) dan game_theme.wav (tegang, D minor, 126 BPM).
Skrip ini opsional: kedua file WAV sudah disertakan. Jalankan lagi hanya bila ingin mengubah komposisi.
Butuh numpy (tidak termasuk requirements.txt karena game tidak memerlukannya).
"""
import wave
from pathlib import Path

import numpy as np

SR = 32000
RNG = np.random.default_rng(7)


def hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def adsr(n, a=0.01, d=0.1, s=0.7, r=0.1):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    a_n, r_n = min(a_n, n), min(r_n, n)
    d_n = min(d_n, max(0, n - a_n - r_n))
    sus = max(0, n - a_n - d_n - r_n)
    return np.concatenate([
        np.linspace(0, 1, a_n, endpoint=False),
        np.linspace(1, s, d_n, endpoint=False),
        np.full(sus, s),
        np.linspace(s, 0, r_n),
    ])[:n]


def harmonik(freq, n, bobot, detune=0.0):
    """Jumlah sinus harmonik (band-limited, tanpa aliasing). bobot: {k: amplitudo}."""
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k, amp in bobot.items():
        if freq * k < SR / 2.2:
            out += amp * np.sin(2 * np.pi * freq * (1 + detune) * k * t)
    return out


SAW = {k: 1 / k for k in range(1, 14)}
SQUARE = {k: 1 / k for k in range(1, 14, 2)}
TRIANGLE = {k: (1 if (k // 2) % 2 == 0 else -1) / k ** 2 for k in range(1, 12, 2)}


def pluck(midi, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = hz(midi)
    out = np.zeros(n)
    for k, amp in SAW.items():
        if f * k < SR / 2.2:
            out += amp * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (4 + 2.2 * k))
    return out * adsr(n, 0.004, 0.05, 1.0, 0.04)


def pad(midi, dur):
    n = int(dur * SR)
    out = harmonik(hz(midi), n, TRIANGLE, 0.0) + harmonik(hz(midi), n, TRIANGLE, 0.004) \
        + harmonik(hz(midi), n, TRIANGLE, -0.004)
    return out / 3 * adsr(n, 0.35, 0.2, 0.85, 0.5)


def bass(midi, dur, tajam=False):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = hz(midi)
    if tajam:
        out = harmonik(f, n, {1: 1.0, 2: 0.55, 3: 0.35, 4: 0.2, 5: 0.12}) * np.exp(-t * 7)
        return out * adsr(n, 0.004, 0.05, 1.0, 0.03)
    return harmonik(f, n, {1: 1.0, 2: 0.25, 3: 0.1}) * adsr(n, 0.01, 0.1, 0.8, 0.12)


def lead(midi, dur, bentuk=None, getar=0.0035):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = hz(midi) * (1 + getar * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.25))
    fase = 2 * np.pi * np.cumsum(f) / SR
    out = np.zeros(n)
    for k, amp in (bentuk or TRIANGLE).items():
        if hz(midi) * k < SR / 2.2:
            out += amp * np.sin(k * fase)
    return out * adsr(n, 0.02, 0.08, 0.75, 0.12)


def stab(midi, dur):
    n = int(dur * SR)
    return harmonik(hz(midi), n, SQUARE) * adsr(n, 0.002, 0.03, 0.6, 0.03)


def kick(vol=1.0):
    n = int(0.28 * SR)
    t = np.arange(n) / SR
    f = 42 + 90 * np.exp(-t * 28)
    out = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12)
    return out * vol


def _hp(x, a=0.92):
    y = np.zeros_like(x)
    prev_x = prev_y = 0.0
    for i, v in enumerate(x):
        prev_y = a * (prev_y + v - prev_x)
        prev_x = v
        y[i] = prev_y
    return y


def snare(vol=1.0):
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    ribut = _hp(RNG.standard_normal(n), 0.8) * np.exp(-t * 26)
    nada = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * 0.5
    return (ribut * 0.6 + nada) * vol


def hat(vol=1.0, panjang=0.04):
    n = int(panjang * SR)
    t = np.arange(n) / SR
    return _hp(RNG.standard_normal(n), 0.93) * np.exp(-t * (1 / panjang) * 5) * vol


def riser(dur, vol=1.0):
    n = int(dur * SR)
    t = np.arange(n) / n
    return _hp(RNG.standard_normal(n), 0.9) * (t ** 2) * vol


class Lagu:
    def __init__(self, bpm, bar):
        self.bpm, self.bar = bpm, bar
        self.beat = 60 / bpm
        self.panjang = int(bar * 4 * self.beat * SR)
        self.buf = np.zeros(self.panjang + 4 * SR)  # ekor di akhir akan dilipat ke awal (loop mulus)

    def taruh(self, suara, bar_ke, beat, vol=1.0):
        mulai = int(((bar_ke * 4) + beat) * self.beat * SR)
        self.buf[mulai:mulai + len(suara)] += suara[:len(self.buf) - mulai] * vol

    def selesai(self):
        loop = self.buf[:self.panjang].copy()
        sisa = self.buf[self.panjang:]
        loop[:len(sisa)] += sisa  # lipat ekor ke awal
        return loop


def simpan(nama, sinyal, target_peak=0.85):
    sinyal = np.tanh(sinyal * 1.1)
    sinyal = sinyal / np.max(np.abs(sinyal)) * target_peak
    data = (sinyal * 32767).astype("<i2")
    with wave.open(str(Path(__file__).with_name(nama)), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print(f"{nama}: {len(data) / SR:.1f} detik")


# ---------------------------------------------------------------- lobby
def lobby():
    L = Lagu(96, 16)
    akor = {"C": (60, 64, 67), "G": (59, 62, 67), "Am": (57, 60, 64), "F": (57, 60, 65)}
    akar = {"C": 36, "G": 31, "Am": 33, "F": 29}
    urutan = ["C", "G", "Am", "F", "C", "G", "F", "G", "Am", "F", "C", "G", "Am", "F", "G", "C"]
    melodi = [
        [(0, 76, 1.5), (1.5, 79, .5), (2, 76, 1), (3, 74, 1)],
        [(0, 74, 1), (1, 71, .5), (1.5, 74, .5), (2, 79, 2)],
        [(0, 81, 1.5), (1.5, 79, .5), (2, 76, 1), (3, 72, 1)],
        [(0, 77, 1.5), (1.5, 76, .5), (2, 74, 1), (3, 72, 1)],
        [(0, 76, 1), (1, 79, 1), (2, 84, 1.5), (3.5, 81, .5)],
        [(0, 79, 1.5), (1.5, 74, .5), (2, 71, 1), (3, 74, 1)],
        [(0, 77, 1), (1, 81, 1), (2, 79, 1), (3, 77, 1)],
        [(0, 79, 2), (2, 74, 1), (3, 71, 1)],
        [(0, 76, 1), (1, 81, 1.5), (2.5, 79, .5), (3, 76, 1)],
        [(0, 77, 1), (1, 81, 1), (2, 84, 2)],
        [(0, 83, 1.5), (1.5, 81, .5), (2, 79, 1), (3, 76, 1)],
        [(0, 74, 1), (1, 79, 1), (2, 83, 2)],
        [(0, 81, 1.5), (1.5, 76, .5), (2, 72, 1), (3, 76, 1)],
        [(0, 77, 1), (1, 79, 1), (2, 81, 1), (3, 84, 1)],
        [(0, 83, 1), (1, 81, 1), (2, 79, 1), (3, 74, 1)],
        [(0, 76, 2), (2, 72, 2)],
    ]
    pola_arp = [0, 1, 2, 1, 0, 1, 2, 1]
    for b, nama in enumerate(urutan):
        nada = akor[nama]
        for c in nada:
            L.taruh(pad(c - 12, 4.2 * L.beat), b, 0, 0.16)
        L.taruh(bass(akar[nama], 1.8 * L.beat), b, 0, 0.55)
        L.taruh(bass(akar[nama] + 7, 1.5 * L.beat), b, 2, 0.42)
        for i, idx in enumerate(pola_arp):
            L.taruh(pluck(nada[idx] + (12 if i in (3, 7) else 0), 0.5 * L.beat), b, i * 0.5, 0.2)
        for beat, midi, dur in melodi[b]:
            L.taruh(lead(midi, dur * L.beat * 0.97), b, beat, 0.28)
        if b >= 2:
            L.taruh(kick(), b, 0, 0.5)
            L.taruh(kick(), b, 2.5, 0.38)
            L.taruh(snare(), b, 1, 0.2)
            L.taruh(snare(), b, 3, 0.2)
            for i in range(8):
                L.taruh(hat(panjang=0.03), b, i * 0.5 + (0.0 if i % 2 else 0.0), 0.1 if i % 2 else 0.05)
    simpan("lobby_theme.wav", L.selesai(), 0.60)


# ---------------------------------------------------------------- game
def game():
    L = Lagu(126, 16)
    akor = {"Dm": (62, 65, 69), "Bb": (58, 62, 65), "Gm": (55, 58, 62), "A": (57, 61, 64), "C": (60, 64, 67)}
    akar = {"Dm": 38, "Bb": 34, "Gm": 31, "A": 33, "C": 36}
    urutan = ["Dm", "Dm", "Bb", "Bb", "Gm", "Gm", "A", "A", "Dm", "Bb", "C", "A", "Dm", "Bb", "A", "A"]
    melodi = {
        4: [(0, 74, .5), (.5, 74, .5), (1, 77, 1), (2, 76, .5), (2.5, 74, .5), (3, 70, 1)],
        5: [(0, 74, .5), (.5, 74, .5), (1, 79, 1), (2, 77, .5), (2.5, 76, .5), (3, 74, 1)],
        6: [(0, 73, 1), (1, 76, 1), (2, 81, 1.5), (3.5, 79, .5)],
        7: [(0, 81, 1), (1, 76, .5), (1.5, 73, .5), (2, 76, 2)],
        8: [(0, 77, 1), (1, 81, 1), (2, 84, 1), (3, 81, 1)],
        9: [(0, 82, 1), (1, 81, 1), (2, 77, 1), (3, 74, 1)],
        10: [(0, 79, 1), (1, 76, .5), (1.5, 79, .5), (2, 84, 2)],
        11: [(0, 81, 1), (1, 76, 1), (2, 73, 1), (3, 76, 1)],
        12: [(0, 74, .5), (.5, 77, .5), (1, 81, 1), (2, 86, 1), (3, 84, 1)],
        13: [(0, 82, 1), (1, 84, .5), (1.5, 82, .5), (2, 81, 1), (3, 77, 1)],
        14: [(0, 76, .5), (.5, 76, .5), (1, 81, .5), (1.5, 81, .5), (2, 85, 1), (3, 81, 1)],
        15: [(0, 85, 2)],
    }
    for b, nama in enumerate(urutan):
        nada = akor[nama]
        r = akar[nama]
        for i in range(8):
            L.taruh(bass(r + (12 if i in (2, 6) else 0), 0.42 * L.beat, tajam=True), b, i * 0.5, 0.5)
        if b >= 1:
            for i in range(16):
                L.taruh(stab(nada[[0, 1, 2, 1][i % 4]] + 12, 0.2 * L.beat), b, i * 0.25, 0.07 if i % 2 else 0.1)
        for c in nada:
            L.taruh(pad(c, 4.1 * L.beat), b, 0, 0.1)
        for beat, midi, dur in melodi.get(b, []):
            L.taruh(lead(midi, dur * L.beat * 0.92, bentuk=SQUARE, getar=0.003), b, beat, 0.17)
        for beat in range(4):
            L.taruh(kick(), b, beat, 0.62)
        if b >= 2:
            L.taruh(snare(), b, 1, 0.3)
            L.taruh(snare(), b, 3, 0.3)
        langkah = 0.25 if b >= 8 else 0.5
        for i in range(int(4 / langkah)):
            L.taruh(hat(panjang=0.03), b, i * langkah, 0.12 if (i * langkah) % 1 else 0.07)
    # fill menjelang loop: gulungan snare + riser di bar terakhir
    for i in range(8):
        L.taruh(snare(), 15, 2 + i * 0.25, 0.1 + i * 0.03)
    L.taruh(riser(2 * L.beat), 15, 2, 0.25)
    simpan("game_theme.wav", L.selesai(), 0.55)


# ---------------------------------------------------------------- login
def login():
    """Lagu layar judul: ceria dan memantul (F mayor, 120 BPM)."""
    L = Lagu(120, 16)
    akor = {"F": (65, 69, 72), "C": (64, 67, 72), "Dm": (65, 69, 74), "Bb": (65, 70, 74)}
    akar = {"F": 41, "C": 36, "Dm": 38, "Bb": 34}
    urutan = ["F", "C", "Dm", "Bb", "F", "C", "Bb", "C"] * 2
    melodi = [
        [(0, 81, .5), (.5, 84, .5), (1, 89, 1), (2, 84, .5), (2.5, 81, .5), (3, 84, 1)],
        [(0, 79, .5), (.5, 84, .5), (1, 88, 1), (2, 86, .5), (2.5, 84, .5), (3, 79, 1)],
        [(0, 81, .5), (.5, 86, .5), (1, 89, .5), (1.5, 86, .5), (2, 81, 1), (3, 86, 1)],
        [(0, 82, 1), (1, 86, .5), (1.5, 84, .5), (2, 82, 1), (3, 77, 1)],
        [(0, 81, .5), (.5, 81, .5), (1, 84, 1), (2, 89, 1.5), (3.5, 86, .5)],
        [(0, 88, 1), (1, 84, .5), (1.5, 79, .5), (2, 84, 2)],
        [(0, 86, .5), (.5, 84, .5), (1, 82, 1), (2, 86, 1), (3, 89, 1)],
        [(0, 88, 1), (1, 86, 1), (2, 84, 1.5)],
    ]
    for b, nama in enumerate(urutan):
        nada = akor[nama]
        for i in range(4):
            L.taruh(bass(akar[nama] + (7 if i % 2 else 0), 0.6 * L.beat), b, i, 0.45)
            for c in nada:  # petikan di ketukan lemah
                L.taruh(pluck(c, 0.4 * L.beat), b, i + 0.5, 0.11)
        for beat, midi, dur in melodi[b % 8]:
            L.taruh(lead(midi, dur * L.beat * 0.85), b, beat, 0.24)
            if b >= 8:  # putaran kedua: lonceng satu oktaf di atas
                L.taruh(pluck(midi + 12, 0.5 * L.beat), b, beat, 0.08)
        L.taruh(kick(), b, 0, 0.45)
        L.taruh(kick(), b, 2, 0.4)
        L.taruh(snare(), b, 1, 0.18)
        L.taruh(snare(), b, 3, 0.18)
        for i in range(8):
            L.taruh(hat(panjang=0.03), b, i * 0.5, 0.11 if i % 2 else 0.05)
    simpan("login_theme.wav", L.selesai(), 0.60)


def klik():
    """Bunyi "pop" pendek untuk tombol."""
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    f = 520 + 700 * np.minimum(1, t / 0.035)
    sinyal = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45) * adsr(n, 0.002, 0.01, 1.0, 0.02)
    simpan("klik.wav", sinyal, 0.70)


def koin():
    """Dua nada "ting-ting" bernuansa logam, tanda pembelian di toko."""
    sinyal = np.zeros(int(0.5 * SR))
    for mulai, midi in ((0.0, 83), (0.085, 88)):  # B5 lalu E6
        m = int((0.34 if midi == 88 else 0.2) * SR)
        t = np.arange(m) / SR
        f0 = hz(midi)
        nada = (np.sin(2 * np.pi * f0 * t) + 0.45 * np.sin(2 * np.pi * f0 * 2.76 * t)
                + 0.25 * np.sin(2 * np.pi * f0 * 5.4 * t))
        nada *= np.exp(-t * (11 if midi == 88 else 16)) * adsr(m, 0.001, 0.01, 1.0, 0.03)
        i = int(mulai * SR)
        sinyal[i:i + m] += nada
    simpan("koin.wav", sinyal, 0.75)


if __name__ == "__main__":
    lobby()
    game()
    login()
    klik()
    koin()
