"""Shared movement vocabulary, separate imitation and Q values for each role."""
import json
import math
import random
from pathlib import Path

import numpy as np
from game.engine.arena import MOVES, WIDTH, HEIGHT
from ai.memory.online import Feedback

ROOT = Path('models/hybrid')
ROLES = ('duel','ally','swarm')
INTERVAL = 20


def state(distance,hp,visible):
    # Codifica tres rangos de distancia, vida inferior a 45 y visibilidad en una clave de tres dígitos.
    return f'{int(distance>85)+int(distance>200)}{int(hp<45)}{int(visible)}'


def label(delta,action):
    # Compara el avance frontal y lateral para clasificar el movimiento respecto al objetivo.
    v = MOVES[action%9]
    x,y = delta
    if not action%9 or not (x or y):
        return 0
    dot = x*v[0]+y*v[1]
    cross = x*v[1]-y*v[0]
    return (1 if dot>0 else 2) if abs(dot)>=abs(cross) else (3 if cross>0 else 4)


def demonstrations(frames):
    # Convierte las posiciones normalizadas a píxeles y empareja cada estado con la maniobra humana.
    for frame in frames:
        obs = frame['player_obs']
        delta = ((obs[2]-obs[0])*WIDTH,(obs[3]-obs[1])*HEIGHT)
        yield state(math.hypot(*delta),100*obs[4],obs[7]),label(delta,frame['actions'][0])


def imitate(table,samples):
    # Cuenta las demostraciones por maniobra. Cada opción empieza con un voto para evitar frecuencias nulas.
    # Cada fila separa los votos humanos, los valores Q y las visitas de cada acción.
    for s,action in samples:
        row = table.setdefault(s,[[1]*5,[0.]*5,[0]*5])
        row[0][action] += 1


def values(row):
    # Suma al valor Q una pequeña bonificación proporcional a la frecuencia de imitación.
    counts,q,_ = row
    return [v+.12*c/sum(counts) for c,v in zip(counts,q)]


def learn(table,trajectory):
    # Recorre la partida hacia atrás para propagar las recompensas a decisiones anteriores.
    for s,action,reward,next_state in reversed(trajectory):
        row = table.setdefault(s,[[1]*5,[0.]*5,[0]*5])
        target = reward
        # Si hay continuidad, añade el 92 % del mejor valor futuro. Al final solo cuenta la recompensa.
        if next_state in table:
            target += .92*max(table[next_state][1])
        row[2][action] += 1
        # El aprendizaje se ralentiza con la práctica, pero siempre corrige al menos un 4 % del error.
        rate = max(.04,.4/math.sqrt(row[2][action]))
        row[1][action] += rate*(target-row[1][action])


def load(role,version='active'):
    # Busca la versión del rol y devuelve una tabla vacía si aún no existe el archivo de referencia.
    pointer = ROOT/f'{role}-{version}.txt'
    if not pointer.exists():
        return {}
    return json.loads((ROOT/pointer.read_text().strip()).read_text())['table']


def situation(a,role,index=1):
    # Resume la escena desde la perspectiva del rol que decide. Sin enemigos no hay táctica de oleada.
    if role=='duel':
        return state(math.dist(*a.pos),a.hp[index],a.visible())
    if not a.monsters:
        return None
    if role=='swarm':
        alive = [j for j in (0,1) if a.hp[j]>0]
        if not alive:
            return None
        d,j,m = min(((math.dist(a.pos[j],m.pos),j,m) for j in alive for m in a.monsters),
                    key=lambda t:t[0])
        return state(d,min(a.hp[k] for k in alive),a.open_path(a.pos[j],m.pos))
    p = a.pos[index]
    target = min(a.monsters,key=lambda m:math.dist(m.pos,p)).pos
    return state(math.dist(target,p),a.hp[index],a.open_path(p,target))


def evade(a,i,base):
    # Comprueba si hace falta corregir la dirección para esquivar los proyectiles visibles.
    """Score short, legal escape paths against visible projectiles."""
    p = a.pos[i]
    shots = []
    for q,v,owner,*_ in a.bullets:
        if owner==i:
            continue
        t = (p-q)@v/(v@v)
        if 0<t<14 and math.dist(p,q+t*v)<30 and a.open_path(q,p):
            shots.append((q,v))
    if not shots:
        return base
    speed = a.speed(i)
    def score(index):
        # Descarta rutas bloqueadas y favorece la dirección original cuando deja suficiente margen.
        velocity = MOVES[index]*speed
        if not a.walkable(p+velocity*4):
            return -100.
        clearance = 24.
        for q,v in shots:
            relative = v-velocity
            t = min(14,max(0,(p-q)@relative/max(.001,relative@relative)))
            clearance = min(clearance,math.dist(p,q+t*relative))
        return clearance+2*(index==base%9)
    return base-base%9+max(range(9),key=score)


