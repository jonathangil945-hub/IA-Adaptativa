"""Gojo encounter. All timings use simulation ticks, independent of rendering."""
import math
import numpy as np
from game.combat.hazards import Zone
from game.combat.state import FPS
from game.physics.map import WIDTH, HEIGHT

INFINITY_HP = 500
VULNERABLE = 9*FPS
HEAL_HP = 300
HEAL_THRESHOLDS = (.75,.35)
HEAL_COOLDOWN = 20*FPS
PURPLE_SPEED = 9
PURPLE_BLAST = 72
TELEPORT_TICKS = 10
VOID_RADIUS = 149*1.4

# Technique, windup, radius, active duration
CASTS = {
    'blue': (35,106,68), 'red': (36,101,18), 'punch': (20,53,12),
    'void': (71,VOID_RADIUS,55), 'purple': (46,42,160),
    'barrage': (27,78,35), 'reversal': (39,111,22),
    'heal': (60,0,24), 'blink': (18,0,12), 'dive': (31,86,12)
}
ROTATION = ('dive','dive','blue','red','purple','blink','punch','dive','reversal',
            'blue','barrage','purple')
AWAKENED = ('dive','dive','dive','void','punch','red','blue','purple',
            'blink','barrage','dive','dive','blue','reversal','purple')


def unit(v):
    length = math.hypot(*v)
    return v/length if length else np.array([1.,0.])


def displace(a,i,direction,amount):
    # Substeps keep even Red's knockback from crossing a wall.
    for _ in range(math.ceil(amount/2)):
        q = a.pos[i]+direction*min(2,amount)
        if not a.walkable(q):
            break
        a.pos[i] = q
        amount -= 2


