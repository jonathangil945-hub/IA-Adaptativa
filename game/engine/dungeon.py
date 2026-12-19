import math
from dataclasses import dataclass
import numpy as np
from game.engine.arena import Arena, FPS, WIDTH, HEIGHT, MOVES
from game.combat.state import KINDS
from game.combat.arsenal import RELICS, SWORD, REACH
from game.combat.hazards import HOSTILE, BOSS_HP, poison, blast, boss_turn, update_zones, boss_hit, reset_guardian
from game.physics.routes import Routes
from game.combat.gojo import Gojo
from game.combat.hazards import extra_hazards
from game.combat.sukuna import Sukuna, HP as SUKUNA_HP
from game.combat.ultimate import Ultimates
from game.combat.shadows import Shadows, HP as SHADOW_HP, SUMMON, RETURN

SHOT_DELAY = 3*FPS
SHOT_SPEED = 2.0
ACTIVE_LIMIT = 24
REVIVE = FPS * 2
DROP_PERIOD = FPS * 5
SUKUNA_SUPPLIES = ('med','charge')
SUKUNA_DROP_PERIOD = DROP_PERIOD * 2 // 3
SUKUNA_EXTRA_CHANCE = .50 * len(SUKUNA_SUPPLIES) / len(KINDS)
PUSH_STEPS = (5,4,3,3,2,1)


@dataclass(eq=False)
class Monster:
    pos: np.ndarray
    hp: int
    speed: float
    cooldown: int = 0
    ranged: bool = False
    kind: str = 'normal'
    push: np.ndarray | None = None
    push_tick: int = 0

    def __post_init__(self):
        # Conserva la vida inicial del monstruo como referencia para medir el daño.
        self.maximum = self.hp


