import math
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 44100


def simpan_wav(
    path_file: Path,
    segmen_nada: list[tuple[float, float]],
    volume: float = 0.45,
) -> None:
    """Membuat file WAV mono 16-bit dari daftar (frekuensi_hz, durasi_detik)."""
    buffer_pcm = bytearray()

    for freq, durasi in segmen_nada:
        jumlah_sample = int(SAMPLE_RATE * durasi)
        attack = max(1, min(int(0.01 * SAMPLE_RATE), jumlah_sample // 4))
        release = max(1, min(int(0.06 * SAMPLE_RATE), jumlah_sample // 2))

        for i in range(jumlah_sample):
            if freq <= 0:
                nilai = 0.0
            else:
                if i < attack:
                    env = i / attack
                elif i >= jumlah_sample - release:
                    env = (jumlah_sample - 1 - i) / release
                else:
                    env = 1.0

                t = i / SAMPLE_RATE
                gelombang = (
                    math.sin(2 * math.pi * freq * t)
                    + 0.25 * math.sin(2 * math.pi * (freq * 2) * t)
                ) / 1.25
                nilai = gelombang * env * volume

            sampel_int16 = int(max(-1.0, min(1.0, nilai)) * 32767)
            buffer_pcm.extend(struct.pack("<h", sampel_int16))

    path_file.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path_file), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(buffer_pcm)


folder_musik = Path("assets/musik")

# Fanfare nada naik untuk menang (C5 - E5 - G5 - C6)
nada_menang = [
    (523.25, 0.12),
    (659.25, 0.12),
    (783.99, 0.12),
    (0.0, 0.04),
    (1046.50, 0.42),
]

# Jingle nada turun untuk kalah (D4 - C#4 - C4 - A3)
nada_kalah = [
    (293.66, 0.22),
    (277.18, 0.22),
    (261.63, 0.22),
    (0.0, 0.05),
    (220.00, 0.50),
]

simpan_wav(folder_musik / "menang.wav", nada_menang)
simpan_wav(folder_musik / "kalah.wav", nada_kalah)