class Gojo:
    def __init__(self,tick):
        self.skill = None
        self.ready = tick+40
        self.index = 0
        self.stun = [0,0]
        self.facing = -1
        self.shield = INFINITY_HP
        self.restore_at = None
        self.restored_at = None
        self.heals = 0
        self.heal_ready = tick
        self.zone = None
        self.burst = None
        self.previous = None
        self.broken_at = -100
        self.enraged_at = -100
        self.last_dive = None

    def hit_boss(self,m,damage,tick):
        if self.shield:
            # The breaking hit consumes only the barrier, never the health below it.
            self.shield = max(0,self.shield-damage)
            if not self.shield:
                self.broken_at = tick
                self.restore_at = tick+VULNERABLE
        else:
            m.hp -= damage

    def refresh(self,tick):
        if self.restore_at is not None and tick>=self.restore_at:
            self.shield = INFINITY_HP
            self.restore_at = None
            self.restored_at = tick

    def can_heal(self,m,tick):
        return (self.heals<len(HEAL_THRESHOLDS) and tick>=self.heal_ready
                and m.hp<=m.maximum*HEAL_THRESHOLDS[self.heals])

    def cast(self,a,m,skill,target):
        delay,radius,duration = CASTS[skill]
        self.skill = skill
        self.start = a.tick
        self.origin = m.pos.copy()
        self.zone = None
        self.release = a.tick+delay
        self.end = self.release+duration
        self.axis = unit(target-m.pos)
        self.facing = 1 if self.axis[0]>=0 else -1
        self.center = target.copy()
        if skill in ('punch','void'):
            self.center = m.pos.copy()
        if skill=='blink':
            self.center = m.pos.copy()
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                q = target+np.array([dx,dy])*46
                if a.walkable(q) and a.open_path(q,target):
                    self.center = q
                    break
        if skill=='purple':
            self.center = m.pos.copy()
            self.hit = set()
        elif radius:
            self.zone = Zone(self.center,skill,radius,self.release,self.end)
            a.zones.append(self.zone)

    def turn(self,a,m):
        alive = [i for i in range(2) if a.hp[i]>0]
        if not alive:
            return
        if a.phase==1 and m.hp<=m.maximum//2:
            a.phase = 2
            self.index = 0
            self.enraged_at = a.tick
        index = min(alive,key=lambda i:math.dist(m.pos,a.pos[i]))
        target = a.pos[index]
        velocity = target-self.previous[index] if self.previous is not None else np.zeros(2)
        self.previous = a.pos.copy()
        if self.skill and a.tick>=self.end:
            order = AWAKENED if a.phase==2 else ROTATION
            repeat = self.skill=='dive' and order[self.index%len(order)]=='dive'
            self.skill = self.zone = None
            self.ready = a.tick+(3 if repeat else 16 if a.phase==2 else 26)
        if not self.skill:
            if a.tick>=self.ready:
                if self.can_heal(m,a.tick):
                    self.cast(a,m,'heal',target)
                    return
                order = AWAKENED if a.phase==2 else ROTATION
                skill = order[self.index%len(order)]
                if skill=='dive':
                    # Alternate living heroes. Lock the landing point at the warning.
                    if self.last_dive is not None:
                        index = next((i for i in alive if i!=self.last_dive),index)
                    self.last_dive = index
                    target = a.pos[index]
                # Six Eyes anticipates movement, but aim stays locked once announced.
                if a.phase==2 and skill in ('blue','red','purple','reversal'):
                    predicted = target+velocity*14
                    if a.walkable(predicted) and a.open_path(target,predicted):
                        target = predicted
                self.cast(a,m,skill,target)
                self.index += 1
            elif math.dist(m.pos,target)>45:
                delta = a.routes.waypoint(a,m.pos,target,m)-m.pos
                q = m.pos+unit(delta)*m.speed
                if a.walkable(q):
                    m.pos = q
            return
        age = a.tick-self.release
        if self.skill in ('dive','barrage','reversal') and a.tick==self.start+TELEPORT_TICKS:
            if a.walkable(self.center):
                m.pos = self.center.copy()
                a.routes.cache.pop(m,None)
        if age<0:
            return
        if self.skill=='blink' and age==0 and a.walkable(self.center):
            m.pos = self.center.copy()
            a.routes.cache.pop(m,None)
        elif self.skill=='heal' and age==0 and self.can_heal(m,a.tick):
            m.hp = min(m.maximum,m.hp+HEAL_HP)
            self.heals += 1
            self.heal_ready = a.tick+HEAL_COOLDOWN
        elif self.skill=='purple':
            self.center += self.axis*PURPLE_SPEED
            for i in alive:
                if i not in self.hit and math.dist(a.pos[i],self.center)<=CASTS['purple'][1]+10:
                    self.hit.add(i)
                    a.damage(i,52)
                    self.burst = a.pos[i].copy(),a.tick
            if self.burst and self.burst[1]==a.tick:
                for i in alive:
                    if i not in self.hit and math.dist(a.pos[i],self.burst[0])<=PURPLE_BLAST:
                        self.hit.add(i)
                        a.damage(i,26)
            if not (0<=self.center[0]<=WIDTH and 0<=self.center[1]<=HEIGHT):
                self.end = a.tick+1
        elif self.zone:
            for i in alive:
                p = a.pos[i]
                if not self.zone.contains(p):
                    continue
                if self.skill=='void' and age==0:
                    self.stun[i] = self.end
                    a.damage(i,14)
                elif a.open_path(self.center,p,1):
                    if self.skill=='blue':
                        displace(a,i,unit(self.center-p),1.65)
                        if age%18==0:
                            a.damage(i,6)
                    elif self.skill=='red' and age==0:
                        a.damage(i,28)
                        displace(a,i,unit(p-m.pos),62)
                    elif self.skill=='punch' and age==0:
                        a.damage(i,18)
                    elif self.skill=='barrage' and age in (0,12,24):
                        a.damage(i,13)
                        if age==24:
                            displace(a,i,unit(p-m.pos),38)
                    elif self.skill=='reversal' and age==0:
                        a.damage(i,33)
                        displace(a,i,unit(p-m.pos),74)
                    elif self.skill=='dive' and age==0:
                        a.damage(i,32)
                        delta = p-self.center
                        displace(a,i,unit(delta) if delta.any() else self.axis,30)
