from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class PerformaPemain:
    generator: int = 0
    penyelamatan: int = 0
    kabur: bool = False
    tumbang: bool = False
    tangkapan: int = 0
    skill: int = 0
    item: int = 0


@dataclass(frozen=True)
class RewardResult:
    poin_rank: int
    koin: int
    xp: int
    rincian: tuple[str, ...]


class KalkulatorReward(ABC):
    @abstractmethod
    def performa_utama(self, p: PerformaPemain) -> bool:
        pass

    @abstractmethod
    def tanpa_kontribusi(self, p: PerformaPemain) -> bool:
        pass

    @abstractmethod
    def kontribusi(self, p: PerformaPemain):
        pass

    def hitung(self, menang: bool, durasi: int, p: PerformaPemain) -> RewardResult:
        poin, koin, xp = (1, 100, 100) if menang else (-1, 30, 40)
        rincian = [f"{'Menang' if menang else 'Kalah'} ({poin:+} poin, +{koin} koin, +{xp} XP)"]
        if menang and durasi <= 600:
            poin += 1
            rincian.append("Menang dalam 600 detik (+1 poin)")
        if menang and self.performa_utama(p):
            poin += 1
            rincian.append("Performa utama (+1 poin)")
        if not menang and self.tanpa_kontribusi(p):
            poin -= 1
            rincian.append("Tanpa kontribusi (−1 poin)")

        penggunaan = min(10, p.skill + p.item)
        sumber = (*self.kontribusi(p), ("Penggunaan skill atau item", penggunaan, 10))
        for label, jumlah, nilai in sumber:
            if jumlah:
                bonus = jumlah * nilai
                koin += bonus
                xp += bonus
                rincian.append(f"{label} ×{jumlah} (+{bonus} koin dan XP)")
        return RewardResult(max(-2, min(3, poin)), koin, xp, tuple(rincian))


class RewardSurvivor(KalkulatorReward):
    def performa_utama(self, p):
        return p.kabur or p.generator >= 1

    def tanpa_kontribusi(self, p):
        return p.generator == 0 and p.tumbang

    def kontribusi(self, p):
        return (
            ("Generator selesai", p.generator, 20),
            ("Penyelamatan", p.penyelamatan, 30),
            ("Kabur", int(p.kabur), 60),
        )


class RewardHunter(KalkulatorReward):
    def performa_utama(self, p):
        return p.tangkapan >= 3

    def tanpa_kontribusi(self, p):
        return p.tangkapan <= 1

    def kontribusi(self, p):
        return (("Tangkapan", p.tangkapan, 25),)


class BonusSession:
    @staticmethod
    def hitung(jumlah_menang: int) -> RewardResult:
        bonus = 100 + 50 * jumlah_menang + (50 if jumlah_menang == 3 else 0)
        rincian = ["Menyelesaikan 3 map (+100 koin dan XP)"]
        if jumlah_menang:
            rincian.append(f"Kemenangan ×{jumlah_menang} (+{50 * jumlah_menang} koin dan XP)")
        if jumlah_menang == 3:
            rincian.append("Menang 3 map (+50 koin dan XP)")
        return RewardResult(0, bonus, bonus, tuple(rincian))
