"""Choose useful public pickups and follow them around solid cover."""
import math
import numpy as np
from game.engine.arena import MOVES
from game.physics.routes import Routes
from game.combat.ultimate import CAPACITY


def pickup_move(a,i):
    # Busca una mejora útil y calcula cómo alcanzarla respetando obstáculos y necesidades del compañero.
    p = a.pos[i]
    if not hasattr(a,'pickup_targets'):
        a.pickup_targets = [None,None]
    previous = a.pickup_targets[i]
    best = math.inf
    target = None
    if a.cooperative and a.ultimate.charge[i]<CAPACITY:
        for q in a.ultimate.orbs:
            if any(z.contains(q) for z in a.zones):
                continue
            distance = math.dist(p,q)
            # Leave the human's nearby orb alone while their bar still needs it.
            if (a.hp[0]>0 and a.ultimate.charge[0]<CAPACITY
                    and math.dist(a.pos[0],q)<min(110,distance)):
                continue
            cost = distance*(.46 if a.boss else .75)
            if q is previous:
                cost *= .6
            if cost<best:
                target,best = q,cost
    for q,kind in a.items:
        if a.cooperative and any(z.contains(q) for z in a.zones):
            continue
        cost = math.dist(p,q)
        if kind in ('med','regen'):
            if a.hp[i]>=100:
                continue
            if a.cooperative and 0<a.hp[0]<a.hp[i] and math.dist(a.pos[0],q)<140:
                continue
            cost *= .25 if a.hp[i]<55 else .8
        elif kind=='charge':
            if a.players[i].energy>=50:
                continue
            cost *= .45 if a.players[i].energy<=10 else .8
        elif kind in ('damage','triple','rate'):
            cost *= .75
        if q is previous:
            cost *= .6
        if cost<best:
            target,best = q,cost
    a.pickup_targets[i] = target
    if target is None:
        return None
    if not hasattr(a,'routes'):
        a.routes = Routes()
    key = ('pickup',i)
    if target is not previous:
        a.routes.cache.pop(key,None)
    waypoint = a.routes.waypoint(a,p,target,key)
    for idx in np.argsort(-(MOVES@(waypoint-p))):
        dest = p+MOVES[idx]*a.speed(i)
        if idx and a.walkable(dest):
            return int(idx)
    return None


def pursue(a,i,action):
    # Sustituye solo la dirección de movimiento para conservar disparo, escudo y equipo.
    """Keep equipment, shield and firing bits while changing the movement."""
    idx = pickup_move(a,i)
    if idx is None:
        return action
    p = a.pos[i]
    for q,v,owner,*_ in a.bullets:
        if owner==i:
            continue
        t = (p-q)@v/max(.001,v@v)
        if 0<t<12 and math.dist(q+t*v,p)<16 and a.open_path(q,p):
            return action
    return action-action%9+idx