def move(a,i,base,choice):
    # Traduce la maniobra aprendida a una dirección sin anular las esquivas ni los rescates prioritarios.
    if a.cooperative:
        if a.boss is not None:
            a.support_plan = 0
            return base
        a.support_plan = choice
    elif choice:
        dodge = evade(a,i,base)
        if (dodge!=base or base>=18 or a.gear[i][1] is None
                or getattr(a,'pickup_targets',(None,None))[i] is not None):
            return dodge
        if any(owner!=i and math.dist(q,a.pos[i])<90 for q,_,owner,*_ in a.bullets):
            return base
    if not choice or a.hp[i]<=0:
        return base
    p = a.pos[i]
    if a.cooperative:
        if not a.monsters or a.hp[1-i]<=0 or base>=108 or any(z.contains(p) for z in a.zones):
            return base
        # Respeta la ruta de emergencia si ya permite esquivar o proteger al compañero.
        if base%9:
            return base
        if any(not m.ranged and math.dist(p,m.pos)<65 for m in a.monsters):
            return base
        if any(owner==2 and math.dist(q,p)<75 for q,_,owner,*_ in a.bullets):
            return base
        # Prioriza enemigos heridos para evitar cambiar de objetivo a cada paso.
        if a.support_target is not None:
            visible = [m for m in a.monsters if a.open_path(p,m.pos)]
            if visible:
                a.support_target = min(visible,key=lambda m:
                    m.hp + .14*math.dist(m.pos,p) + .09*math.dist(m.pos,a.pos[0]))
        target = a.target(i)
        # Conserva la ruta de rescate y evita entrar en un grupo o abandonar al otro héroe.
        friend = a.pos[1-i]
        if math.dist(p,friend)>120 or math.dist(p,target)>205:
            return base
    else:
        target = a.pos[1-i]
    if not a.open_path(p,target):
        return base
    x,y = target-p
    v = ((0,0),(x,y),(-x,-y),(-y,x),(y,-x))[choice]
    if not a.cooperative and math.hypot(x,y)>200:
        v = (x+.55*v[0],y+.55*v[1])
    # El resto módulo 9 codifica la dirección. Los demás controles quedan intactos.
    for idx in np.argsort(-(MOVES@v)):
        if a.walkable(p+MOVES[idx]*a.speed(i)):
            if a.cooperative:
                future = p+MOVES[idx]*25
                if math.dist(future,friend)>148 or not a.open_path(p,future,10):
                    return base
                if any(not m.ranged and math.dist(future,m.pos)<44 for m in a.monsters):
                    return base
            return base-base%9+int(idx)
    return base


class Policy:
    def __init__(self,role,table=None,epsilon=0,seed=0):
        # Prepara la tabla del rol, el generador de exploración y el historial de decisiones de este episodio.
        self.role = role
        self.table = load(role) if table is None else table
        self.rng = random.Random(seed)
        self.epsilon = epsilon
        self.trace = []
        self.last = None
        self.choice = 0

    def score(self,a):
        # En duelo mide la ventaja de vida. En equipo combina salud, bajas, rescates y caídas e invierte el signo para la horda.
        if self.role=='duel':
            return (a.hp[1]-a.hp[0])/100
        score = (sum(a.hp)/200 + .3*min(a.hp)/100 + .12*a.kills
                 + .15*a.total_rescues - .25*a.downs)
        return -score if self.role=='swarm' else score

    def decide(self,a):
        # Mantiene la maniobra durante el intervalo y después elige entre explorar y usar la mejor opción conocida.
        if self.last is not None and a.tick-self.last[0]<INTERVAL:
            return self.choice
        s = situation(a,self.role)
        if s is None:
            return 0
        self.transition(a,s,0)
        if self.rng.random()<self.epsilon:
            self.choice = self.rng.randrange(5)
        elif s in self.table:
            self.choice = int(np.argmax(values(self.table[s])))
        else:
            self.choice = 0
        self.last = a.tick,s,self.score(a)
        return self.choice

    def transition(self,a,next_state,bonus):
        # Asigna a la maniobra anterior el cambio de puntuación y guarda el estado al que condujo.
        if self.last is not None:
            _,s,before = self.last
            self.trace.append((s,self.choice,float(self.score(a)-before+bonus),next_state))
            self.last = None

    def end(self,a,result):
        # Cierra la última transición con el resultado final y sin un estado futuro.
        self.transition(a,None,result)
        return self.trace


