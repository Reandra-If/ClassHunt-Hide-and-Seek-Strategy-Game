from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass

from models.enums import Arah, State
from models.skills import SpeedSkill, HealSkill, FlashlightSkill, DashSkill, StunSkill, InvisibleSkill


@dataclass
class StatPerforma:
    generator: int = 0
    penyelamatan: int = 0
    kabur: bool = False
    tangkapan: int = 0
    skill: int = 0
    item: int = 0


class Player(ABC):
    def __init__(self, name: str, x: int = 0, y: int = 0):
        self.name = name
        self.x = x
        self.y = y
        self.skills = []
        self.items = []
        self.stat = StatPerforma()
        self.stunned_ticks = 0
        self.state = State.FREE

    @property
    def posisi(self):
        return self.x, self.y

    def distance_to(self, other) -> int:
        return abs(self.x - other.x) + abs(self.y - other.y)

    def _langkah(self, match, tujuan) -> bool:
        if not match.map.bisa_dilalui(*tujuan):
            return False
        self.x, self.y = tujuan
        match.periksa_jebakan(self)
        return True

    def move_toward(self, match, tx: int, ty: int, steps: int = 1):
        for _ in range(steps):
            tujuan = match.map.langkah_berikutnya(self.posisi, (tx, ty))
            if tujuan == self.posisi:
                break
            self._langkah(match, tujuan)
            if self.stunned_ticks:
                break

    def tick(self):
        for kemampuan in (*self.skills, *self.items):
            kemampuan.tick()

    def giliran(self, match):
        if self.stunned_ticks:
            self.stunned_ticks -= 1
        else:
            self.act(match)

    def skill(self, cls):
        return next((s for s in self.skills if isinstance(s, cls)), None)

    @abstractmethod
    def act(self, match):
        pass


