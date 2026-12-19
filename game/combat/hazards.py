"""Timed area effects and the dungeon boss. No rendering dependencies."""
import math
from dataclasses import dataclass
import numpy as np
from game.combat.state import FPS

HOSTILE = 2
BOSS_HP = 10_000
BOSS_DAMAGE = 32
ADAPT_STEP = 350
WHEEL_HEAL = 100
WHEEL_FLASH = 32
RING_WARNING = 22
POISON_WARNING = 30
LEAP_TIME = 42
SLAM_TIME = 48
CUT_SPEED = 7
CUT_WIDTH = 112


def reset_guardian(a):
    # Reinicia el daño acumulado por arma para que el jefe no herede adaptaciones anteriores.
    a.adaptation = {}
    a.immune = []
    a.wheel_flash = a.slam_at = -1
    a.next_slam = a.tick+FPS
    a.next_cut = a.tick+90
    a.next_leap = a.tick+4*FPS
    a.leap = a.cut_warning = None
    a.jump_event = None
    a.cuts = []
    a.next_fire_ring = a.tick+4*FPS
    a.next_poison = a.tick+5*FPS


class FireRing(set):
    """Secondary projectiles share a per-hero hit limit."""


def ring_directions(a):
    count = 24 if a.phase==1 else 32
    for n in range(count):
        angle = math.tau*n/count+a.volley*.137
        yield np.array([math.cos(angle),math.sin(angle)])


def fire_ring(a,m,secondary=False):
    payload = (20,FireRing()) if secondary else (BOSS_DAMAGE,)
    speed = 1.45 if secondary else 1.9
    for direction in ring_directions(a):
        a.bullets.append((m.pos.copy(),speed*direction,HOSTILE,*payload))
    a.volley += 1


def extra_hazards(a,m):
    if a.sukuna and a.sukuna.awakening:
        return
    if a.tick>=a.next_fire_ring:
        fire_ring(a,m,secondary=True)
        a.next_fire_ring = a.tick+(4 if a.phase==1 else 3)*FPS
    if a.tick>=a.next_poison:
        for i,p in enumerate(a.pos):
            if a.hp[i]>0:
                poison(a,p,warning=POISON_WARNING,radius=56)
        a.next_poison = a.tick+(6 if a.phase==1 else 5)*FPS


def boss_hit(a,m,key,damage):
    # Los golpes durante el salto y los de armas ya neutralizadas no suman daño ni adaptación.
    if key in a.immune or a.leap is not None:
        return
    m.hp -= damage
    if m.hp<=0 or key is None:
        return
    a.adaptation[key] = a.adaptation.get(key,0)+damage
    # Al alcanzar el umbral, Mahoraga se cura y conserva solo las tres inmunidades más recientes.
    if a.adaptation[key]>=ADAPT_STEP:
        del a.adaptation[key]
        if len(a.immune)==3:
            a.immune.pop(0)
        a.immune.append(key)
        a.wheel_flash = a.tick+WHEEL_FLASH
        m.hp = min(m.maximum,m.hp+WHEEL_HEAL)


