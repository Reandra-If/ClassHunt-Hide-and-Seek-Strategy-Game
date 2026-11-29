from models.enums import RankTier

class RankSystem:
    STARS_PER_RANK = 10

    def __init__(self, tier: RankTier = RankTier.BRONZE, stars: int = 0):
        self.tier = tier
        self.stars = stars

    def add_win(self):
        self.stars += 1
        if self.stars >= self.STARS_PER_RANK:
            if self.tier.value < RankTier.DIAMOND.value:
                self.tier = RankTier(self.tier.value + 1)
                self.stars = 0

    def add_loss(self):
        if self.stars > 0:
            self.stars -= 1
        elif self.tier.value > RankTier.BRONZE.value:
            self.tier = RankTier(self.tier.value - 1)
            self.stars = self.STARS_PER_RANK - 1

    def __repr__(self):
        return f"{self.tier.name} ({self.stars}★)"


class Item:
    def __init__(self, name: str, cooldown: int, map_specialty: str = None):
        self.name = name
        self.cooldown = cooldown
        self.is_ultra_rare = False
        self.map_specialty = map_specialty

    def upgrade(self, coins: int) -> bool:
        if coins >= 100 and not self.is_ultra_rare:
            self.is_ultra_rare = True
            self.cooldown = max(5, self.cooldown - 5)
            return True
        return False


class Character:
    def __init__(self, name: str, is_mc: bool = False, preferred_item: Item = None):
        self.name = name
        self.is_mc = is_mc
        self.preferred_item = preferred_item


class RoomPlayer:
    def __init__(self, nickname: str, rank_system: RankSystem, character: Character = None):
        self.nickname = nickname
        self.rank_system = rank_system
        self.character = character

    @property
    def rank_level(self) -> int:
        return self.rank_system.tier.value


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

    def add_member(self, player: RoomPlayer) -> bool:
        if len(self.members) >= self.MAX_SLOTS:
            return False
        # Cek selisih rank maksimal 1 tingkat
        if abs(player.rank_level - self.highest_rank_level) > 1:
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