class Survivor(Player):
    ROLE = "SURVIVOR"
    MAX_HP = 100
    HIT_DAMAGE = 25
    IMPALE_SECONDS = 60

    def __init__(self, name: str, x: int = 0, y: int = 0):
        super().__init__(name, x, y)
        self.hp = self.MAX_HP
        self.gears = 0
        self.impale_timer = 0
        self.speed_boost_ticks = 0
        self.perisai_ticks = 0
        self.skills = [SpeedSkill(), HealSkill(), FlashlightSkill()]

    @property
    def level(self) -> int:
        return 1 + (self.gears // 2)

    @property
    def speed(self) -> int:
        return 2 if self.speed_boost_ticks > 0 else 1

    def skill_power(self) -> float:
        return (1 + 0.2 * (self.level - 1)) * (0.5 + 0.5 * (self.hp / self.MAX_HP))

    def take_hit(self, damage: int = HIT_DAMAGE):
        if not self.perisai_ticks:
            self.hp = max(0, self.hp - damage)

    def heal(self, amount: int):
        self.hp = min(self.MAX_HP, self.hp + amount)

    def akhir_tick(self):
        self.speed_boost_ticks = max(0, self.speed_boost_ticks - 1)
        self.perisai_ticks = max(0, self.perisai_ticks - 1)

    def teman_ditancap(self, match):
        return (s for s in match.survivors if s is not self and s.state == State.IMPALED)

    def selamatkan(self, target, match) -> bool:
        if target.state != State.IMPALED or self.distance_to(target) > 1:
            return False
        target.state = State.FREE
        target.hp = 50
        target.impale_timer = 0
        self.stat.penyelamatan += 1
        if match.verbose:
            match.log(f"[ACTION] {self.name} menyelamatkan {target.name}!")
        return True

    def kabur(self, match) -> bool:
        if self.posisi != match.map.exit_pos or not match.pintu_terbuka:
            return False
        self.state = State.ESCAPED
        self.stat.kabur = True
        if match.verbose:
            match.log(f"[ACTION] {self.name} KABUR dari pintu keluar!")
        return True

    def perbaiki(self, gen, match):
        gen.repair(match, 1, self)
        if gen.done:
            self.gears += 1

    def act(self, match):
        if self.state != State.FREE or self.stunned_ticks:
            return
        jarak_hunter = self.distance_to(match.hunter)
        if jarak_hunter <= 3:
            senter = self.skill(FlashlightSkill)
            if senter:
                senter.use(self, match)
        if jarak_hunter <= 5:
            boost = self.skill(SpeedSkill)
            if boost:
                boost.use(self, match)

        target = next(self.teman_ditancap(match), None)
        if target is not None:
            if not self.selamatkan(target, match):
                self.move_toward(match, *target.posisi, self.speed)
            return

        if match.pintu_terbuka:
            if not self.kabur(match):
                self.move_toward(match, *match.map.exit_pos, self.speed)
            return

        gen = match.map.nearest_unfinished_generator(*self.posisi)
        if gen is not None:
            if self.posisi == (gen.x, gen.y):
                self.perbaiki(gen, match)
            else:
                self.move_toward(match, gen.x, gen.y, self.speed)


class Hunter(Player):
    ROLE = "HUNTER"
    HIT_COOLDOWN = 2
    BASE_SPEED = 2

    def __init__(self, name: str, x: int = 10, y: int = 10):
        super().__init__(name, x, y)
        self.hit_cooldown = 0
        self.dash_ticks = 0
        self.invisible_ticks = 0
        self.detektor_ticks = 0
        self.pukulan_kuat = False
        self.semak_dicek = set()  # semak yang sudah didatangi pada putaran patroli ini
        self.ronda_semak = False
        self.jejak = None  # survivor terakhir yang dikejar (diingat bila masuk semak)
        self.skills = [DashSkill(), StunSkill(), InvisibleSkill()]

    @property
    def speed(self) -> int:
        return self.BASE_SPEED * 2 if self.dash_ticks > 0 else self.BASE_SPEED

    def _langkah(self, match, tujuan) -> bool:
        """Hunter memukul begitu bersebelahan, juga saat hanya melewati semak."""
        berhasil = super()._langkah(match, tujuan)
        if berhasil and not self.stunned_ticks:
            for survivor in match.free_survivors():
                if self.pukul(survivor, match):
                    break
        return berhasil

    def tick(self):
        super().tick()
        self.hit_cooldown = max(0, self.hit_cooldown - 1)

    def akhir_tick(self):
        self.dash_ticks = max(0, self.dash_ticks - 1)
        self.invisible_ticks = max(0, self.invisible_ticks - 1)
        self.detektor_ticks = max(0, self.detektor_ticks - 1)

    def terlihat(self, survivor, game_map) -> bool:
        return (self.detektor_ticks > 0 or survivor.posisi not in game_map.hiding_spots
                or self.distance_to(survivor) <= 1)

    def tujuan_patroli(self, match) -> tuple[int, int]:
        """Tujuan saat tidak ada survivor yang terlihat.

        Hunter menjaga generator (atau pintu keluar bila semua generator selesai), tetapi tiap kali
        tiba di sana ia memeriksa satu semak terdekat yang belum dicek. Semak dipilih tanpa melihat
        isinya, jadi survivor yang bersembunyi tetap tidak 'terbaca' dari jauh, namun juga tidak
        bisa bersembunyi selamanya.
        """
        peta = match.map
        gen = peta.nearest_unfinished_generator(*self.posisi)
        utama = (gen.x, gen.y) if gen else peta.exit_pos
        if self.posisi == utama:
            self.ronda_semak = True
        if self.ronda_semak and peta.hiding_spots:
            sisa = [p for p in peta.hiding_spots if p not in self.semak_dicek]
            if not sisa:  # semua semak sudah diperiksa: mulai putaran baru
                self.semak_dicek.clear()
                sisa = list(peta.hiding_spots)
            semak = min(sisa, key=lambda p: (abs(p[0] - self.x) + abs(p[1] - self.y), p))
            if abs(semak[0] - self.x) + abs(semak[1] - self.y) <= 1:
                self.semak_dicek.add(semak)  # sudah didatangi; survivor di sini pasti sudah terlihat
                self.ronda_semak = False
            else:
                return semak
        return utama

    def pukul(self, target, match) -> bool:
        if self.hit_cooldown or target.state != State.FREE or self.distance_to(target) > 1:
            return False
        target.take_hit(75 if self.pukulan_kuat else Survivor.HIT_DAMAGE)
        self.pukulan_kuat = False
        self.hit_cooldown = self.HIT_COOLDOWN
        if match.verbose:
            match.log(f"[ATTACK] {self.name} memukul {target.name}! HP tersisa: {target.hp}")
        if target.hp == 0:
            target.x, target.y = match.map.nearest_impale_point(*target.posisi)
            target.state = State.IMPALED
            target.impale_timer = Survivor.IMPALE_SECONDS
            self.stat.tangkapan += 1
            if match.verbose:
                match.log(f"[IMPALE] {target.name} tumbang dan ditancap di titik {target.posisi}!")
        return True

    def act(self, match):
        if self.stunned_ticks:
            return
        targets = [s for s in match.free_survivors() if self.terlihat(s, match.map)]
        if not targets:
            # Survivor yang terlihat masuk semak tetap didatangi, tidak langsung dilupakan
            jejak = self.jejak
            if jejak and jejak.state == State.FREE and jejak.posisi in match.map.hiding_spots:
                tujuan = jejak.posisi
            else:
                tujuan = self.tujuan_patroli(match)
            self.move_toward(match, *tujuan, self.speed)
            return

        target = self.jejak = min(targets, key=self.distance_to)
        dist = self.distance_to(target)
        if dist > 5:
            skill = self.skill(DashSkill)
        elif dist <= 3:
            skill = self.skill(StunSkill)
        else:
            skill = self.skill(InvisibleSkill)
        if skill:
            skill.use(self, match)
        if not self.pukul(target, match):
            self.move_toward(match, *target.posisi, self.speed)


class KontrolKeyboard:
    TICK_ANTREAN = 2  

    def __init__(self, *args):
        super().__init__(*args)
        self._antrean = deque()

    @property
    def batas_antrean(self) -> int:
        return max(1, self.speed) * self.TICK_ANTREAN

    def antre_gerak(self, arah: Arah):
        """Menambah satu langkah. Bila antrean penuh, langkah tertua dibuang agar arah
        terbaru tetap responsif dan karakter berhenti segera setelah tombol dilepas."""
        while len(self._antrean) >= self.batas_antrean:
            self._antrean.popleft()
        self._antrean.append(arah)

    def gerak_keyboard(self, match):
        for _ in range(min(self.speed, len(self._antrean))):
            dx, dy = self._antrean.popleft().value
            self._langkah(match, (self.x + dx, self.y + dy))
            if self.stunned_ticks:
                break


class SurvivorKontrol(KontrolKeyboard, Survivor):
    def act(self, match):
        self.gerak_keyboard(match)
        if any(self.selamatkan(teman, match) for teman in self.teman_ditancap(match)):
            return
        if self.kabur(match):
            return
        gen = match.map.nearest_unfinished_generator(*self.posisi)
        if gen is not None and self.posisi == (gen.x, gen.y):
            self.perbaiki(gen, match)


class HunterKontrol(KontrolKeyboard, Hunter):
    def act(self, match):
        self.gerak_keyboard(match)
        if self.stunned_ticks:
            return
        for target in match.free_survivors():
            if self.pukul(target, match):
                break
