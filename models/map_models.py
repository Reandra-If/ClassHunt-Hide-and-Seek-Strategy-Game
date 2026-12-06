import math

class Generator:
    def __init__(self, x: int, y: int, needed: int = 40):
        self.x = x
        self.y = y
        self.needed = needed
        self.progress = 0

    @property
    def done(self) -> bool:
        return self.progress >= self.needed

    def repair(self, match, survivor_count: int):
        if not self.done:
            self.progress += survivor_count
            if self.done:
                if match.verbose:
                    match.log(f"[MAP] Generator di ({self.x},{self.y}) SELESAI dinyalakan!")


class GameMap:
    def __init__(self, name: str, width: int = 20, height: int = 20):
        self.name = name
        self.width = width
        self.height = height
        self.generators = []
        self.impale_points = []
        self.exit_pos = (19, 19)

    @property
    def exit_open(self) -> bool:
        return all(g.done for g in self.generators)

    def nearest_unfinished_generator(self, x: int, y: int):
        unfinished = [g for g in self.generators if not g.done]
        if not unfinished:
            return None
        return min(unfinished, key=lambda g: abs(g.x - x) + abs(g.y - y))

    def nearest_impale_point(self, x: int, y: int):
        return min(self.impale_points, key=lambda p: abs(p[0] - x) + abs(p[1] - y))


class Season:
    def __init__(self, season_number: int, maps: list):
        self.season_number = season_number
        self.maps = maps  # 3 maps per season

    def get_random_map(self, rng):
        return rng.choice(self.maps)


def make_factory_map() -> GameMap:
    m = GameMap("Pabrik Tua", 20, 20)
    m.generators = [Generator(3, 12), Generator(10, 4), Generator(15, 15)]
    m.impale_points = [(8, 8), (17, 3)]
    m.exit_pos = (19, 19)
    return m

def make_hospital_map() -> GameMap:
    m = GameMap("Rumah Sakit", 20, 20)
    m.generators = [Generator(2, 9), Generator(9, 16), Generator(17, 6)]
    m.impale_points = [(6, 6), (14, 14)]
    m.exit_pos = (19, 0)
    return m

def make_forest_map() -> GameMap:
    m = GameMap("Hutan Pinus", 20, 20)
    m.generators = [Generator(5, 17), Generator(13, 7), Generator(18, 14)]
    m.impale_points = [(4, 8), (15, 2)]
    m.exit_pos = (0, 19)
    return m