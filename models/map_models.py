from collections import deque


class Generator:
    def __init__(self, x: int, y: int, needed: int = 40):
        self.x = x
        self.y = y
        self.needed = needed
        self.progress = 0
        self.kontributor = set()

    @property
    def done(self) -> bool:
        return self.progress >= self.needed

    def repair(self, match, survivor_count: int, pemain=None):
        if not self.done:
            if pemain is not None:
                self.kontributor.add(pemain)
            self.progress = min(self.needed, self.progress + survivor_count)
            if self.done:
                for kontributor in self.kontributor:
                    kontributor.stat.generator += 1
                self.kontributor.clear()
                if match.verbose:
                    match.log(f"[MAP] Generator di ({self.x},{self.y}) SELESAI dinyalakan!")


class GameMap:
    MIN_JARAK_SPAWN = 8  

    def __init__(self, name: str, width: int = 20, height: int = 20, tema: str = ""):
        self.name = name
        self.width = width
        self.height = height
        self.tema = tema
        self.obstacles = frozenset()
        self.hiding_spots = frozenset()
        self.generators = []
        self.impale_points = []
        self.exit_pos = (width - 1, height - 1)
        self.spawn_seeker = (width // 2, height // 2)
        self.spawn_hider = [(x, y) for x, y in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0))
                            if x < width and y < height]
        self._cache_jalur = {}
        self._dinding_cache = self.obstacles

    @property
    def exit_open(self) -> bool:
        return all(g.done for g in self.generators)

    def bisa_dilalui(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height and (x, y) not in self.obstacles

    def _jalur_ke(self, tujuan):
        if self._dinding_cache != self.obstacles:
            self._cache_jalur.clear()
            self._dinding_cache = frozenset(self.obstacles)
        if tujuan not in self._cache_jalur:
            arah_pulang = {}
            if self.bisa_dilalui(*tujuan):
                arah_pulang[tujuan] = tujuan
                antrean = deque([tujuan])
                while antrean:
                    x, y = sekarang = antrean.popleft()
                    for tetangga in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if tetangga not in arah_pulang and self.bisa_dilalui(*tetangga):
                            arah_pulang[tetangga] = sekarang
                            antrean.append(tetangga)
            self._cache_jalur[tujuan] = arah_pulang
        return self._cache_jalur[tujuan]

    def langkah_berikutnya(self, asal, tujuan):
        return self._jalur_ke(tujuan).get(asal, asal)

    def jarak_jalur(self, asal, tujuan):
        """Jumlah langkah terpendek antar dua petak (memperhitungkan dinding), None bila tak terjangkau."""
        arah_pulang = self._jalur_ke(tujuan)
        if asal not in arah_pulang:
            return None
        langkah = 0
        while asal != tujuan:
            asal = arah_pulang[asal]
            langkah += 1
        return langkah

    def validasi(self) -> bool:
        titik = [
            self.spawn_seeker, *self.spawn_hider, self.exit_pos, *self.impale_points,
            *self.hiding_spots, *((g.x, g.y) for g in self.generators),
        ]
        terjangkau = self._jalur_ke(self.spawn_seeker)
        return (
            self.width > 0 and self.height > 0
            and len(set(self.spawn_hider)) >= 5
            and all((self.jarak_jalur(p, self.spawn_seeker) or 0) >= self.MIN_JARAK_SPAWN
                    for p in self.spawn_hider)
            and self.spawn_seeker not in self.spawn_hider
            and bool(self.generators) and bool(self.impale_points)
            and all(p in terjangkau for p in titik)
        )

    @classmethod
    def dari_layout(cls, name: str, tema: str, layout: str):
        baris = layout.strip().splitlines()
        if not baris or any(len(row) != len(baris[0]) for row in baris):
            raise ValueError(f"Ukuran baris layout {name} tidak seragam.")
        titik = {simbol: [] for simbol in "#HGIESh."}
        for y, row in enumerate(baris):
            for x, simbol in enumerate(row):
                if simbol not in titik:
                    raise ValueError(f"Simbol '{simbol}' tidak dikenali pada layout {name}.")
                titik[simbol].append((x, y))
        if len(titik["S"]) != 1 or len(titik["E"]) != 1:
            raise ValueError(f"Layout {name} memerlukan satu spawn hunter dan satu pintu keluar.")
        peta = cls(name, len(baris[0]), len(baris), tema)
        peta.obstacles = frozenset(titik["#"])
        peta.hiding_spots = frozenset(titik["H"])
        peta.generators = [Generator(x, y) for x, y in titik["G"]]
        peta.impale_points = titik["I"]
        peta.exit_pos = titik["E"][0]
        peta.spawn_seeker = titik["S"][0]
        peta.spawn_hider = titik["h"]
        if not peta.validasi():
            raise ValueError(f"Layout {name} memiliki titik penting yang hilang atau terhalang.")
        return peta

    def nearest_unfinished_generator(self, x: int, y: int):
        return min(
            (g for g in self.generators if not g.done),
            key=lambda g: abs(g.x - x) + abs(g.y - y),
            default=None,
        )

    def nearest_impale_point(self, x: int, y: int):
        return min(self.impale_points, key=lambda p: abs(p[0] - x) + abs(p[1] - y))


def make_classroom_map() -> GameMap:
    return GameMap.dari_layout("Ruang Kelas Utama", "Meja dan lemari", """
##################
#h.....H....h....#
#..###h.###..##..#
#.....G..........#
#..###..###..##..#
#..h.........I...#
#..###..###.G##..#
#............H...#
#..###..###..##.h#
#G.....S.........#
#..............IE#
##################
""")


def make_library_map() -> GameMap:
    return GameMap.dari_layout("Perpustakaan Sekolah", "Deretan rak buku", """
####################
#..H...............#
#.h#.#.#.#.#.#.#...#
#..#.#.#.#.#S#.#.I.#
#.G#.#.#.#.#.#.#...#
#..................#
#..#.#.#.#.#.#.#..h#
#..#.#.#.#.#.#.#...#
#..#h#.#.#.#.#.#...#
#..#.#.#.#.#.#G#...#
#..h....G.......H..#
#....h.........I.E.#
####################
""")


def make_computer_lab_map() -> GameMap:
    return GameMap.dari_layout("Laboratorium Komputer", "Meja komputer dan kabel", """
######################
#..........H........h#
#..######S.######....#
#..................I.#
#....######..######..#
#....................#
#..######..######....#
#....................#
#....######..######..#
#.G.................h#
#..######h.######....#
#.h.............H..I.#
#......h...G...G....E#
######################
""")


def make_courtyard_map() -> GameMap:
    return GameMap.dari_layout("Lapangan & Koridor", "Lapangan terbuka dan lorong", """
########################
#h.......#..........h..#
#........#.###########.#
#........#.#.........#.#
#........#.#.H.......#.#
#G.......#.#.........#.#
#........h...#######.#.#
#......G.#.#.........#.#
#........#.#.........#.#
#..S.....#.#.........#.#
#....I...#.#.........#.#
#........#.###.#######.#
#........#.....h....h..#
#........#..H.G..I....E#
########################
""")


def make_canteen_map() -> GameMap:
    return GameMap.dari_layout("Kantin & Taman Belakang", "Meja kantin dan tanaman", """
#######################
#h....................#
#..###..###..###.S##..#
#.....................#
#..###.G###..###..##..#
#G..............I.....#
#..###..###h.###..##..#
#.....................#
#####.######.######.###
#....H.....#.......H.h#
#...###....#..###G....#
#..........#..........#
#..###...........###..#
#.............h.......#
#......h........I....E#
#######################
""")


def make_factory_map() -> GameMap:
    return GameMap.dari_layout("Pabrik Tua", "Mesin dan lorong pabrik", """
####################
#h...h......G......#
#......######......#
#......#.......I...#
#......#..###...G..#
#......#..#........#
#h.....#..#..####..#
#.........#........#
#..###..I.#........#
#......###.........#
#h........S........#
#..####........##..#
#..G......##.......#
#..H......##.......#
#....###...........#
#....#......###....#
#....#.............#
#..h............H..#
#................E.#
####################
""")


class KatalogMap:
    ROTASI = {
        "Ruang Kelas Utama": make_classroom_map,
        "Perpustakaan Sekolah": make_library_map,
        "Laboratorium Komputer": make_computer_lab_map,
        "Lapangan & Koridor": make_courtyard_map,
        "Kantin & Taman Belakang": make_canteen_map,
    }

    @classmethod
    def buat(cls, nama: str) -> GameMap:
        if nama == "Pabrik Tua":
            return make_factory_map()
        return cls.ROTASI[nama]()


class Season:
    def __init__(self, season_number: int, maps: list):
        self.season_number = season_number
        self.maps = maps

    def get_random_map(self, rng):
        return rng.choice(self.maps)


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
