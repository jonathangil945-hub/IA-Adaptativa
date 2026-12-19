"""Heian encounter. Warnings are shared by physics, rendering and ally movement."""
import math
from dataclasses import dataclass
import numpy as np

from game.combat.gojo import unit, displace
from game.combat.hazards import HOSTILE

HP = 13500
INTRO = 150

# Windup, active ticks (including follow-up hits), width or radius, damage
MOVES = {
    'rush': (28,22,76,26),
    'split': (21,16,25,24),
    'cleave': (27,18,71,24),
    'bolt': (31,26,86,28),
    'flash': (33,22,92,34),
    'web': (24,18,20,26),
    'world': (27,24,42,43),
    'shrine': (84,142,177*1.4,12),
    'furnace': (49,46,136,48),
    'quake': (31,28,85,30),
    'flurry': (25,36,64,17),
}
ORDERS = (
    ('rush','split','cleave','bolt','flash','web','flurry','quake','world'),
    ('shrine','furnace','rush','flash','bolt','split','web','world','flurry','cleave','quake'),
    ('shrine','furnace','world','flash','flurry','bolt','rush','web','cleave','quake','split'),
)


@dataclass(eq=False)
class Mark:
    pos: np.ndarray
    kind: str
    radius: float
    starts: int
    ends: int
    axes: tuple = ()

    def depth(self,p):
        if not self.axes:
            return self.radius-math.dist(p,self.pos)
        x,y = p-self.pos
        return self.radius-min(abs(x*v[1]-y*v[0]) for v in self.axes)

    def contains(self,p):
        return self.depth(p)>=0


class Sukuna:
    def __init__(self,tick):
        self.start = tick
        self.skill = 'awakening'
        self.release = self.end = tick+INTRO
        self.ready = self.end
        self.index = 0
        self.target = 0
        self.facing = -1
        self.marks = []
        self.landed = set()
        self.flare = -100
        self.stagger = -100
        self.break_pending = False
        self.last_hit = -100
        self.origin = None
        self.center = None
        self.volley = []
        self.previous = None

    @property
    def awakening(self):
        return self.skill=='awakening'

    def cast(self,a,m,skill,index):
        self.skill = skill
        self.target = index
        self.start = a.tick
        delay,duration,radius,_ = MOVES[skill]
        self.release = a.tick+delay
        self.end = self.release+duration
        self.origin = m.pos.copy()
        self.center = a.pos[index].copy()
        if a.phase>=2 and self.previous is not None and skill in ('bolt','furnace','flash','rush'):
            # Lead a running target, then keep the warning fixed until impact.
            delta = self.center-self.previous[index]
            predicted = self.center+delta*(9 if a.phase==2 else 13)
            if a.walkable(predicted) and a.open_path(self.center,predicted,10):
                self.center = predicted
        self.axis = unit(self.center-m.pos)
        self.facing = 1 if self.axis[0]>=0 else -1
        self.landed.clear()
        self.marks = []
        self.volley = []
        if a.phase>=2 and skill in ('web','quake','bolt','world','furnace'):
            # The fan pressures the second hero. Walls can intercept it.
            other = 1-index if a.hp[1-index]>0 else index
            dx,dy = a.pos[other]-m.pos
            angle = math.atan2(dy,dx)
            count = 3 if a.phase==2 else 5
            for j in range(-count,count+1):
                theta = angle+j*.205
                self.volley.append(np.array([math.cos(theta),math.sin(theta)]))
        side = np.array([-self.axis[1],self.axis[0]])
        def mark(p,offset=0,axes=()):
            z = Mark(p.copy(),skill,radius,self.release+offset,self.end,axes)
            self.marks.append(z)
            a.zones.append(z)
        if skill in ('split','world'):
            mark(self.center,axes=(self.axis,))
        elif skill=='web':
            mark(self.center,axes=(unit(self.axis+side),unit(self.axis-side)))
        elif skill in ('bolt','quake'):
            mark(self.center)
            if a.hp[1-index]>0:
                mark(a.pos[1-index],9)
        else:
            mark(self.center)

    def turn(self,a,m):
        self.advance(a,m)
        self.previous = a.pos.copy()

    def advance(self,a,m):
        alive = [i for i in range(2) if a.hp[i]>0]
        if not alive:
            return
        phase = 1+int(m.hp<=m.maximum*.68)+int(m.hp<=m.maximum*.32)
        if phase>a.phase:
            a.phase = phase
            self.index = 0
            self.break_pending = True
        if self.skill and a.tick>=self.end:
            self.ready = a.tick+(5 if self.awakening else (21,13,7)[a.phase-1])
            if self.break_pending:
                self.stagger = a.tick
                self.ready = a.tick+24
                self.break_pending = False
            self.skill = None
            self.marks = []
            self.volley = []
        if self.awakening:
            return
        if not self.skill:
            i = min(alive,key=lambda j: math.dist(a.pos[j],m.pos))
            if a.tick>=self.ready:
                order = ORDERS[a.phase-1]
                skill = order[self.index%len(order)]
                # Pressure both players instead of camping a downed hero.
                if len(alive)==2 and self.index%3!=1:
                    i = 1-self.target
                self.cast(a,m,skill,i)
                self.index += 1
            else:
                self.facing = 1 if a.pos[i,0]>m.pos[0] else -1
                if math.dist(a.pos[i],m.pos)>56:
                    q = a.routes.waypoint(a,m.pos,a.pos[i],m)
                    next_pos = m.pos+unit(q-m.pos)*m.speed
                    if a.walkable(next_pos):
                        m.pos = next_pos
            return
        age = a.tick-self.release
        if self.skill in ('rush','flash','cleave','flurry') and age==-7:
            if a.walkable(self.center):
                m.pos = self.center.copy()
                a.routes.cache.pop(m,None)
        if age<0:
            return
        if age==0:
            struck = set()
            for direction in self.volley:
                a.bullets.append((m.pos.copy(),direction*(2.5+.35*a.phase),HOSTILE,16,struck))
        for z in self.marks:
            elapsed = a.tick-z.starts
            if elapsed<0:
                continue
            if self.skill=='shrine':
                if elapsed%27 or elapsed>135:
                    continue
            elif self.skill=='flurry':
                if elapsed not in (0,14,28):
                    continue
            elif elapsed:
                continue
            self.flare = a.tick
            for i in alive:
                p = a.pos[i]
                if not z.contains(p):
                    continue
                if self.skill in ('bolt','quake') and i in self.landed:
                    continue
                if self.skill=='split' and not a.open_path(self.origin,p,1):
                    continue
                if self.skill in ('rush','flash','flurry','cleave') and not a.open_path(z.pos,p,1):
                    continue
                damage = MOVES[self.skill][3]
                if self.skill=='cleave':
                    damage += min(15,a.players[i].energy//3)
                a.damage(i,damage)
                self.landed.add(i)
                if self.skill in ('rush','flash','quake'):
                    displace(a,i,unit(p-z.pos) if math.dist(p,z.pos)>0 else self.axis,32)
