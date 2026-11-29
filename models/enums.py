from enum import Enum, auto

class State(Enum):
    FREE = auto()
    IMPALED = auto()
    DEAD = auto()
    ESCAPED = auto()

class RankTier(Enum):
    BRONZE = 1
    SILVER = 2
    GOLD = 3
    PLATINUM = 4
    DIAMOND = 5
