from dataclasses import dataclass, field

FPS = 60
DURATION = FPS * 5
RECOVERY = FPS * 8
KINDS = ('triple', 'speed', 'damage', 'rate', 'regen', 'med', 'charge')


@dataclass
class Fighter:
    energy: int = 50
    active: bool = False
    recovery: int = 0
    effects: list = field(default_factory=list)

    def count(self, kind):
        return sum(k == kind for k, _ in self.effects)

    def collect(self, kind):
        if kind == 'charge':
            self.energy, self.recovery = 50, 0
        elif kind == 'med':
            return 30
        else:
            self.effects.append((kind, DURATION))
        return 0

    def update(self, toggle):
        if self.recovery:
            self.recovery -= 1
            if not self.recovery:
                self.energy = 50
        if toggle and self.energy:
            self.active = not self.active
        heal = sum(5 for k, t in self.effects if k == 'regen' and t % FPS == 1)
        self.effects = [(k, t-1) for k, t in self.effects if t > 1]
        return heal

    def absorb(self, damage):
        if not self.active:
            return damage
        blocked = min(damage, self.energy)
        self.energy -= blocked
        if not self.energy:
            self.active, self.recovery = False, RECOVERY
        return damage - blocked
