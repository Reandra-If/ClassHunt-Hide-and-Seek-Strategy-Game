from abc import ABC, abstractmethod
from models.enums import State
from models.skills import SpeedSkill, HealSkill, FlashlightSkill, DashSkill, StunSkill, InvisibleSkill

class Player(ABC):
    def __init__(self, name: str, x: int = 0, y: int = 0):
        self.name = name
        self.x = x
        self.y = y
        self.skills = []

    def distance_to(self, other) -> int:
        return abs(self.x - other.x) + abs(self.y - other.y)

    def move_toward(self, tx: int, ty: int, steps: int = 1):
        for _ in range(steps):
            if self.x < tx:
                self.x += 1
            elif self.x > tx:
                self.x -= 1
            elif self.y < ty:
                self.y += 1
            elif self.y > ty:
                self.y -= 1

    def tick(self):
        for s in self.skills:
            s.tick()

    @abstractmethod
    def act(self, match):
        pass


class Survivor(Player):
    MAX_HP = 100
    HIT_DAMAGE = 25
    IMPALE_SECONDS = 60

    def __init__(self, name: str, x: int = 0, y: int = 0):
        super().__init__(name, x, y)
        self.hp = self.MAX_HP
        self.gears = 0
        self.state = State.FREE
        self.impale_timer = 0
        self.speed_boost_ticks = 0
        self.stunned_ticks = 0
        self.skills = [SpeedSkill(), HealSkill(), FlashlightSkill()]

    @property
    def level(self) -> int:
        return 1 + (self.gears // 2)

    @property
    def speed(self) -> int:
        return 2 if self.speed_boost_ticks > 0 else 1

    def skill_power(self) -> float:
        return (1 + 0.2 * (self.level - 1)) * (0.5 + 0.5 * (self.hp / self.MAX_HP))

    def skill(self, cls):
        for s in self.skills:
            if isinstance(s, cls):
                return s
        return None

    def take_hit(self):
        self.hp = max(0, self.hp - self.HIT_DAMAGE)

    def heal(self, amount: int):
        self.hp = min(self.MAX_HP, self.hp + amount)

    def tick(self):
        super().tick()
        if self.speed_boost_ticks > 0:
            self.speed_boost_ticks -= 1
        if self.stunned_ticks > 0:
            self.stunned_ticks -= 1

    def act(self, match):
        if self.state != State.FREE or self.stunned_ticks > 0:
            return

        # Prioritas 1: Gunakan Skill jika perlu
        if self.distance_to(match.hunter) <= 3 and match.hunter.invisible_ticks == 0:
            fl = self.skill(FlashlightSkill)
            if fl and fl.ready:
                fl.use(self, match)

        if self.distance_to(match.hunter) <= 5:
            sp = self.skill(SpeedSkill)
            if sp and sp.ready:
                sp.use(self, match)

        # Prioritas 2: Tolong teman yang ditancap
        impaled_friends = [s for s in match.survivors if s != self and s.state == State.IMPALED]
        if impaled_friends:
            target = impaled_friends[0]
            if self.distance_to(target) <= 1:
                target.state = State.FREE
                target.hp = 50
                target.impale_timer = 0
                if match.verbose:
                    match.log(f"[ACTION] {self.name} menyelamatkan {target.name}!")
            else:
                self.move_toward(target.x, target.y, self.speed)
            return

        # Prioritas 3: Pintu keluar jika terbuka
        if match.map.exit_open:
            ex, ey = match.map.exit_pos
            if self.x == ex and self.y == ey:
                self.state = State.ESCAPED
                if match.verbose:
                    match.log(f"[ACTION] {self.name} KABUR dari pintu keluar!")
            else:
                self.move_toward(ex, ey, self.speed)
            return

        # Prioritas 4: Kerjakan generator
        gen = match.map.nearest_unfinished_generator(self.x, self.y)
        if gen:
            if self.x == gen.x and self.y == gen.y:
                gen.repair(match, 1)
                if gen.done:
                    self.gears += 1
            else:
                self.move_toward(gen.x, gen.y, self.speed)


class Hunter(Player):
    HIT_COOLDOWN = 2
    BASE_SPEED = 2

    def __init__(self, name: str, x: int = 10, y: int = 10):
        super().__init__(name, x, y)
        self.stunned_ticks = 0
        self.hit_cooldown = 0
        self.dash_ticks = 0
        self.invisible_ticks = 0
        self.skills = [DashSkill(), StunSkill(), InvisibleSkill()]

    @property
    def speed(self) -> int:
        return self.BASE_SPEED * 2 if self.dash_ticks > 0 else self.BASE_SPEED

    def skill(self, cls):
        for s in self.skills:
            if isinstance(s, cls):
                return s
        return None

    def tick(self):
        super().tick()
        if self.stunned_ticks > 0:
            self.stunned_ticks -= 1
        if self.hit_cooldown > 0:
            self.hit_cooldown -= 1
        if self.dash_ticks > 0:
            self.dash_ticks -= 1
        if self.invisible_ticks > 0:
            self.invisible_ticks -= 1

    def act(self, match):
        if self.stunned_ticks > 0:
            return

        free_targets = match.free_survivors()
        if not free_targets:
            return

        target = min(free_targets, key=lambda s: self.distance_to(s))
        dist = self.distance_to(target)

        # Coba aktifkan skill bot
        if dist > 5:
            d = self.skill(DashSkill)
            if d and d.ready:
                d.use(self, match)
        elif dist <= 3:
            st = self.skill(StunSkill)
            if st and st.ready:
                st.use(self, match)
        elif dist <= 7:
            inv = self.skill(InvisibleSkill)
            if inv and inv.ready:
                inv.use(self, match)

        # Pukul target jika dalam jangkauan
        if dist <= 1 and self.hit_cooldown == 0:
            target.take_hit()
            self.hit_cooldown = self.HIT_COOLDOWN
            if match.verbose:
                match.log(f"[ATTACK] {self.name} memukul {target.name}! HP tersisa: {target.hp}")
            if target.hp <= 0:
                imp_pt = match.map.nearest_impale_point(target.x, target.y)
                target.x, target.y = imp_pt
                target.state = State.IMPALED
                target.impale_timer = Survivor.IMPALE_SECONDS
                if match.verbose:
                    match.log(f"[IMPALE] {target.name} tumbang dan ditancap di titik {imp_pt}!")
        else:
            self.move_toward(target.x, target.y, self.speed)
