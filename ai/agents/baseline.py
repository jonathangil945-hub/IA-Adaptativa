import math
import numpy as np
from game.engine.arena import MOVES
from game.physics.map import clear
from game.combat.cover import DEPLOY
from game.combat.arsenal import SWORD, REACH
from game.physics.routes import Routes
from ai.agents.pickups import pursue


def baseline(arena, i, profile=(.5, .5)):
    # Ajusta la distancia y la defensa al estilo observado del jugador y genera la acción de referencia.
    aggression, mobility = profile[:2]
    spacing,strafe,shield_limit = profile[2:] or (0,45,10)
    p = arena.pos[i]
    target = arena.pos[1-i]
    delta = target-p
    distance = math.hypot(*delta)
    sight = arena.visible()
    tangent = np.array([-delta[1],delta[0]])
    if (arena.tick//strafe+i)%2:
        tangent *= -1
    direction = delta
    if sight:
        preferred = 95+55*aggression-35*mobility+spacing
        direction = delta if distance>preferred+40 else -delta if distance<preferred else tangent
    command = 0
    active, spare = arena.gear[i]
    if SWORD in (active,spare):
        if (active==SWORD and distance>REACH+15) or (spare==SWORD and distance<REACH-3):
            command = 72
    elif spare is None:
        command = 36
    elif arena.tick % 30 == 0:
        special = active or spare
        preferred = 0 if (special in (2,4) and distance>260) else special
        if preferred != active:
            command = 72
    if arena.packs and arena.charges[i] == 0:
        pack = min(arena.packs,key=lambda q: math.dist(p,q))
        if math.dist(pack,p)<160:
            direction = pack-p
    if not sight and not arena.open_path(p,p+direction,10):
        if not hasattr(arena,'routes'):
            arena.routes = Routes()
        direction = arena.routes.waypoint(arena,p,p+direction,i)-p
    danger = False
    for q,v,owner,*_ in arena.bullets:
        if owner == i:
            continue
        t = (p-q)@v/(v@v)
        if 0<t<12 and math.dist(q+t*v,p)<16 and arena.open_path(q,p):
            danger = True
            direction = np.array([-v[1],v[0]])
            if direction@(p-q)<0:
                direction *= -1
            break
    scores = MOVES@direction
    for move in np.argsort(-scores):
        if arena.walkable(p+MOVES[move]*arena.speed(i)):
            break
    f = arena.players[i]
    toggle = f.energy and (danger or (f.active and sight and distance<90)) != f.active
    deploy = danger and sight and f.energy<=shield_limit and arena.charges[i]>0
    firing = not deploy and (sight or (f.energy>10 and bool(arena.panels) and clear(p,target,arena.walls)))
    action = int(move)+9*int(firing)+18*int(toggle)+command+DEPLOY*int(deploy)
    return pursue(arena,i,action)
