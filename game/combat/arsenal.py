from typing import NamedTuple


class Relic(NamedTuple):
    name: str
    damage: int
    delay: int
    spread: int
    speed: int
    color: tuple
    style: str


RELICS = (
    Relic('Pulso', 10, 12, 0, 8, (230,235,255), 'Equilibrio'),
    Relic('Chispa', 5, 5, 0, 8, (100,244,249), 'Fuego continuo'),
    Relic('Abanico', 6, 22, 2, 6, (255,163,83), 'Cinco orbes'),
    Relic('Cometa', 24, 30, 0, 12, (216,151,255), 'Impacto fuerte'),
    Relic('Geminis', 9, 14, 1, 9, (127,255,159), 'Doble arco'),
    Relic('Espada', 42, 27, 0, 0, (255,227,114), 'Corte circular'),
)
SWORD = 5
REACH = 64
MAX_DELAY = max(r.delay for r in RELICS)
MAX_SPEED = max(r.speed for r in RELICS)


def offsets(index, bonus):
    radius = RELICS[index].spread + bonus
    if index == 4:
        return [(n+.5)*.085 for n in range(-radius,radius)]
    return [n*.16 for n in range(-radius,radius+1)]
