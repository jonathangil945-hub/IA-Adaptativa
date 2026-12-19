"""Headless tactical practice and paired evaluation on disjoint encounter seeds."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import sqlite3
from copy import deepcopy
from contextlib import closing
from uuid import uuid4

import numpy as np
from game.engine.arena import Arena
from game.engine.dungeon import Dungeon
from ai.agents.baseline import baseline
from ai.agents.partner import Partner
from ai.agents.hybrid import (ROOT,ROLES,Policy,demonstrations,imitate,learn,load,
                              move,situation,label,values)
from ai.memory.history import recent
from ai.memory import encounters


def formation_example(a):
    # Genera un ejemplo de formación según la posición y el estado visible de los héroes.
    """Demonstrate coordinated target selection using only public information."""
    if min(a.hp)<=0:
        return 0
    if abs(a.hp[0]-a.hp[1])>=25:
        return 1
    if any(m.ranged and min(np.linalg.norm(m.pos-p) for p in a.pos)<120
           for m in a.monsters):
        return 2
    if len(a.monsters)>=3:
        return 3 if a.pos[0,1]<a.pos[1,1] else 4
    return 0


def episode(job):
    # Simula un duelo o una oleada y devuelve decisiones, puntuaciones y ejemplos de imitación.
    seed,mode,tables,explore = job
    team = mode=='team'
    a = Dungeon(seed) if team else Arena(seed)
    if team:
        # Sample difficult mid-wave fights, including rescues, without intermissions.
        a.monsters.clear()
        a.wave = 2+seed%4
        a.next_wave()
        a.pending = 3+seed%6
        a.pos[:] = [[285,180],[435,225]]
        if seed%7==0:
            a.hp[0] = 0
        elif seed%3==0:
            a.hp[seed%2] = 40
        partner = Partner.simulation(a.wave)
        roles = ('ally','swarm')
    else:
        roles = ('duel',)
    agents = {r:Policy(r,tables[r],explore,seed*9+i) for i,r in enumerate(roles)}
    rival_choice = 0
    demos = {role:[] for role in roles}
    result = 0
    for t in range(540 if team else 650):
        if team:
            a.formation = agents['swarm'].decide(a)
            base = partner.action(a)
            if t%20==0 and a.monsters:
                demos['swarm'].append((situation(a,'swarm'),formation_example(a)))
                if a.hp[1]>0:
                    demos['ally'].append((situation(a,'ally'),label(a.target(1)-a.pos[1],base)))
            ally = move(a,1,base,agents['ally'].decide(a))
            # Alternate stationary and lateral companions.
            human = 9+((0,3,0,4)[(t//36)%4] if seed%2 else 0)
            done,_ = a.step([human,ally])
            if done or a.rest:
                result = -1 if done else 1
                break
        else:
            other = baseline(a,0)
            if seed%2 and tables.get('rival'):
                if t%20==0:
                    s = situation(a,'duel',0)
                    row = tables['rival'].get(s)
                    rival_choice = int(np.argmax(values(row))) if row else 0
                other = move(a,0,other,rival_choice)
            base = baseline(a,1)
            ally = move(a,1,base,agents['duel'].decide(a))
            done,_ = a.step([other,ally])
            if done:
                break
    if not team:
        result = int(np.sign(a.hp[1]-a.hp[0]))
    traces,scores = {},{}
    for role,agent in agents.items():
        bonus = -result if role=='swarm' else result
        traces[role] = agent.end(a,bonus)
        scores[role] = float(agent.score(a)+bonus)
    return traces,scores,demos


def save(role,table,report):
    # Guarda la versión candidata y actualiza la referencia activa solo si supera la evaluación.
    name = role+'-'+uuid4().hex+'.json'
    (ROOT/name).write_text(json.dumps(dict(table=table,report=report)))
    for version in (['draft','active'] if report['accepted'] else ['draft']):
        pointer = ROOT/f'{role}-{version}.txt'
        tmp = ROOT/(name+'.tmp')
        tmp.write_text(name)
        tmp.replace(pointer)


def refine_support(pool,tables,active,seed):
    # Compara variantes de apoyo en los mismos ocho escenarios y conserva la de mayor media.
    """Policy search on training encounters only, with conservative fallbacks."""
    variants = [tables['ally']]
    for mask in (('0',),('1',),('2',),('0','1'),('1','2')):
        restricted = {s:row for s,row in tables['ally'].items() if s[0] in mask}
        variants.append(restricted)
    for action in range(1,5):
        variant = deepcopy(tables['ally'])
        for state,row in variant.items():
            if state[0]=='1':
                row[1][action] = max(row[1])+.15
        variants.append(variant)
    jobs = [(seed+60000+j,'team',dict(active,ally=v),0) for v in variants for j in range(8)]
    scores = np.array([s['ally'] for _,s,_ in pool.map(episode,jobs)]).reshape(-1,8)
    return variants[int(np.argmax(scores.mean(axis=1)))]


def practice(rounds=6,batch=16,games=12,workers=4,records=(),modes=('duel','team'),seed=10):
    # Combina experiencia registrada y simulaciones antes de evaluar por separado cada rol.
    ROOT.mkdir(exist_ok=True,parents=True)
    active = {r:load(r) for r in ROLES}
    tables = {r:load(r,'draft') or load(r) for r in ROLES}
    roles = [r for r in ROLES if ('duel' if r=='duel' else 'team') in modes]
    demos = 0
    if any(not tables[r] for r in roles):
        for frames in recent(40):
            samples = list(demonstrations(frames[::10]))
            demos += len(samples)
            for r in roles:
                if not (ROOT/f'{r}-draft.txt').exists():
                    imitate(tables[r],samples)
    for record in records:
        for r in roles:
            imitate(tables[r],record['demos'])
            learn(tables[r],record['traces'][r])
        demos += len(record['demos'])
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for cycle in range(rounds):
            jobs = [(seed+cycle*batch+j,mode,dict(tables,rival=active['duel'] or tables['duel']),
                     .32-.22*cycle/max(1,rounds-1)) for j in range(batch) for mode in modes]
            # Materialize before updating: all opponents in a batch stay frozen.
            for traces,_,examples in list(pool.map(episode,jobs)):
                for role,trace in traces.items():
                    imitate(tables[role],examples[role])
                    learn(tables[role],trace)
            print('practice',cycle+1,'/',rounds,flush=True)
        reports = {}
        for role in roles:
            mode = 'duel' if role=='duel' else 'team'
            candidate = tables[role]
            if role=='ally' and rounds>=4:
                candidate = refine_support(pool,tables,active,seed)
            jobs = [(900000+seed+j,mode,dict(active,**{role:policy},rival=active['duel']),0)
                    for j in range(games) for policy in (active[role],candidate)]
            scores = np.array([s[role] for _,s,_ in pool.map(episode,jobs)]).reshape(-1,2)
            before,after = scores.mean(axis=0)
            report = dict(role=role,before=float(before),after=float(after),games=games,
                          practice=rounds*batch,demos=demos,seed=seed,
                          better=int(sum(scores[:,1]>scores[:,0])),
                          worse=int(sum(scores[:,1]<scores[:,0])),
                          accepted=bool(after>before and sum(scores[:,1]>scores[:,0])>=sum(scores[:,1]<scores[:,0])))
            print(report,flush=True)
            save(role,candidate,report)
            reports[role] = report
    return reports


def benchmark(games,workers,seed,modes=('duel','team')):
    # Compara cada política activa con su referencia usando las mismas semillas en cada par.
    """Hold the other team fixed and disable only the role being measured."""
    active = {r:load(r) for r in ROLES}
    report = {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for role in ROLES:
            mode = 'duel' if role=='duel' else 'team'
            if mode not in modes:
                continue
            jobs = [(seed+j,mode,dict(active,**{role:policy},rival=active['duel']),0)
                    for j in range(games) for policy in ({},active[role])]
            scores = np.array([s[role] for _,s,_ in pool.map(episode,jobs)]).reshape(-1,2)
            delta = scores[:,1]-scores[:,0]
            report[role] = dict(reference=float(scores[:,0].mean()),active=float(scores[:,1].mean()),
                                better=int(sum(delta>0)),worse=int(sum(delta<0)),ties=int(sum(delta==0)),
                                version=(ROOT/f'{role}-active.txt').read_text().strip() if active[role] else None)
            print(role,report[role],flush=True)
    ROOT.mkdir(exist_ok=True,parents=True)
    (ROOT/f'benchmark-{seed}.json').write_text(json.dumps(dict(games=games,seed=seed,results=report),indent=2))


def drain(rounds=2,batch=4,games=8,workers=2):
    # Reserva la cola para un único proceso y confirma cada lote después de entrenarlo.
    ROOT.mkdir(exist_ok=True,parents=True)
    with closing(sqlite3.connect(ROOT/'worker.sqlite3',timeout=1)) as lock:
        try:
            lock.execute('BEGIN IMMEDIATE')
        except sqlite3.OperationalError as exc:
            if exc.sqlite_errorcode==sqlite3.SQLITE_BUSY:
                return
            raise
        while (job:=encounters.take()) is not None:
            mode,ids,records = job
            practice(rounds,batch,games,workers,records,(mode,),seed=10000+max(ids)*32)
            encounters.complete(ids)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--queue',action='store_true')
    p.add_argument('--benchmark',action='store_true')
    p.add_argument('--mode',choices=['both','team','duel'],default='both')
    for name,default in [('rounds',6),('batch',16),('games',12),('workers',4),('seed',10)]:
        p.add_argument('--'+name,type=int,default=default)
    args = p.parse_args()
    if args.queue:
        drain()
        raise SystemExit
    modes = ('team','duel') if args.mode=='both' else (args.mode,)
    check = args.benchmark
    del args.mode,args.queue,args.benchmark
    if min(vars(args).values())<1:
        p.error('All arguments must be positive')
    if check:
        benchmark(args.games,args.workers,args.seed,modes)
    else:
        practice(**vars(args),modes=modes)
