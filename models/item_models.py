from models.enums import State
from models.skills import Skill


class Item(Skill):
    NAMA: str
    PERAN: str
    EFEK: str
    COOLDOWN: int
    HARGA: int
    MAP_SPECIALTY: str
    BIAYA_UPGRADE = (100, 200, 300)

    def __init__(self, level: int = 0, nama_map: str = ""):
        super().__init__(self.NAMA, self.cooldown_di(level, nama_map))

    @classmethod
    def cooldown_di(cls, level: int, nama_map: str = "") -> int:
        diskon_map = 5 if nama_map == cls.MAP_SPECIALTY else 0
        return max(5, cls.COOLDOWN - 3 * level - diskon_map)

    def use(self, owner, match) -> bool:
        if (owner is not match.controlled_player or owner.ROLE != self.PERAN
                or owner.state != State.FREE or owner.stunned_ticks or match.winner is not None):
            return False
        return super().use(owner, match)

    def _catat_penggunaan(self, owner, match):
        owner.stat.item += 1
        match.log(f"[ITEM] {owner.name} memakai {self.name}!")


class Perisai(Item):
    NAMA = "Perisai"
    PERAN = "SURVIVOR"
    EFEK = "Kebal pukulan hunter selama 4 tick"
    COOLDOWN = 25
    HARGA = 150
    MAP_SPECIALTY = "Ruang Kelas Utama"

    def activate(self, owner, match) -> bool:
        owner.perisai_ticks = 4
        return True


class KitMedis(Item):
    NAMA = "Kit Medis"
    PERAN = "SURVIVOR"
    EFEK = "Memulihkan 50 HP diri sendiri"
    COOLDOWN = 30
    HARGA = 150
    MAP_SPECIALTY = "Kantin & Taman Belakang"

    def activate(self, owner, match) -> bool:
        if owner.hp >= owner.MAX_HP:
            return False
        owner.heal(50)
        return True


class Jebakan(Item):
    NAMA = "Jebakan"
    PERAN = "SURVIVOR"
    EFEK = "Hunter yang menginjaknya terkena stun selama 3 tick"
    COOLDOWN = 35
    HARGA = 250
    MAP_SPECIALTY = "Laboratorium Komputer"

    def activate(self, owner, match) -> bool:
        if owner.posisi in match.jebakan:
            return False
        match.jebakan.add(owner.posisi)
        return True


class KompasDetektor(Item):
    NAMA = "Kompas Detektor"
    PERAN = "HUNTER"
    EFEK = "Menampakkan survivor di tempat sembunyi selama 4 tick"
    COOLDOWN = 30
    HARGA = 150
    MAP_SPECIALTY = "Perpustakaan Sekolah"

    def activate(self, owner, match) -> bool:
        owner.detektor_ticks = 4
        return True


class SarungTanganBesi(Item):
    NAMA = "Sarung Tangan Besi"
    PERAN = "HUNTER"
    EFEK = "Pukulan berikutnya memberi 75 damage"
    COOLDOWN = 35
    HARGA = 250
    MAP_SPECIALTY = "Lapangan & Koridor"

    def activate(self, owner, match) -> bool:
        if owner.pukulan_kuat:
            return False
        owner.pukulan_kuat = True
        return True


class PalangPintu(Item):
    NAMA = "Palang Pintu"
    PERAN = "HUNTER"
    EFEK = "Mengunci pintu keluar selama 15 tick"
    COOLDOWN = 45
    HARGA = 300
    MAP_SPECIALTY = "Perpustakaan Sekolah"

    def activate(self, owner, match) -> bool:
        match.palang_ticks = 15
        return True


class KatalogItem:
    SEMUA = {cls.NAMA: cls for cls in (
        Perisai, KitMedis, Jebakan, KompasDetektor, SarungTanganBesi, PalangPintu,
    )}

    @classmethod
    def untuk_match(cls, inventaris: dict, peran: str, nama_map: str) -> list[Item]:
        return [item(inventaris[nama], nama_map) for nama, item in cls.SEMUA.items()
                if nama in inventaris and item.PERAN == peran]
