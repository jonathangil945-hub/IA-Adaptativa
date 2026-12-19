import math
import random
from game.combat.cover import DEPLOY, START, MAX_PACKS, MAX_PANELS, placement
import numpy as np
from game.combat.arsenal import RELICS, MAX_DELAY, MAX_SPEED, offsets, SWORD, REACH

from game.physics.map import WIDTH, HEIGHT, layout, clear, free
from game.combat.state import FPS, Fighter, KINDS, RECOVERY, DURATION

MOVES = np.array([(0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)], float)
MOVES[5:] /= np.sqrt(2)
LIMIT = 90 * FPS
PERIOD = 15 * FPS
OBS_SIZE = 121 + 1 + MAX_PACKS*2 + MAX_PANELS*4


class Arena:
    cooperative = False

    def __init__(self, seed=None):
        self.reset(seed)

    def reset(self, seed=None):
        self.rng = random.Random(seed)
        self.walls = layout(self.rng)
        self.pos = np.array([[100., HEIGHT/2], [WIDTH-100., HEIGHT/2]])
        self.hp = np.full(2, 100.)
        self.cool = np.zeros(2)
        self.players = [Fighter(), Fighter()]
        self.gear = [[0,None],[0,None]]
        self.fired = [None,None]
        self.slashes = []
        self.bonuses = {'Daño':0,'Cadencia':0,'Regeneración':0}
        self.bullets, self.items = [], []
        self.panels, self.packs = [], []
        self.charges = [START,START]
        self.deployed = [False,False]
        self.tick = 0

    def open_path(self,p,q,radius=3):
        return clear(p,q,self.walls,radius) and not any(b.blocks(p,q,radius) for b in self.panels)

    def walkable(self,p,radius=10):
        return free(*p,self.walls,radius) and not any(b.overlaps(p,radius,radius) for b in self.panels)

    def visible(self):
        return self.open_path(*self.pos)

    def target(self,i):
        return self.pos[1-i]

    def deploy(self,i):
        if not self.charges[i]:
            return False
        b = placement(self.pos[i],self.target(i))
        if not b or any(b.overlaps(p,12,12) for p in self.pos):
            return False
        # Keep inflated footprints separate, so no barricade seals a passage.
        if any(b.overlaps(p,44,44) for p in self.walls):
            return False
        if any(b.overlaps((q.x,q.y),q.w+24,q.h+24) for q in self.panels):
            return False
        if any(b.overlaps(p,16,16) for p in self.packs+[p for p,_ in self.items]):
            return False
        self.panels.append(b)
        self.charges[i] -= 1
        return True

    def observe(self, i):
        # Both characters are always drawn in the overhead view.
        j = 1-i
        me, other = self.players[i], self.players[j]
        obs = [*self.pos[i]/[WIDTH, HEIGHT], *self.pos[j]/[WIDTH, HEIGHT],
               self.hp[i]/100, self.hp[j]/100, self.cool[i]/MAX_DELAY, self.visible(),
               me.energy/50, me.active, me.recovery/RECOVERY, other.active, self.tick/LIMIT]
        for k in KINDS[:5]:
            timers = [t for kind,t in me.effects if kind == k]
            obs.extend((len(timers)/5, max(timers, default=0)/DURATION))
        for x,y in sorted(self.walls):
            obs.extend((x/WIDTH, y/HEIGHT))
        obs.extend([0.] * (14-2*len(self.walls)))
        for p,k in self.items:
            obs.extend((p[0]/WIDTH, p[1]/HEIGHT, *(k == kind for kind in KINDS)))
        obs.extend([0.] * (45-9*len(self.items)))
        threats = [(p,v) for p,v,owner,*_ in self.bullets if owner != i]
        threats.sort(key=lambda pv: math.dist(pv[0], self.pos[i]))
        for p,v in threats[:6]:
            obs.extend((p[0]/WIDTH,p[1]/HEIGHT,*(v+MAX_SPEED)/(2*MAX_SPEED)))
        obs.extend([0.]*(106-len(obs)))
        for key in (*self.gear[i], self.gear[j][0]):
            # Preserve the original five IDs and use a free code for the sword.
            obs.append(0 if key is None else .1 if key==SWORD else (key+1)/5)
        # Keep the previous PPO input dimensions without phantom weapon stands.
        obs.extend([0.]*12)
        obs.append(self.charges[i]/(START+MAX_PACKS))
        for p in self.packs:
            obs.extend((p[0]/WIDTH,p[1]/HEIGHT))
        obs.extend([0.]*(2*(MAX_PACKS-len(self.packs))))
        for b in self.panels:
            obs.extend((b.x/WIDTH,b.y/HEIGHT,b.w<b.h,b.hp/100))
        obs.extend([0.]*(4*(MAX_PANELS-len(self.panels))))
        return np.array(obs,dtype=np.float32)

    def select_weapon(self,i,key):
        active,_ = self.gear[i]
        if self.hp[i]>0 and key in range(len(RELICS)) and key!=active:
            self.gear[i] = [key,active]

    def weapon_pick(self,i):
        return (self.gear[i][0]+1)%len(RELICS)

    def equip(self,i,command):
        if command==1:
            self.select_weapon(i,self.weapon_pick(i))
        elif command==2:
            self.select_weapon(i,self.gear[i][1])

    def spawn(self, pack=False, *, kinds=KINDS):
        while True:
            p = np.array([self.rng.randint(20,WIDTH-20), self.rng.randint(36,HEIGHT-20)])
            if (self.walkable(p,14) and all(math.dist(p,q)>32 for q in self.pos)
                    and all(math.dist(p,q)>30 for q in self.packs)
                    and all(math.dist(p,q)>24 for q,_ in self.items)):
                if pack:
                    self.packs.append(p)
                else:
                    self.items.append((p,self.rng.choice(kinds)))
                return

    def aim(self,i):
        return self.target(i)

    def slash(self,i,damage,radius):
        if math.dist(*self.pos)<=radius and self.open_path(*self.pos,1):
            self.hit(self.pos[1-i],i,damage)

    def fire(self, i):
        fighter = self.players[i]
        key = self.gear[i][0]
        self.fired[i] = key
        relic = RELICS[key]
        damage = relic.damage+5*fighter.count('damage')+4*self.bonuses['Daño']
        self.cool[i] = max(2,int(relic.delay/(1+fighter.count('rate')+.15*self.bonuses['Cadencia'])))
        if key==SWORD:
            radius = REACH+10*fighter.count('triple')
            self.slashes.append((self.pos[i].copy(),radius,self.tick))
            self.slash(i,damage,radius)
            return
        dx,dy = self.aim(i)-self.pos[i]
        angle = math.atan2(dy,dx)
        for offset in offsets(key,fighter.count('triple')):
            a = angle + offset
            velocity = relic.speed*np.array([math.cos(a),math.sin(a)])
            self.bullets.append((self.pos[i].copy(),velocity,i,damage,key))

    def speed(self, i):
        return 2.5 * (1 + .5*self.players[i].count('speed'))

    def step(self, actions):
        self.tick += 1
        if self.tick % PERIOD == 0 and self.tick < LIMIT:
            self.spawn()
            self.spawn(pack=True)
        self.update_team(actions)
        self.update_bullets()
        return bool(min(self.hp)<=0), self.tick>=LIMIT

    def update_team(self,actions):
        self.fired[0] = self.fired[1] = None
        self.slashes = [s for s in self.slashes if self.tick-s[2]<10]
        self.cool = np.maximum(0,self.cool-1)
        for i,a in enumerate(actions):
            if self.hp[i]<=0:
                continue
            f = self.players[i]
            self.equip(i,a%DEPLOY//36)
            regen = self.bonuses['Regeneración'] if self.tick%FPS==0 else 0
            self.hp[i] = min(100,self.hp[i]+f.update(a%36 >= 18)+regen)
            move = MOVES[int(a)%9]*self.speed(i)
            for axis in range(2):
                trial = self.pos[i].copy()
                trial[axis] += move[axis]
                if self.walkable(trial):
                    self.pos[i] = trial
        for index in reversed(range(len(self.packs))):
            distances = self.pickup_distances(self.packs[index])
            if min(distances)<=18:
                self.charges[distances.index(min(distances))] += 1
                self.packs.pop(index)
        for index in reversed(range(len(self.items))):
            p,k = self.items[index]
            distances = self.pickup_distances(p)
            if min(distances) <= 18:
                i = distances.index(min(distances))
                self.hp[i] = min(100,self.hp[i]+self.players[i].collect(k))
                self.items.pop(index)
        for i,a in enumerate(actions):
            self.deployed[i] = False
            if self.hp[i]<=0:
                continue
            self.deployed[i] = a >= DEPLOY and self.deploy(i)
            if a%18 >= 9 and not self.cool[i]:
                self.fire(i)
    def pickup_distances(self,p):
        return [math.dist(p,q) if self.hp[i]>0 else math.inf for i,q in enumerate(self.pos)]

    def hit(self,q,i,dmg,key=None):
        j = 1-i
        if math.dist(q,self.pos[j]) <= 13:
            self.hp[j] = max(0,self.hp[j]-self.players[j].absorb(dmg))
            return True
        return False

    def update_bullets(self):
        remaining = []
        for p,v,i,dmg,*source in self.bullets:
            q = p+v
            if not clear(p,q,self.walls):
                continue
            panel = next((b for b in self.panels if b.blocks(p,q)),None)
            if panel:
                panel.hp -= dmg
                if panel.hp <= 0:
                    self.panels.remove(panel)
                continue
            if not self.hit(q,i,dmg,*source) and 0<q[0]<WIDTH and 0<q[1]<HEIGHT:
                remaining.append((q,v,i,dmg,*source))
        self.bullets = remaining