class Dungeon(Arena):
    @property
    def dash_cooldown(self):
        # Reduce a la mitad la espera entre esquivas durante el combate con Sukuna.
        return 3*FPS//2 if self.sukuna and self.boss else 3*FPS

    cooperative = True

    def __init__(self,seed=None,*,boss_only=False,gojo_only=False,sukuna_only=False,shadows_only=False):
        # Activa el modo de jefe si se eligió un encuentro específico antes de inicializar la arena.
        self.shadows_only = shadows_only
        self.sukuna_only = sukuna_only
        self.gojo_only = gojo_only
        boss_only = boss_only or gojo_only or sukuna_only or shadows_only
        self.boss_only = boss_only
        super().__init__(seed)

    def reset(self,seed=None):
        # Reinicia la campaña, coloca a los héroes y prepara la primera oleada.
        super().reset(seed)
        self.chapter = 1 if self.shadows_only else 0
        self.shadows = None
        self.interlude = None
        self.ultimate = Ultimates(seed)
        self.pos[:] = [[95,HEIGHT/2-22],[95,HEIGHT/2+22]]
        self.zones = []
        self.poison_ready = [0,0]
        self.last_bonus = ''
        self.routes = Routes()
        self.wave = self.rest = self.kills = 0
        self.total_rescues = 0
        self.progress = [0,0]
        self.grace = [0,0]
        self.dash_ready = [0,0]
        self.dash_requested = False
        self.last_direction = 1
        self.rescue_allowed = True
        self.support_target = None
        self.support_plan = 0
        self.last_positions = {}
        self.formation = 0
        self.monsters = []
        self.spawn()
        self.spawn()
        self.next_wave()

    def speed(self,i):
        # Aplica un aumento de velocidad del 25 % mientras haya un jefe.
        return super().speed(i) * (1.25 if self.boss is not None else 1.0)

    def weapon_pick(self,i):
        # La compañera prioriza las armas según la distancia y descarta las que el enemigo resiste por completo.
        if i!=1:
            return super().weapon_pick(i)
        gap = min((math.dist(m.pos,self.pos[i]) for m in self.monsters),default=math.inf)
        order = (SWORD,2,4,1,0,3) if gap<=REACH-4 else (2,4,1,0,3) if gap<145 else (3,1,0,4,2)
        return next(k for k in order if k not in self.immune)

    def next_wave(self):
        # Reinicia los contadores de la oleada y decide si aparecen tropas o un jefe directamente.
        self.wave += 1
        self.boss = None
        self.gojo = None
        self.sukuna = None
        self.phase = 0
        reset_guardian(self)
        self.rescues = [0,0]
        self.downs = 0
        self.started = self.tick
        self.start_kills = self.kills
        if self.boss_only:
            self.wave = 10
            self.pending = 0
            self.summon_boss()
            return
        self.pending = 10+5*self.wave
        self.next_spawn = self.tick
        self.release()

    def release(self):
        # Busca entradas transitables en los bordes y libera hasta tres enemigos sin superar el límite activo.
        gates = [np.array([x,y],float) for x in (24,WIDTH-24)
                 for y in range(48,HEIGHT-16,44)]
        gates = [p for p in gates if self.walkable(p)]
        if not gates:
            return
        self.rng.shuffle(gates)
        for _ in range(min(3,self.pending,ACTIVE_LIMIT-len(self.monsters))):
            def clearance(p):
                # Mide el espacio libre dando más margen a los héroes que a otros monstruos.
                return min([math.dist(p,q) for q in self.pos] +
                           [math.dist(p,m.pos)*4 for m in self.monsters])
            p = max(gates,key=clearance)
            if clearance(p)<95:
                break
            index = 10+5*self.wave-self.pending
            ranged = index%4==2
            kind = {3:'poison',5:'blast'}.get(index%8,'normal')
            speed = min(2.2,1+.19*self.wave)
            self.monsters.append(Monster(p.copy(),25+10*self.wave,
                                         speed*.8 if ranged else speed,
                                         FPS if ranged else 0,ranged,kind))
            self.pending -= 1
        self.next_spawn = self.tick + 75

    def target(self,i):
        # Prioriza el objetivo de apoyo visible y después busca al enemigo visible más cercano.
        p = self.pos[i]
        if i==1 and self.support_target in self.monsters and self.open_path(p,self.support_target.pos):
            return self.support_target.pos
        enemies = sorted(self.monsters,key=lambda m: math.dist(m.pos,p))
        for m in enemies:
            if self.open_path(p,m.pos):
                return m.pos
        return enemies[0].pos if enemies else p

    def deploy(self,i):
        # Revierte la barrera y devuelve la carga si bloquea a un monstruo o una zona de ataque reservada.
        if not self.monsters or not super().deploy(i):
            return False
        if (any(self.panels[-1].overlaps(m.pos,10,10) for m in self.monsters)
                or (self.gojo and self.gojo.skill in ('dive','barrage','reversal')
                    and self.panels[-1].overlaps(self.gojo.center,10,10))
                or (self.leap is not None and self.panels[-1].overlaps(self.leap[1],10,10))):
            self.panels.pop()
            self.charges[i] += 1
            return False
        return True

    def aim(self,i):
        # Estima dónde estará el objetivo de la compañera cuando llegue el disparo.
        target = self.target(i)
        m = self.support_target
        if i==1 and self.gear[i][0]!=SWORD and self.support_plan and m in self.last_positions and target is m.pos:
            # Extrapolate from the last two visible frames, never from future steps.
            speed = RELICS[self.gear[i][0]].speed
            frames = min(30,math.dist(target,self.pos[i])/speed)
            predicted = target+(target-self.last_positions[m])*frames
            if self.open_path(self.pos[i],predicted):
                return predicted
        return target

    def fire(self,i):
        # Evita disparar sin enemigos y permite usar la espada incluso durante las pausas.
        if self.monsters or self.gear[i][0]==SWORD:
            super().fire(i)

    def summon_boss(self):
        # Elige una entrada alejada de los héroes y crea el jefe correspondiente al modo y al capítulo.
        gates = [np.array([x,y],float) for x in (32,WIDTH-32)
                 for y in range(60,HEIGHT-35,40) if self.walkable([x,y])]
        if not gates:
            return
        p = max(gates,key=lambda q:min(math.dist(q,r) for r in self.pos))
        self.bullets.clear()
        self.phase = 1
        self.volley = 0
        reset_guardian(self)
        if self.gojo_only or (not self.boss_only and self.wave%30==20):
            self.gojo = Gojo(self.tick)
        if self.chapter==1:
            self.shadows = Shadows(self.tick)
            self.boss = Monster(p,SHADOW_HP,2.8,FPS,kind='boss')
        elif self.chapter==3 or self.sukuna_only or (not self.boss_only and self.wave%30==0):
            self.sukuna = Sukuna(self.tick)
            spots = [np.array([x,y],float) for x in range(320,771,50)
                     for y in range(170,400,40) if self.walkable([x,y],24)
                     and all(math.dist([x,y],hero)>135 for hero in self.pos)]
            p = min(spots,key=lambda q:math.dist(q,[580,300]),default=p)
            self.boss = Monster(p,SUKUNA_HP,2.35,FPS,kind='boss')
            for i,ready in enumerate(self.dash_ready):
                if ready>self.tick:
                    self.dash_ready[i] = self.tick+(ready-self.tick+1)//2
        else:
            self.boss = Monster(p,BOSS_HP,1.35 if self.gojo else .55,FPS,kind='boss')
        self.monsters.append(self.boss)

    def strike(self,m,dmg,key=None):
        # Aplica las reglas de daño de cada jefe y procesa las bajas y sus efectos.
        if m.kind=='boss':
            if self.shadows:
                m.hp -= dmg
                self.shadows.hurt = self.tick
            elif self.sukuna:
                if self.sukuna.awakening:
                    return
                m.hp -= dmg
                self.sukuna.last_hit = self.tick
            elif self.gojo:
                self.gojo.hit_boss(m,dmg,self.tick)
            else:
                boss_hit(self,m,key,dmg)
        else:
            m.hp -= dmg
        if m.hp>0:
            return
        self.monsters.remove(m)
        # Descarta la ruta del enemigo eliminado para que la caché no lo retenga.
        self.routes.cache.pop(m,None)
        self.kills += 1
        if m.kind=='boss':
            self.boss = None
            reset_guardian(self)
            if self.chapter in (1,2):
                self.shadows = None
                self.interlude = self.tick
                self.zones.clear()
                return
            self.last_bonus = self.rng.choice(list(self.bonuses))
            self.bonuses[self.last_bonus] += 1
            self.zones.clear()
            return
        if m.kind=='poison':
            poison(self,m.pos)
        elif m.kind=='blast':
            blast(self,m.pos)
        if self.rng.random()<.65 and self.walkable(m.pos,10):
            self.make_room()
            self.items.append((m.pos.copy(),self.rng.choice(KINDS)))

    def slash(self,i,damage,radius):
        # Recorre una copia porque el golpe de espada puede eliminar varios enemigos.
        for m in self.monsters.copy():
            if math.dist(self.pos[i],m.pos)<=radius and self.open_path(self.pos[i],m.pos,1):
                self.strike(m,damage,SWORD)
                if m.hp>0 and m.kind!='boss':
                    delta = m.pos-self.pos[i]
                    length = math.hypot(*delta)
                    m.push = delta/length if length else np.array([1.,0.])
                    m.push_tick = 0
                    # Descarta la ruta del enemigo eliminado para que la caché no lo retenga.
                    self.routes.cache.pop(m,None)

    def push_back(self,m):
        # Avanza el retroceso por pasos pequeños para detectar obstáculos durante el recorrido.
        for _ in range(PUSH_STEPS[m.push_tick]):
            dest = m.pos+m.push
            if not self.walkable(dest):
                m.push = None
                return
            m.pos = dest
        m.push_tick += 1
        if m.push_tick==len(PUSH_STEPS):
            m.push = None

    def hit(self,q,i,dmg,key=None):
        # Resuelve el impacto según el bando del proyectil y avisa si hubo colisión.
        if i==HOSTILE:
            for j,p in enumerate(self.pos):
                if self.hp[j]>0 and math.dist(q,p)<=13:
                    # Rings and fans share a hit registry across projectiles.
                    if isinstance(key,set):
                        if j in key:
                            return True
                        key.add(j)
                    self.damage(j,dmg)
                    return True
            return False
        for m in self.monsters:
            if math.dist(q,m.pos)<=(21 if m.kind=='boss' else 13):
                self.strike(m,dmg,self.gear[i][0] if key is None else key)
                return True
        return False

    def make_room(self):
        # Libera espacio para una recompensa cuando se alcanza el límite de objetos.
        if len(self.items)>=12:
            self.items.pop(0)

    def rescue(self):
        # Acumula tiempo de rescate continuo y lo reinicia si se pierde el contacto con el aliado.
        for i in (0,1):
            if self.hp[i]>0:
                continue
            if (i==0 and not self.rescue_allowed) or math.dist(*self.pos)>36 or not self.open_path(*self.pos,1):
                self.progress[i] = 0
                continue
            self.progress[i] += 1
            if self.progress[i]>=REVIVE:
                self.hp[i] = 45
                self.grace[i] = FPS*2
                self.progress[i] = 0
                self.rescues[1-i] += 1
                self.total_rescues += 1

    @property
    def enemy_damage(self):
        # Aumenta el daño base de los enemigos en un punto por oleada.
        return 7+self.wave

    def damage(self,i,amount):
        # Descuenta el daño que atraviesa la protección y registra la caída del héroe.
        if self.grace[i] or self.hp[i]<=0:
            return
        self.hp[i] = max(0,self.hp[i]-self.players[i].absorb(amount))
        if not self.hp[i]:
            self.downs += 1
            self.players[i].active = False
            self.players[i].effects.clear()

    def chase(self,m,slot=0):
        # Resuelve primero los jefes y el retroceso, luego elige objetivo, ataque y ruta.
        if m.kind=='boss':
            if self.shadows:
                self.shadows.turn(self,m)
                return
            if self.sukuna:
                self.sukuna.turn(self,m)
            elif self.gojo:
                self.gojo.turn(self,m)
            else:
                boss_turn(self,m)
            if self.gojo or self.sukuna:
                extra_hazards(self,m)
            return
        if m.push is not None:
            m.cooldown = max(0,m.cooldown-1)
            self.push_back(m)
            return
        alive = [i for i in (0,1) if self.hp[i]>0]
        if not alive:
            return
        i = min(alive,key=lambda j: math.dist(m.pos,self.pos[j]))
        if self.formation==1 and math.dist(m.pos,self.pos[i])>45:
            i = min(alive,key=lambda j:self.hp[j]+.12*math.dist(m.pos,self.pos[j]))
        elif self.formation in (3,4) and len(alive)==2:
            i = (slot+self.formation)%2
        target = self.pos[i]
        m.cooldown = max(0,m.cooldown-1)
        distance = math.dist(m.pos,target)
        if m.kind=='blast' and distance<=32 and self.open_path(m.pos,target,1):
            self.strike(m,m.hp)
            return
        if m.ranged and distance<=240 and self.open_path(m.pos,target):
            if not m.cooldown:
                v = (target-m.pos)*SHOT_SPEED/max(distance,.01)
                if distance<1:
                    v = np.array([SHOT_SPEED,0.])
                self.bullets.append((m.pos.copy(),v,HOSTILE,self.enemy_damage))
                m.cooldown = SHOT_DELAY
            if distance<(165 if self.formation==2 else 100):
                dest = m.pos+(m.pos-target)*m.speed/max(distance,1)
                if self.walkable(dest):
                    m.pos = dest
            elif self.formation in (2,3,4) and distance>120:
                d = target-m.pos
                lateral = np.array([-d[1],d[0]])*m.speed/distance
                dest = m.pos+lateral*(1 if (slot+self.formation)%2 else -1)
                if self.walkable(dest) and self.open_path(dest,target):
                    m.pos = dest
            return
        if not m.ranged and distance<=22 and self.open_path(m.pos,target,1):
            if not m.cooldown and not self.grace[i]:
                m.cooldown = 45
                self.damage(i,self.enemy_damage)
            return
        # La formación puede cambiar el destino de la ruta sin cambiar el objetivo del ataque.
        goal = target
        if self.formation in (3,4) and distance>95:
            delta = target-m.pos
            side = 1 if (slot//2+self.formation)%2 else -1
            flank = target+side*np.array([-delta[1],delta[0]])*60/distance
            if self.walkable(flank):
                goal = flank
        delta = self.routes.waypoint(self,m.pos,goal,m)-m.pos
        length = math.hypot(*delta)
        if length:
            dest = m.pos+delta*min(1,m.speed/length)
            if self.walkable(dest):
                m.pos = dest

    def dash(self,i,direction):
        # Recorre hasta 90 unidades y activa la recarga solo si el héroe pudo moverse.
        origin = self.pos[i].copy()
        for distance in range(1,91):
            dest = origin + direction*distance
            if not self.walkable(dest):
                break
            self.pos[i] = dest
        if np.array_equal(origin,self.pos[i]):
            return
        self.dash_ready[i] = self.tick+self.dash_cooldown
        self.grace[i] = max(self.grace[i],FPS//5)

    def update_dash(self,actions):
        # Procesa la esquiva manual y busca una salida segura si rodean a la compañera.
        requested,self.dash_requested = self.dash_requested,False
        self.last_direction = int(actions[0])%9 or self.last_direction
        for i in (0,1):
            if self.hp[i]<=0 or self.tick<self.dash_ready[i]:
                continue
            if self.gojo and self.boss and self.tick<self.gojo.stun[i]:
                continue
            if i==0:
                if requested:
                    self.dash(i,MOVES[self.last_direction])
                continue
            nearby = [m.pos for m in self.monsters if math.dist(m.pos,self.pos[i])<130]
            clearance = lambda point: min(math.dist(point,p) for p in nearby)
            if sum(math.dist(self.pos[i],p)<=45 for p in nearby)<2:
                continue
            # Solo gasta la esquiva si gana más de 12 unidades de separación.
            best = clearance(self.pos[i])+12
            escape = None
            for direction in MOVES[1:]:
                endpoint = self.pos[i]
                for distance in range(5,91,5):
                    dest = self.pos[i]+direction*distance
                    if not self.walkable(dest):
                        break
                    endpoint = dest
                score = clearance(endpoint)
                if score>best:
                    best,escape = score,direction
            if escape is not None:
                self.dash(i,escape)

    def advance_chapter(self):
        # Limpia los ataques pendientes y espera a que termine la transición antes de continuar.
        self.bullets.clear()
        self.ultimate.shots.clear()
        self.ultimate.bursts.clear()
        self.slashes.clear()
        self.dash_requested = False
        self.ultimate.request = [False,False]
        self.ultimate.fired.clear()
        self.fired[:] = [None,None]
        self.jump_event = None
        duration = SUMMON if self.chapter==1 else RETURN
        if self.tick-self.interlude>=duration:
            self.interlude = None
            self.chapter += 1
            self.progress = [0,0]
            self.grace = [FPS,FPS]
            for i in (0,1):
                self.hp[i] = max(50,self.hp[i])
            self.summon_boss()
        return False,False

    def step(self,actions):
        # Simula un fotograma y devuelve dos indicadores de fin de partida.
        self.jump_event = None
        self.tick += 1
        if self.interlude is not None:
            return self.advance_chapter()
        self.grace = [max(0,t-1) for t in self.grace]
        fighting_sukuna = self.sukuna is not None and self.boss is not None
        period = SUKUNA_DROP_PERIOD if fighting_sukuna else DROP_PERIOD
        if self.tick % period == 0:
            self.make_room()
            self.spawn()
            # Each supply normally drops with probability 1/len(KINDS).
            if fighting_sukuna and self.rng.random()<SUKUNA_EXTRA_CHANCE:
                self.make_room()
                self.spawn(kinds=SUKUNA_SUPPLIES)
        if self.tick%(3*DROP_PERIOD)==0 and len(self.packs)<4:
            self.spawn(pack=True)
        if self.rest:
            self.rest -= 1
            if not self.rest:
                self.next_wave()
        elif self.pending and self.tick>=self.next_spawn:
            self.release()
        if self.gojo and self.boss:
            self.gojo.refresh(self.tick)
            actions = [0 if self.tick<self.gojo.stun[i] else action
                       for i,action in enumerate(actions)]
        # Resuelve las acciones de los héroes antes de mover a los enemigos.
        self.update_dash(actions)
        self.update_team(actions)
        self.ultimate.step(self)
        self.update_bullets()
        if self.interlude is not None:
            return self.advance_chapter()
        if self.boss_only and self.boss is None:
            self.bullets.clear()
            return True,False
        # Guarda una copia antes del movimiento para estimar la velocidad en el siguiente fotograma.
        self.last_positions = {m:m.pos.copy() for m in self.monsters}
        for slot,m in enumerate(self.monsters.copy()):
            self.chase(m,slot)
        update_zones(self)
        if max(self.hp)<=0:
            return True,False
        self.rescue()
        # Espera a que desaparezcan también las zonas de daño antes de cerrar la oleada.
        if not self.rest and not self.pending and not self.monsters and not self.zones:
            if self.wave%10==0 and not self.phase:
                self.summon_boss()
                return False,False
            self.rest = 5*FPS
            self.bullets.clear()
        return False,False
