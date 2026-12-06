from abc import ABC, abstractmethod

class Skill(ABC):
    def __init__(self, name: str, cooldown: int):
        self.name = name
        self.cooldown = cooldown
        self.remaining = 0

    @property
    def ready(self) -> bool:
        return self.remaining == 0

    def tick(self):
        if self.remaining > 0:
            self.remaining -= 1

    def configure(self, *, name: str, cooldown: int, radius=None, stun_ticks=None):
        self.name = name
        self.cooldown = cooldown
        if radius is not None and hasattr(self, "RADIUS"):
            self.RADIUS = radius
        if stun_ticks is not None and hasattr(self, "STUN_TICKS"):
            self.STUN_TICKS = stun_ticks
        return self

    def use(self, owner, match) -> bool:
        if not self.ready or not self.activate(owner, match):
            return False
        self.remaining = self.cooldown
        self._catat_penggunaan(owner, match)
        return True

    def _catat_penggunaan(self, owner, match):
        owner.stat.skill += 1

    @abstractmethod
    def activate(self, owner, match) -> bool:
        pass


class SpeedSkill(Skill):
    def __init__(self):
        super().__init__("Speed Boost", cooldown=15)

    def activate(self, owner, match) -> bool:
        durasi = max(1, round(3 * owner.skill_power()))
        owner.speed_boost_ticks = durasi
        if match.verbose:
            match.log(f"[SKILL] {owner.name} mengaktifkan Speed Boost selama {durasi} tick!")
        return True


class HealSkill(Skill):
    RADIUS = 2

    def __init__(self):
        super().__init__("Heal", cooldown=30)

    def activate(self, owner, match) -> bool:
        target = None
        for s in match.survivors:
            if s != owner and s.state.name == "FREE" and owner.distance_to(s) <= self.RADIUS and s.hp < s.MAX_HP:
                target = s
                break
        if target:
            heal_amount = round(30 * owner.skill_power())
            target.heal(heal_amount)
            if match.verbose:
                match.log(f"[SKILL] {owner.name} menyembuhkan {target.name} sebesar {heal_amount} HP!")
            return True
        return False


class FlashlightSkill(Skill):
    RADIUS = 3
    STUN_TICKS = 2

    def __init__(self):
        super().__init__("Senter (Flashlight)", cooldown=25)

    def activate(self, owner, match) -> bool:
        hunter = match.hunter
        if owner.distance_to(hunter) <= self.RADIUS and hunter.invisible_ticks == 0:
            hunter.stunned_ticks = max(hunter.stunned_ticks, self.STUN_TICKS)
            if match.verbose:
                match.log(f"[SKILL] {owner.name} menyenter {hunter.name}! Hunter ter-stun {self.STUN_TICKS} tick.")
            return True
        return False


class DashSkill(Skill):
    def __init__(self):
        super().__init__("Dash", cooldown=12)

    def activate(self, owner, match) -> bool:
        owner.dash_ticks = 4
        if match.verbose:
            match.log(f"[SKILL] {owner.name} (Hunter) mengaktifkan Dash!")
        return True


class StunSkill(Skill):
    RADIUS = 3
    STUN_TICKS = 3

    def __init__(self):
        super().__init__("Hunter Stun", cooldown=20)

    def activate(self, owner, match) -> bool:
        hit_any = False
        for s in match.free_survivors():
            if owner.distance_to(s) <= self.RADIUS:
                s.stunned_ticks = max(s.stunned_ticks, self.STUN_TICKS)
                hit_any = True
        if hit_any and match.verbose:
            match.log(f"[SKILL] {owner.name} meng-stun survivor dalam radius {self.RADIUS}!")
        return hit_any


class InvisibleSkill(Skill):
    def __init__(self):
        super().__init__("Invisibility", cooldown=30)

    def activate(self, owner, match) -> bool:
        owner.invisible_ticks = 5
        if match.verbose:
            match.log(f"[SKILL] {owner.name} menjadi transparan!")
        return True
