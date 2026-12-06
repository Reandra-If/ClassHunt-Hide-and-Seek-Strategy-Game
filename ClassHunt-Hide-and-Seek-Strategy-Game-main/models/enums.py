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


class Arah(Enum):
    W = (0, -1)
    A = (-1, 0)
    S = (0, 1)
    D = (1, 0)
