from dataclasses import asdict, dataclass, field

from models.map_models import KatalogMap


class RotasiMap:
    MAP_PER_SESSION = 3

    def __init__(self, urutan=None):
        self.urutan = list(KatalogMap.ROTASI if urutan is None else urutan)

    def pilih(self) -> list[str]:
        terpilih = self.urutan[:self.MAP_PER_SESSION]
        self.urutan = self.urutan[self.MAP_PER_SESSION:] + terpilih
        return terpilih


@dataclass(frozen=True)
class HasilMap:
    nama: str
    peran: str
    menang: bool
    poin_rank: int
    koin: int
    xp: int


@dataclass
class GameSession:
    nomor: int
    maps: list[str]
    urutan_rotasi: list[str]
    rank_awal: str
    hasil: list[HasilMap] = field(default_factory=list)

    @property
    def indeks(self) -> int:
        return len(self.hasil)

    @property
    def selesai(self) -> bool:
        return self.indeks == len(self.maps)

    @property
    def map_aktif(self) -> str | None:
        return None if self.selesai else self.maps[self.indeks]

    @property
    def kemenangan(self) -> int:
        return sum(h.menang for h in self.hasil)

    @property
    def label(self) -> str:
        if self.selesai:
            return f"Session #{self.nomor} selesai"
        return f"Session #{self.nomor} — Map {self.indeks + 1}/{len(self.maps)}: {self.map_aktif}"

    def ringkasan(self, rank_akhir: str, bonus_koin: int = 0, bonus_xp: int = 0) -> dict:
        """Ringkasan session untuk riwayat pemain (disimpan di pemain.json)."""
        return {
            "nomor": self.nomor,
            "maps": list(self.maps),
            "rank_awal": self.rank_awal,
            "rank_akhir": rank_akhir,
            "kemenangan": self.kemenangan,
            "bonus_koin": bonus_koin,
            "bonus_xp": bonus_xp,
            "hasil": [asdict(h) for h in self.hasil],
        }

    @classmethod
    def dari_dict(cls, data: dict):
        return cls(
            nomor=data["nomor"],
            maps=data["maps"],
            urutan_rotasi=data["urutan_rotasi"],
            rank_awal=data["rank_awal"],
            hasil=[HasilMap(**h) for h in data["hasil"]],
        )