class Crescent:
    """A connected front. Only the sections that meet cover disappear."""
    def __init__(self,origin,direction):
        self.velocity = direction*CUT_SPEED
        side = np.array([-direction[1],direction[0]])
        self.points = [origin+side*d-direction*(d/14)**2
                       for d in range(-CUT_WIDTH//2,CUT_WIDTH//2+1,4)]
        self.hit = set()

    def advance(self,a):
        for n,p in enumerate(self.points):
            if p is None:
                continue
            q = p+self.velocity
            if not a.walkable(q,3) or not a.open_path(p,q):
                self.points[n] = None
                continue
            self.points[n] = q
            for i,hero in enumerate(a.pos):
                if i not in self.hit and math.dist(q,hero)<=13:
                    self.hit.add(i)
                    a.damage(i,28)
        return any(p is not None for p in self.points)


@dataclass(eq=False)
class Zone:
    pos: np.ndarray
    kind: str
    radius: float
    starts: int
    ends: int

    def depth(self,p):
        return self.radius-math.dist(self.pos,p)

    def contains(self,p):
        return self.depth(p)>=0


def poison(a,p,warning=0,radius=42):
    start = a.tick+warning
    a.zones.append(Zone(p.copy(),'poison',radius,start,start+4*FPS))


def blast(a,p):
    start = a.tick+42
    a.zones.append(Zone(p.copy(),'blast',58,start,start+10))


def update_zones(a):
    a.zones = [z for z in a.zones if z.ends>a.tick]
    for i,p in enumerate(a.pos):
        for z in a.zones:
            if a.tick<z.starts or not z.contains(p):
                continue
            if z.kind in ('blast','slam','landing'):
                if a.tick==z.starts and a.open_path(z.pos,p,1):
                    a.damage(i,{'blast':24,'slam':30,'landing':35}[z.kind])
            elif z.kind=='poison' and a.tick>=a.poison_ready[i]:
                a.damage(i,4)
                a.poison_ready[i] = a.tick+FPS//2


def boss_turn(a,m):
    a.cuts = [cut for cut in a.cuts if cut.advance(a)]
    alive = [p for i,p in enumerate(a.pos) if a.hp[i]>0]
    if not alive:
        return
    target = min(alive,key=lambda p:math.dist(p,m.pos))
    if m.hp<=BOSS_HP//2 and a.phase==1:
        a.phase = 2
        a.next_poison = a.tick
    if a.phase==2 and a.tick>=a.next_poison:
        for p in alive:
            poison(a,p,warning=FPS,radius=56)
        a.next_poison = a.tick+4*FPS
    m.cooldown -= 1
    if a.leap is not None:
        start,end,arrival = a.leap
        m.pos = start+(end-start)*(1-(arrival-a.tick)/LEAP_TIME)
        if a.tick>=arrival:
            m.pos = end.copy()
            a.leap = None
            a.jump_event = 'land'
            a.next_slam = a.tick+42
            m.cooldown = max(24,m.cooldown)
        return
    # Keep volleys on schedule even while charging a cut.
    if m.cooldown<=0:
        fire_ring(a,m)
        m.cooldown = 66 if a.phase==1 else 51
    if a.cut_warning is not None:
        direction,release = a.cut_warning
        if a.tick>=release:
            cut = Crescent(m.pos,direction)
            cut.points = [p if a.open_path(m.pos,p) else None for p in cut.points]
            a.cuts.append(cut)
            a.cut_warning = None
        return
    distance = math.dist(m.pos,target)
    if a.tick>a.slam_at:
        if a.tick>=a.next_leap and distance>100:
            landing = target.copy()
            a.leap = (m.pos.copy(),landing,a.tick+LEAP_TIME)
            a.jump_event = 'jump'
            a.zones.append(Zone(landing,'landing',85,a.tick+LEAP_TIME,a.tick+LEAP_TIME+12))
            a.next_leap = a.tick+(5 if a.phase==1 else 4)*FPS
            return
        if a.tick>=a.next_slam and distance<=85:
            a.slam_at = a.tick+SLAM_TIME
            a.zones.append(Zone(m.pos.copy(),'slam',100,a.slam_at,a.slam_at+12))
            a.next_slam = a.tick+(132 if a.phase==1 else 108)
        elif a.tick>=a.next_cut and distance>85 and a.open_path(m.pos,target):
            a.cut_warning = ((target-m.pos)/distance,a.tick+30)
            a.next_cut = a.tick+(3 if a.phase==1 else 2)*FPS
            return
        elif distance>65:
            delta = a.routes.waypoint(a,m.pos,target,m)-m.pos
            dest = m.pos+delta*min(1,m.speed/max(.01,math.hypot(*delta)))
            if a.walkable(dest):
                m.pos = dest