class Session:
    """One duel or wave. Apply live feedback over the last promoted policies."""
    def __init__(self,team):
        # Crea los agentes del modo elegido y recupera la experiencia acumulada entre partidas.
        self.team = team
        self.roles = ('ally','swarm') if team else ('duel',)
        self.agents = {r:Policy(r) for r in self.roles}
        self.samples = []
        self.feedback = Feedback()
        self.boss_window = None
        self.boss_choices = []
        self.before = None

    def decide(self,a,role):
        # Consulta la memoria en vivo solo cuando el agente inicia una decisión nueva.
        agent = self.agents[role]
        previous = agent.last
        agent.decide(a)
        if agent.last is not previous and agent.last is not None:
            agent.choice = self.feedback.start(role,agent.last[1],agent.choice)
        return agent.choice

    def partner_action(self,a,partner):
        # Ajusta distancia y umbral de rescate cuando cambia la situación del jefe o pasan 60 pasos.
        if a.boss is not None and a.hp[1]>0:
            # La clave separa cada jefe por fase, caída del jugador y salud de la compañera.
            state = f'{a.phase}:{int(a.hp[0]<=0)}:{int(a.hp[1]<45)}'
            if a.gojo:
                state = 'gojo:'+state
            if a.sukuna:
                state = 'sukuna:'+state
            if a.shadows:
                state = 'shadows:'+state
            if (self.boss_window is None or self.boss_window[0]!=state
                    or a.tick-self.boss_window[1]>=60):
                for agent in self.agents.values():
                    agent.transition(a,None,0)
                self.feedback.active.clear()
                choice = self.feedback.start('boss',state,0,3)
                self.boss_window = state,a.tick
                self.boss_choices.append((a.tick,state,choice))
                partner.boss_ranges = (type(partner).boss_ranges,(115,115),(185,185))[choice]
                partner.rescue_threshold = (60,45,80)[choice]
        return partner.action(a)

    def observe(self,a,finished):
        # Compara la vida y los eventos antes y después del paso para premiar la decisión que los precedió.
        """Credit the decision that preceded this physics step, including lethal hits."""
        if self.before is None:
            return
        human,ai,kills,rescues,boss_hp,barrier = self.before
        self.before = None
        own = (a.hp[1]-ai)/100
        hero = (a.hp[0]-human)/100
        if self.team:
            result = (1 if max(a.hp)>0 else -1) if finished or a.rest else 0
            reward = own+hero+.12*(a.kills-kills)+.35*(a.total_rescues-rescues)
            if boss_hp is not None:
                damage = boss_hp-(a.boss.hp if a.boss else 0)
                if a.gojo:
                    # Premia el daño a la barrera de Gojo sin penalizar su recarga automática.
                    damage += max(0,barrier-a.gojo.shield)
                if ai>0:
                    self.feedback.reward('boss',reward+damage/500)
                self.feedback.reward('boss',result)
            else:
                if ai>0:
                    self.feedback.reward('ally',reward)
                self.feedback.reward('ally',result)
                self.feedback.reward('swarm',-reward-result)
        else:
            result = np.sign(a.hp[1]-a.hp[0]) if finished else 0
            self.feedback.reward('duel',own)
            self.feedback.reward('duel',result-hero)
        if finished or (self.team and a.rest) or a.tick%300==0:
            self.feedback.save()

    def action(self,a,human,base):
        # Guarda la escena previa, recoge ejemplos humanos y aplica la táctica al movimiento base.
        if self.team and a.rest:
            return base
        boss = self.team and a.boss is not None
        self.before = (*a.hp,a.kills if self.team else 0,
                       a.total_rescues if self.team else 0,a.boss.hp if boss else None,
                       a.gojo.shield if boss and a.gojo else 0)
        if boss or (self.team and not a.monsters):
            if boss:
                a.support_plan = 0
            return base
        if a.tick%INTERVAL==0 and a.hp[0]>0:
            self.samples.append((situation(a,self.roles[0],0),label(a.target(0)-a.pos[0],human)))
        if self.team:
            a.formation = self.decide(a,'swarm')
        if self.team and a.hp[1]<=0:
            self.agents['ally'].transition(a,None,0)
            return base
        choice = self.decide(a,self.roles[0])
        return move(a,1,base,choice)

    def finish(self,a):
        # Guarda los ajustes en vivo y reúne ejemplos, transiciones y resultado para el entrenamiento posterior.
        self.feedback.save()
        outcome = (1 if max(a.hp)>0 else -1) if self.team else int(np.sign(a.hp[1]-a.hp[0]))
        traces = {r:agent.end(a,-outcome if r=='swarm' else outcome)
                  for r,agent in self.agents.items()}
        return dict(demos=self.samples,traces=traces,outcome=outcome,boss_choices=self.boss_choices,
                    wave=a.wave if self.team else 0)
