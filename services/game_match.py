import random
from models.map_models import GameMap, make_factory_map
from models.entities import Survivor, Hunter
from models.enums import State

class Match:
    TIME_LIMIT = 300
    MIN_ESCAPE = 3

    def __init__(self, player_names: list, game_map: GameMap = None, seed=None, verbose: bool = True):
        if len(player_names) != 6:
            raise ValueError("Match memerlukan tepat 6 pemain!")
        self.logs = []
        self.rng = random.Random(seed)
        self.verbose = verbose
        self.map = game_map if game_map else make_factory_map()
        self.time = 0
        self.winner = None

        names_copy = list(player_names)
        self.rng.shuffle(names_copy)
        hunter_name = names_copy.pop()
        self.hunter = Hunter(hunter_name, 10, 10)
        self.survivors = [Survivor(name, self.rng.randint(0, 4), self.rng.randint(0, 4)) for name in names_copy]

        if self.verbose:
            self.log(f"Match dimulai di {self.map.name}! Hunter: {self.hunter.name}, Survivors: {[s.name for s in self.survivors]}")

    def log(self, msg: str):
        line = f"[{self.time:03d}s] {msg}"
        self.logs.append(line)
        print(line)

    def free_survivors(self):
        return [s for s in self.survivors if s.state == State.FREE]

    def _check_end(self) -> bool:
        escaped_count = sum(1 for s in self.survivors if s.state == State.ESCAPED)
        dead_count = sum(1 for s in self.survivors if s.state == State.DEAD)
        active_count = len(self.survivors) - escaped_count - dead_count

        if escaped_count >= self.MIN_ESCAPE:
            self.winner = "SURVIVOR"
            return True

        if active_count == 0 or self.time >= self.TIME_LIMIT:
            self.winner = "HUNTER"
            return True

        return False

    def step(self):
        if self.winner is not None:
            return

        self.time += 1

        # Tick & act survivors
        for s in self.survivors:
            s.tick()
            if s.state == State.IMPALED:
                s.impale_timer -= 1
                if s.impale_timer <= 0:
                    s.state = State.DEAD
                    if self.verbose:
                        self.log(f"[ELIMINATED] {s.name} mati di titik tancap!")
            elif s.state == State.FREE:
                s.act(self)

        # Tick & act hunter
        self.hunter.tick()
        self.hunter.act(self)

        self._check_end()

    def run(self) -> str:
        while self.winner is None:
            self.step()
        if self.verbose:
            self.log(f"Match Selesai! Pemenang: {self.winner}")
        return self.winner
