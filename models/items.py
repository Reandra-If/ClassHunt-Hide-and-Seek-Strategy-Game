import csv
import random
from abc import ABC, abstractmethod
from pathlib import Path

ITEMS_CSV = Path(__file__).resolve().parent.parent / "data" / "items.csv"

DEFAULT_ITEMS_DATA = [
    {"kode_item": "PERBAN", "nama_item": "Perban", "efek": "HEAL", "nilai": 20, "cooldown": 30,
     "map_specialty": "", "keterangan": "Memulihkan HP pemakai"},
    {"kode_item": "BATERAI", "nama_item": "Baterai Cadangan", "efek": "COOLDOWN", "nilai": 5, "cooldown": 25,
     "map_specialty": "", "keterangan": "Mempercepat cooldown semua skill pemakai"},
    # Item khusus perpeta
    {"kode_item": "KUNCI_INGGRIS", "nama_item": "Kunci Inggris Pabrik", "efek": "GENERATOR", "nilai": 8,
     "cooldown": 20, "map_specialty": "Pabrik Tua",
     "keterangan": "Mempercepat generator terdekat (pemakai harus dekat generator)"},
    {"kode_item": "P3K_RS", "nama_item": "Kotak P3K Rumah Sakit", "efek": "HEAL", "nilai": 35, "cooldown": 40,
     "map_specialty": "Rumah Sakit", "keterangan": "Pemulihan HP lebih besar, khusus Rumah Sakit"},
    {"kode_item": "LENTERA_HUTAN", "nama_item": "Lentera Hutan", "efek": "COOLDOWN", "nilai": 10, "cooldown": 35,
     "map_specialty": "Hutan Pinus", "keterangan": "Cooldown skill berkurang lebih banyak, khusus Hutan Pinus"},
]


class MapItem(ABC):
    """Induk item dari katalog CSV lama."""

    def __init__(self, kode: str, name: str, cooldown: int, nilai: int,
                 map_specialty: str = None, keterangan: str = ""):
        self.name = name
        self.cooldown = cooldown
        self.map_specialty = map_specialty
        self.is_ultra_rare = False
        self.kode = kode
        self.nilai = nilai
        self.keterangan = keterangan
        self.remaining = 0

    @property
    def ready(self) -> bool:
        return self.remaining == 0

    def tick(self):
        if self.remaining > 0:
            self.remaining -= 1

    def is_active_on(self, game_map) -> bool:
        """Item umum aktif di semua peta; item khusus hanya di peta yang namanya cocok."""
        return self.map_specialty is None or self.map_specialty == game_map.name

    def upgrade(self, coins: int) -> bool:
        """Upgrade ke Ultra Rare (aturan dasar dari Item), lalu efek ikut naik 50%."""
        if coins < 100 or self.is_ultra_rare:
            return False
        self.is_ultra_rare = True
        self.cooldown = max(5, self.cooldown - 5)
        self.nilai = round(self.nilai * 1.5)
        return True

    def use(self, owner, match) -> bool:
        if not self.ready or not self.is_active_on(match.map):
            return False
        if self.activate(owner, match):
            self.remaining = self.cooldown
            return True
        return False

    @abstractmethod
    def activate(self, owner, match) -> bool:
        raise NotImplementedError


class HealItem(MapItem):
    """Pulihkan HP pemakai sebesar nilai."""

    def activate(self, owner, match) -> bool:
        if owner.hp >= owner.MAX_HP:
            return False
        owner.heal(self.nilai)
        if match.verbose:
            match.log(f"[ITEM] {owner.name} memakai {self.name}: HP +{self.nilai}!")
        return True


class CooldownItem(MapItem):
    """Kurangi sisa cooldown semua skill pemakai sebanyak nilai tick."""

    def activate(self, owner, match) -> bool:
        aktif = [s for s in owner.skills if s.remaining > 0]
        if not aktif:
            return False
        for s in aktif:
            s.remaining = max(0, s.remaining - self.nilai)
        if match.verbose:
            match.log(f"[ITEM] {owner.name} memakai {self.name}: cooldown skill -{self.nilai} tick!")
        return True


class GeneratorItem(MapItem):
    """Tambah progres generator terdekat yang belum selesai sebesar nilai.
    Pemakai harus berada dalam jarak RANGE dari generator itu."""

    RANGE = 2

    def activate(self, owner, match) -> bool:
        gen = match.map.nearest_unfinished_generator(owner.x, owner.y)
        if gen is None:
            return False
        if abs(gen.x - owner.x) + abs(gen.y - owner.y) > self.RANGE:
            return False
        gen.repair(match, self.nilai)
        if match.verbose:
            match.log(f"[ITEM] {owner.name} memakai {self.name}: generator ({gen.x},{gen.y}) +{self.nilai}!")
        return True


EFFECT_MAP = {
    "HEAL": HealItem,
    "COOLDOWN": CooldownItem,
    "GENERATOR": GeneratorItem,
}


def load_items_data() -> list:
    """Baca data/items.csv (dibuat otomatis dari DEFAULT_ITEMS_DATA bila belum ada/kosong)."""
    ITEMS_CSV.parent.mkdir(parents=True, exist_ok=True)
    if not ITEMS_CSV.exists() or ITEMS_CSV.stat().st_size == 0:
        with open(ITEMS_CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(DEFAULT_ITEMS_DATA[0].keys()))
            w.writeheader()
            w.writerows(DEFAULT_ITEMS_DATA)
    with open(ITEMS_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return rows or list(DEFAULT_ITEMS_DATA)


def buat_item(row: dict) -> MapItem:
    efek = str(row["efek"]).strip().upper()
    cls = EFFECT_MAP.get(efek)
    if cls is None:
        raise ValueError(f"Efek item '{efek}' di {ITEMS_CSV.name} tidak dikenali.")
    spec = str(row.get("map_specialty") or "").strip() or None
    return cls(
        kode=str(row["kode_item"]).strip().upper(),
        name=str(row["nama_item"]).strip(),
        cooldown=int(row["cooldown"]),
        nilai=int(row["nilai"]),
        map_specialty=spec,
        keterangan=str(row.get("keterangan") or "").strip(),
    )


def items_for_map(game_map, rows: list = None) -> list:
    """Semua item yang boleh dipakai di peta ini: item umum + item khusus peta itu."""
    rows = rows if rows is not None else load_items_data()
    items = [buat_item(r) for r in rows]
    return [it for it in items if it.is_active_on(game_map)]


def random_item_for_map(game_map, rng: random.Random = None, rows: list = None) -> MapItem:
    """Pilih satu item acak yang berlaku di peta ini."""
    rng = rng or random
    pilihan = items_for_map(game_map, rows)
    return rng.choice(pilihan) if pilihan else None
