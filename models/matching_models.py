from models.enums import RankTier
from models.item_models import Item
from models.session_models import GameSession

HUNTER_WINDOW = 10
MAX_HUNTER = 3


class RankSystem:
    STARS_PER_RANK = 10

    def __init__(self, tier: RankTier = RankTier.BRONZE, stars: int = 0):
        self.tier = tier
        self.stars = min(stars, self.STARS_PER_RANK - 1)

    def poin_total(self) -> int:
        return (self.tier.value - 1) * self.STARS_PER_RANK + self.stars

    def _ubah_poin(self, perubahan: int):
        maksimum = RankTier.DIAMOND.value * self.STARS_PER_RANK - 1
        total = max(0, min(maksimum, self.poin_total() + perubahan))
        tingkat, self.stars = divmod(total, self.STARS_PER_RANK)
        self.tier = RankTier(tingkat + 1)

    def add_win(self, poin: int = 1):
        self._ubah_poin(poin)

    def add_loss(self, poin: int = 1):
        self._ubah_poin(-poin)

    def __repr__(self):
        return f"{self.tier.name} ({self.stars}/10 poin)"


class Character:
    def __init__(self, name: str, is_mc: bool = False, preferred_item: Item = None):
        self.name = name
        self.is_mc = is_mc
        self.preferred_item = preferred_item


class RoomPlayer:
    def __init__(
        self,
        nickname: str,
        rank_system: RankSystem,
        character: Character = None,
        recent_roles: list = None,
        *,
        koin: int = 0,
        xp: int = 0,
        total_menang: int = 0,
        total_kalah: int = 0,
        riwayat_map: dict = None,
        sesi: GameSession = None,
        inventaris: dict = None,
        email: str = "",
        password_hash: str = "",
        riwayat_sesi: list = None,
    ):
        self.nickname = nickname
        self.email = email
        self.password_hash = password_hash
        self.rank_system = rank_system
        self.character = character
        self.koin = koin
        self.xp = xp
        self.total_menang = total_menang
        self.total_kalah = total_kalah
        self.riwayat_map = dict(riwayat_map or {})
        self.sesi = sesi
        self.riwayat_sesi = list(riwayat_sesi or [])  # session yang sudah selesai, terlama dulu
        self.inventaris = dict(inventaris or {})
        self.recent_roles = []
        if recent_roles:
            for r in recent_roles[-HUNTER_WINDOW:]:
                self.recent_roles.append(self._normalize_role(r))

    @staticmethod
    def _normalize_role(role: str) -> str:
        val = str(role).strip().upper()
        if val in ("H", "HUNTER"):
            return "H"
        if val in ("S", "SURVIVOR"):
            return "S"
        raise ValueError(f"Role '{role}' tidak valid. Gunakan 'H' atau 'S'.")

    @property
    def rank_level(self) -> int:
        return self.rank_system.tier.value

    def hunter_count(self) -> int:
        return sum(1 for r in self.recent_roles[-HUNTER_WINDOW:] if r == "H")

    def record_role(self, role: str):
        norm = self._normalize_role(role)
        self.recent_roles.append(norm)
        if len(self.recent_roles) > HUNTER_WINDOW:
            self.recent_roles = self.recent_roles[-HUNTER_WINDOW:]


class Room:
    MAX_SLOTS = 6

    def __init__(self, host: RoomPlayer):
        self.slots = [None] * self.MAX_SLOTS
        self.slots[0] = host
        self.room_id = id(self) % 100000

    @property
    def host(self) -> RoomPlayer:
        return self.slots[0]

    @property
    def members(self) -> list:
        return [p for p in self.slots if p is not None]

    @property
    def highest_rank_level(self) -> int:
        return max(p.rank_level for p in self.members)

    @property
    def lowest_rank_level(self) -> int:
        return min(p.rank_level for p in self.members)

    def is_rank_valid(self) -> bool:
        """True bila selisih tier terendah ke tertinggi anggota room <= 1.
        Bisa berubah jadi False setelah match, karena rank tiap anggota naik/turun sendiri-sendiri."""
        return (self.highest_rank_level - self.lowest_rank_level) <= 1

    def can_accept(self, player: RoomPlayer) -> bool:
        if len(self.members) >= self.MAX_SLOTS:
            return False
        if any(m.nickname == player.nickname for m in self.members):
            return False
        if not self.members:
            return True
        levels = [m.rank_level for m in self.members] + [player.rank_level]
        return (max(levels) - min(levels)) <= 1

    def add_member(self, player: RoomPlayer) -> bool:
        if not self.can_accept(player):
            return False
        for i in range(self.MAX_SLOTS):
            if self.slots[i] is None:
                self.slots[i] = player
                return True
        return False

    def remove_member(self, player: RoomPlayer):
        if player in self.slots:
            idx = self.slots.index(player)
            self.slots[idx] = None
            self._reorganize_slots()

    def _reorganize_slots(self):
        active_members = self.members
        self.slots = [None] * self.MAX_SLOTS
        for i, m in enumerate(active_members):
            self.slots[i] = m
