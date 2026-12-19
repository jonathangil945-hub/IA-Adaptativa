"""Ten Shadows. The ally and the renderer use the same attack footprints."""
import math
from pathlib import Path
import numpy as np
from game.combat.sukuna import Mark
from game.combat.gojo import unit, displace

HP = 9000
ASSETS = Path(__file__).resolve().parents[2]/'assets'
VOICE = ASSETS/'sounds/invocation.wav'
# 17.531 seconds of sound at 60 simulation ticks per second.
SUMMON = 1052
RETURN = 132

# Name, windup, radius or half-width, damage
ARTS = {
    'slice': ('Desmantelar',32,24,23),
    'nue': ('Nue · Descarga',49,74,28),
    'dogs': ('Perros divinos',35,53,18),
    'kick': ('Patada ascendente',30,65,23),
    'pierce': ('Agua perforante',34,19,27),
    'ox': ('Buey penetrante',44,36,32),
    'cross': ('Hendir',36,23,25),
    'deer': ('Ciervo circular',65,0,0),
    'shrine': ('Santuario malévolo',76,150,15),
    'combo': ('Puños malditos',32,60,17),
}
ORDER = tuple(ARTS)


class Shadows:
    def __init__(self,tick):
        self.ready = tick+38
        self.skill = None
        self.marks = []
        self.index = 0
        self.facing = -1
        self.hurt = -100
        self.flare = -100
        self.start = tick

    def cast(self,a,m,skill,target):
        self.skill = skill
        self.start = a.tick
        _,delay,radius,_ = ARTS[skill]
        empowered = a.phase==2
        if empowered and skill!='deer':
            delay = round(delay*.85)
        self.release = a.tick+delay
        self.origin = m.pos.copy()
        self.center = a.pos[target].copy()
        self.facing = 1 if self.center[0]>m.pos[0] else -1
        self.direction = unit(self.center-self.origin)
        axes = ()
        if skill in ('slice','pierce','ox','cross'):
            axes = (self.direction,)
            if skill=='cross' or (empowered and skill=='slice'):
                axes += (np.array([-self.direction[1],self.direction[0]]),)
        self.marks = []
        offsets = {'dogs':(0,17),'combo':(0,12),'shrine':(0,21,42,63)}.get(skill,(0,))
        self.end = self.release+offsets[-1]+(13 if empowered else 17)
        self.interrupt_hp = m.hp-250
        for j,offset in enumerate(offsets):
            if skill=='deer':
                break
            points = [self.center]
            if skill=='nue':
                points = [p for i,p in enumerate(a.pos) if a.hp[i]>0]
            if skill=='dogs' and j and a.hp[1-target]>0:
                points = [a.pos[1-target]]
            for point in points:
                t = self.release+offset
                mark = Mark(point.copy(),'shadow',radius,t,t+12,axes)
                self.marks.append(mark)
                a.zones.append(mark)

    def turn(self,a,m):
        a.phase = 2 if m.hp<=HP//2 else 1
        alive = [i for i in (0,1) if a.hp[i]>0]
        if not alive:
            return
        if self.skill is None:
            target = alive[(self.index+self.index//len(ORDER))%len(alive)]
            if a.tick>=self.ready:
                self.cast(a,m,ORDER[self.index%len(ORDER)],target)
                self.index += 1
            else:
                delta = a.routes.waypoint(a,m.pos,a.pos[target],m)-m.pos
                q = m.pos+unit(delta)*m.speed
                if a.walkable(q) and math.dist(a.pos[target],m.pos)>75:
                    m.pos = q
            return
        if self.skill=='deer' and m.hp<=self.interrupt_hp and a.tick<=self.release:
            self.end = a.tick
        if a.tick>=self.end:
            self.skill = None
            self.marks.clear()
            self.ready = a.tick+(13 if a.phase==1 else 6)
            return
        if a.tick==self.release:
            self.flare = a.tick
            if self.skill=='deer':
                m.hp = min(HP,m.hp+320)
            if self.skill in ('kick','combo') and a.walkable(self.center):
                m.pos = self.center.copy()
        # A hero inside both lightning circles takes one hit per pulse.
        active = [z for z in self.marks if z.starts==a.tick]
        if active:
            self.flare = a.tick
            for i in alive:
                if any(z.contains(a.pos[i]) for z in active):
                    a.damage(i,ARTS[self.skill][3])
                    if self.skill in ('ox','kick') and not a.grace[i]:
                        displace(a,i,self.direction,36)

