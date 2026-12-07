import random
from models.map_models import GameMap, make_factory_map
from models.entities import Survivor, Hunter, SurvivorKontrol, HunterKontrol
from models.enums import Arah, State
from models.item_models import KatalogItem
from models.reward_models import PerformaPemain


class Match:
    TIME_LIMIT = 600
    MIN_ESCAPE = 3

    def __init__(
        self,
        player_names: list,
        game_map: GameMap = None,
        seed=None,
        verbose: bool = True,
        hunter_name: str = None,
        on_log=None,
        controlled_name: str = None,
        item_user: dict = None,
    ):
        if len(player_names) != 6 or len(set(player_names)) != 6:
            raise ValueError("Match memerlukan tepat 6 pemain unik!")
        if controlled_name is not None and controlled_name not in player_names:
            raise ValueError(f"Pemain yang dikontrol '{controlled_name}' tidak ditemukan.")
        self.logs = []
        self.rng = random.Random(seed)
        self.verbose = verbose
        self.on_log = on_log
        self.map = game_map if game_map else make_factory_map()
        self.time = 0
        self.winner = None
        self.jebakan = set()
        self.palang_ticks = 0

        if hunter_name is not None:
            if hunter_name not in player_names:
                raise ValueError(f"Hunter '{hunter_name}' tidak ditemukan dalam daftar pemain.")
            survivor_names = [name for name in player_names if name != hunter_name]
            self.rng.shuffle(survivor_names)
            chosen_hunter = hunter_name
        else:
            names_copy = list(player_names)
            self.rng.shuffle(names_copy)
            chosen_hunter = names_copy.pop()
            survivor_names = names_copy

        kelas_hunter = HunterKontrol if chosen_hunter == controlled_name else Hunter
        self.hunter = kelas_hunter(chosen_hunter, *self.map.spawn_seeker)
        posisi_survivor = self.rng.sample(self.map.spawn_hider, k=5)
        self.survivors = [
            (SurvivorKontrol if name == controlled_name else Survivor)(name, *posisi)
            for name, posisi in zip(survivor_names, posisi_survivor)
        ]
        self.controlled_player = next(
            (p for p in (self.hunter, *self.survivors) if p.name == controlled_name), None
        )
        if self.controlled_player is not None:
            self.controlled_player.items = KatalogItem.untuk_match(
                item_user or {}, self.controlled_player.ROLE, self.map.name,
            )

        if self.verbose:
            self.log(
                f"Match dimulai di {self.map.name}! Hunter: {self.hunter.name}, "
                f"Survivors: {[s.name for s in self.survivors]}"
            )

    def log(self, msg: str):
        line = f"[{self.time:03d}s] {msg}"
        self.logs.append(line)
        if self.on_log is not None:
            self.on_log(line)
        elif self.verbose:
            print(line)

    def free_survivors(self):
        return [s for s in self.survivors if s.state == State.FREE]

    @property
    def pintu_terbuka(self) -> bool:
        return self.map.exit_open and self.palang_ticks == 0

    def periksa_jebakan(self, pemain):
        if pemain is self.hunter and pemain.posisi in self.jebakan:
            self.jebakan.remove(pemain.posisi)
            pemain.stunned_ticks = max(pemain.stunned_ticks, 3)
            if self.verbose:
                self.log(f"[ACTION] {pemain.name} menginjak jebakan dan terkena stun!")

    def antre_gerak(self, arah: Arah | str) -> bool:
        pemain = self.controlled_player
        if self.winner is not None or pemain is None or pemain.state != State.FREE:
            return False
        if isinstance(arah, str):
            arah = Arah.__members__.get(arah.upper())
        if not isinstance(arah, Arah):
            return False
        pemain.antre_gerak(arah)
        return True

    def gunakan_skill(self, indeks: int) -> tuple[bool, str]:
        return self._gunakan("skills", indeks, "Skill")

    def gunakan_item(self, indeks: int) -> tuple[bool, str]:
        return self._gunakan("items", indeks, "Item")

    def _gunakan(self, atribut: str, indeks: int, jenis: str) -> tuple[bool, str]:
        pemain = self.controlled_player
        if self.winner is not None or pemain is None:
            return False, "Kontrol pemain tidak aktif."
        if pemain.state != State.FREE or pemain.stunned_ticks:
            return False, f"{jenis} tidak dapat dipakai dalam kondisi karakter saat ini."
        pilihan = getattr(pemain, atribut)
        if not 0 <= indeks < len(pilihan):
            return False, f"{jenis} tidak tersedia di slot ini."
        aksi = pilihan[indeks]
        if not aksi.ready:
            return False, f"{aksi.name} masih dalam cooldown ({aksi.remaining} tick)."
        if not aksi.use(pemain, self):
            return False, f"Syarat penggunaan {aksi.name} belum terpenuhi."
        return True, f"{aksi.name} digunakan."

    def performa_semua(self) -> dict[str, PerformaPemain]:
        return {
            p.name: PerformaPemain(
                generator=p.stat.generator,
                penyelamatan=p.stat.penyelamatan,
                kabur=p.stat.kabur,
                tumbang=p.state in (State.IMPALED, State.DEAD),
                tangkapan=p.stat.tangkapan,
                skill=p.stat.skill,
                item=p.stat.item,
            )
            for p in (self.hunter, *self.survivors)
        }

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

        for s in self.survivors:
            s.tick()
            if s.state == State.IMPALED:
                s.impale_timer -= 1
                if s.impale_timer <= 0:
                    s.state = State.DEAD
                    if self.verbose:
                        self.log(f"[ELIMINATED] {s.name} mati di titik tancap!")
            elif s.state == State.FREE:
                s.giliran(self)

        self.hunter.tick()
        self.periksa_jebakan(self.hunter)
        self.hunter.giliran(self)

        for pemain in (self.hunter, *self.survivors):
            pemain.akhir_tick()
        self.palang_ticks = max(0, self.palang_ticks - 1)

        self._check_end()

    def run(self) -> str:
        while self.winner is None:
            self.step()
        if self.verbose:
            self.log(f"Match Selesai! Pemenang: {self.winner}")
        return self.winner
