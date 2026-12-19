"""Independent Purple charges for the two cooperative heroes."""
from dataclasses import dataclass, field
import math
import random

import numpy as np
from game.combat.state import FPS
from game.physics.map import WIDTH, HEIGHT

CAPACITY = 6
DAMAGE = 1200
ORB_INTERVAL = 5*FPS
MAX_ORBS = 4
RADIUS = 38


@dataclass
class Purple:
    owner: int
    pos: np.ndarray
    velocity: np.ndarray
    hit: set = field(default_factory=set)


class Ultimates:
    def __init__(self,seed):
        self.rng = random.Random(seed)
        self.charge = [0,0]
        self.request = [False,False]
        self.orbs = []
        self.shots = []
        self.bursts = []
        self.fired = []

    def spawn(self,a):
        for i,p in enumerate(a.pos):
            if len(self.orbs)>=MAX_ORBS or a.hp[i]<=0 or self.charge[i]>=CAPACITY:
                continue
            for _ in range(30):
                angle = self.rng.random()*math.tau
                q = p+self.rng.uniform(75,180)*np.array([math.cos(angle),math.sin(angle)])
                if (a.walkable(q,15) and a.open_path(p,q,10)
                        and all(math.dist(q,r)>48 for r in (*a.pos,*self.orbs))
                        and all(math.dist(q,r)>26 for r,_ in a.items)
                        and not any(z.contains(q) for z in a.zones)):
                    self.orbs.append(q)
                    break

    def collect(self,a):
        for n in reversed(range(len(self.orbs))):
            q = self.orbs[n]
            eligible = [(math.dist(p,q),i) for i,p in enumerate(a.pos)
                        if a.hp[i]>0 and self.charge[i]<CAPACITY]
            if eligible:
                distance,i = min(eligible)
                if distance<=19:
                    self.charge[i] += 1
                    self.orbs.pop(n)

    def available(self,a,i):
        return (self.charge[i]==CAPACITY and a.hp[i]>0 and bool(a.monsters)
                and not a.rest and a.leap is None
                and not (a.sukuna and a.sukuna.awakening)
                and not (a.gojo and (a.gojo.shield or a.tick<a.gojo.stun[i])))

    def launch(self,a,i):
        p = a.pos[i]
        target = a.boss.pos if a.boss else a.target(i)
        delta = target-p
        length = math.hypot(*delta)
        direction = delta/length if length else np.array([1.,0.])
        self.shots.append(Purple(i,p.copy(),direction*12))
        self.charge[i] = 0
        self.fired.append(i)

    def step(self,a):
        self.fired.clear()
        self.bursts = [(p,t) for p,t in self.bursts if a.tick-t<24]
        if not a.rest and (a.tick-1)%ORB_INTERVAL==0:
            self.spawn(a)
        self.collect(a)
        for i in range(2):
            if self.request[i] and self.available(a,i):
                self.launch(a,i)
            self.request[i] = False
        active = []
        for shot in self.shots:
            shot.pos += shot.velocity
            for m in a.monsters.copy():
                if m in shot.hit or math.dist(m.pos,shot.pos)>RADIUS+10:
                    continue
                shot.hit.add(m)
                before = m.hp
                a.strike(m,DAMAGE)
                if m.hp<before:
                    self.bursts.append((m.pos.copy(),a.tick))
            x,y = shot.pos
            if -RADIUS<x<WIDTH+RADIUS and -RADIUS<y<HEIGHT+RADIUS:
                active.append(shot)
        self.shots = active
