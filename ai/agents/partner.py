"""Team policy with persistent, evolving wave strategies."""
import math
import sqlite3
from contextlib import closing
from pathlib import Path
import numpy as np
from ai.memory import strategy
from ai.agents.pickups import pickup_move
from game.engine.arena import MOVES, FPS
from game.engine.dungeon import HOSTILE, REVIVE, SHOT_SPEED
from game.combat.cover import DEPLOY
from game.combat.arsenal import SWORD, REACH

DB = Path('data/matches/team.sqlite3')


def context(wave):
    # Agrupa las oleadas de tres en tres y comparte el último grupo desde la décima.
    return 'team-' + str(min(3,(wave-1)//3))


def incoming(a,p,horizon):
    # Identifica proyectiles que amenazan la posición durante el intervalo previsto.
    for cut in a.cuts:
        v = cut.velocity
        if any(q is not None and 0<(p-q)@v/(v@v)<horizon and
               math.dist(q+v*((p-q)@v/(v@v)),p)<16 for q in cut.points):
            yield v
    for q,v,owner,*_ in a.bullets:
        if owner!=HOSTILE:
            continue
        t = (p-q)@v/max(.001,v@v)
        if 0<t<=horizon and math.dist(q+t*v,p)<16 and a.open_path(q,p):
            yield v


def viable(a,reserve):
    # Estima si la vida y la energía cubrirán los impactos del rescate y la reserva exigida.
    """Estimate exposure while approaching and staying beside the fallen hero."""
    friend,p = a.pos
    if any(z.contains(friend) or z.contains(p) for z in a.zones):
        return False
    remaining = REVIVE-a.progress[0]
    travel = max(0,math.dist(friend,p)-30)/a.speed(1)
    horizon = remaining+travel
    hits = sum(1 for _ in incoming(a,friend,horizon))
    for m in a.monsters:
        d = math.dist(friend,m.pos)
        if m.kind=='boss':
            continue
        if m.ranged:
            if d<=260 and a.open_path(m.pos,friend) and d/SHOT_SPEED<horizon:
                hits += 1
        else:
            arrival = max(0,d-45)/m.speed
            if arrival<horizon:
                hits += 1+int((horizon-arrival)//45)
    if hits==0:
        return True
    return a.hp[1]+a.players[1].energy > hits*a.enemy_damage+reserve


class Partner:
    # Selected separately for each phase by ai.training.mahoraga.
    boss_ranges = (145, 145)
    rescue_threshold = 60

    @classmethod
    def simulation(cls,wave):
        # Crea una compañera para simulaciones sin consultar ni modificar el historial del jugador.
        # Local rollout without reads or writes to a player's match history.
        agent = cls.__new__(cls)
        agent.phase = context(wave)
        agent.params = strategy.TEAM[0]
        return agent

    def __init__(self,path=DB):
        # Prepara las tablas de resultados y selecciona una estrategia para la primera oleada.
        self.path = Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS waves(
                played TEXT DEFAULT CURRENT_TIMESTAMP, wave INTEGER, tactic TEXT,
                cleared INTEGER, rescues INTEGER, downs INTEGER, ticks INTEGER,
                human_hp REAL, ally_hp REAL, reward REAL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS runs(
                played TEXT DEFAULT CURRENT_TIMESTAMP, wave INTEGER, kills INTEGER,
                ticks INTEGER, rescues INTEGER)""")
        self.choose(1)

    def choose(self,wave):
        # Busca en la memoria táctica los parámetros correspondientes al grupo de oleadas actual.
        self.phase = context(wave)
        with closing(sqlite3.connect(self.path)) as db, db:
            self.params = strategy.select(db,self.phase)
        self.tactic = (('Escolta','Exploración','Defensa')[strategy.TEAM.index(self.params)]
                       if self.params in strategy.TEAM else 'Mixta')

    def finish(self,a):
        # Puntúa el progreso y la supervivencia, registra el resultado y prepara la siguiente estrategia.
        cleared = int(max(a.hp)>0 and not a.monsters and not a.pending)
        elapsed = a.tick-a.started
        progress = (a.kills-a.start_kills)/(10+5*a.wave)
        reward = (cleared + progress*.5 + min(a.hp)/150 + sum(a.hp)/400
                  + min(sum(a.rescues),2)*.12 - .2*a.downs
                  - min(elapsed/(FPS*120),.3) - (1-cleared))
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""INSERT INTO waves(wave,tactic,cleared,rescues,downs,ticks,
                       human_hp,ally_hp,reward) VALUES(?,?,?,?,?,?,?,?,?)""",
                       (a.wave,self.tactic,cleared,a.rescues[1],a.downs,elapsed,*a.hp,reward))
            strategy.record(db,context(a.wave),self.params,reward,cleared)
            if not cleared:
                db.execute('INSERT INTO runs(wave,kills,ticks,rescues) VALUES(?,?,?,?)',
                           (a.wave,a.kills,a.tick,a.total_rescues))
        self.choose(a.wave+1 if cleared else 1)

    def action(self,a):
        # Combina protección, rescate, ataques y evasión en una acción para este paso.
        if a.hp[1]<=0:
            return 0
        if not a.rest and self.phase!=context(a.wave):
            self.choose(a.wave)
        friend,p = a.pos
        leash,retreat,reserve = self.params
        spacing = self.boss_ranges[min(a.phase,2)-1] if a.boss else 0
        distance = math.dist(friend,p)
        down = a.hp[0]<=0
        a.rescue_allowed = not down or viable(a,reserve)
        rescue = down and a.rescue_allowed
        # Prioritize imminent threats to either teammate, especially the weaker one.
        def urgency(m):
            # Da prioridad a amenazas cercanas a los héroes y a enemigos que se pueden eliminar pronto.
            own = math.dist(m.pos,p)
            ally = math.dist(m.pos,friend)
            weight = .55 if a.hp[0]<a.hp[1] else .85
            risk = min(own,ally*weight)
            return risk*(.52 if m.ranged else 1)+min(m.hp,80)*.15
        targets = sorted(a.monsters,key=urgency)
        a.support_target = next((m for m in targets if a.open_path(p,m.pos)),None)
        if a.ultimate.available(a,1):
            # Save the charge for bosses or dense groups. Avoid firing into
            # a barrier that will rise before the projectile reaches Gojo.
            barrier = (a.gojo and a.gojo.restore_at is not None
                       and a.gojo.restore_at-a.tick<=math.dist(p,a.boss.pos)/12+1)
            target = a.target(1)
            group = not a.boss and sum(math.dist(m.pos,target)<80 for m in targets)>=3
            a.ultimate.request[1] = bool((a.boss or group) and not barrier and not rescue)
        melee = [m for m in targets if not m.ranged and m.kind!='boss']
        threats = [z for z in a.zones if z.depth(p)>-15]
        danger = min((math.dist(m.pos,p) for m in melee),default=math.inf)
        shots = list(incoming(a,p,30))
        f = a.players[1]
        active,spare = a.gear[1]
        boss_distance = math.dist(p,a.boss.pos) if a.boss else math.inf
        if spacing:
            if a.gojo and a.gojo.skill=='purple':
                axis = a.gojo.axis
                offset = p-a.gojo.center
                if offset@axis>=-40 and abs(offset[0]*axis[1]-offset[1]*axis[0])<62:
                    shots.append(axis*5)
            # Move sideways during the warning, before the crescent appears.
            if a.cut_warning:
                axis,_ = a.cut_warning
                offset = p-a.boss.pos
                if offset@axis>0 and abs(offset[0]*axis[1]-offset[1]*axis[0])<78:
                    shots.append(axis*5)
            if down:
                # A short poison exposure costs less than abandoning a revive.
                danger_zone = any(z.kind!='poison' and a.tick<z.starts and
                                  z.contains(friend) for z in a.zones)
                durable = a.hp[1]+f.energy >= self.rescue_threshold or a.progress[0]>=REVIVE*0.75
                rescue = not danger_zone and (durable or (rescue and not threats))
                a.rescue_allowed = rescue
            leash = 260
        loot = None if rescue else pickup_move(a,1)
        goal = p
        move = 0
        if rescue:
            if distance>27 or not a.open_path(p,friend,1):
                goal = friend
        elif danger<(min(retreat,50) if loot is not None else retreat) or shots or threats or (
                spacing and a.support_target and (boss_distance<spacing-20
                                                  or (distance<68 and loot is None))):
            # Score reachable escape directions, avoiding corners and incoming orbs.
            if spacing:
                nearby = [(q,v) for q,v,owner,*_ in a.bullets
                          if owner==HOSTILE and math.dist(q,p)<65]
                speed = a.speed(1)

            def score(v):
                # Compara rutas de escape por separación, proyectiles, riesgo y distancia al compañero.
                q = p+v*32
                if not a.walkable(q) or not a.open_path(p,q,9.9):
                    return -math.inf
                gap = min((math.dist(q,m.pos) for m in melee),default=120)
                dodge = sum(abs(v[0]*s[1]-v[1]*s[0])*20 for s in shots)
                risk = sum(max(0,15+z.depth(q)) for z in threats)
                bias = 14*float(v@MOVES[loot]) if loot is not None else 0
                if spacing:
                    bias -= abs(math.dist(q,a.boss.pos)-spacing)
                    bias -= 2*max(0,78-math.dist(q,friend))
                    if not a.open_path(q,a.boss.pos):
                        bias -= 28
                    for origin,velocity in nearby:
                        relative = velocity-v*speed
                        t = min(18,max(0,(p-origin)@relative/max(.001,relative@relative)))
                        bias -= 6*max(0,17-math.dist(origin+relative*t,p))
                return gap+dodge-.2*max(0,math.dist(friend,q)-leash)-5*risk+bias
            goal = p+max(MOVES,key=score)*32
        elif loot is not None:
            move = loot
        elif not down and distance>leash:
            goal = friend
        elif targets and a.support_target is None:
            goal = targets[0].pos
        elif spacing and boss_distance>spacing+35:
            goal = a.boss.pos
        if math.dist(goal,p)>4:
            waypoint = a.routes.waypoint(a,p,goal,'ally')
            for idx in np.argsort(-(MOVES@(waypoint-p))):
                if a.walkable(p+MOVES[idx]*a.speed(1)):
                    move = int(idx)
                    break
        guard = bool(shots) or danger<55 or (f.active and danger<85) or (rescue and bool(targets))
        if (a.sukuna or a.shadows) and threats:
            guard = True
        toggle = bool(f.energy) and guard!=f.active
        wall = bool(not spacing and shots and not rescue and not f.energy
                    and a.charges[1] and a.support_target)
        equipped = active
        if a.monsters and (active in a.immune or a.tick%24==0
                            or (active==SWORD and min(danger,boss_distance)>REACH)):
            equipped = a.weapon_pick(1)
        gear = 0 if equipped==active else 72 if equipped==spare else 36
        shoot = (a.support_target is not None and not wall and equipped not in a.immune
                 and not (a.sukuna and a.sukuna.awakening)
                 and a.leap is None and (equipped!=SWORD or min(danger,boss_distance)<=REACH))
        return move+9*int(shoot)+18*int(toggle)+DEPLOY*int(wall)+gear
