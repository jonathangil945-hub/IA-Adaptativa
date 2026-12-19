"""Paired boss practice. Run with python -m ai.training.mahoraga."""
from concurrent.futures import ProcessPoolExecutor
import argparse
import json
from statistics import mean
from ai.agents.partner import Partner
from game.engine.dungeon import Dungeon
from game.combat.hazards import BOSS_HP

METRICS = ('score','net_damage','hero_hp','ally_hp','revives','downs','win_rate','ticks')


def trial(job):
    # Simula un combate con los parámetros indicados y mide daño, supervivencia, rescates y duración.
    seed,phase,spacing,limit = job
    a = Dungeon(seed,boss_only=True)
    agent = Partner.simulation(a.wave)
    agent.boss_ranges = (spacing,spacing)
    if phase==2:
        a.boss.hp = BOSS_HP//2
        a.immune = [(seed+i)%5 for i in range(3)]
        a.phase = 2
        a.next_poison = 1
    initial = a.boss.hp
    if seed%4==3:
        a.hp[0] = 0
    for t in range(limit):
        human = 9 + ((0,3,0,4)[t//42%4] if seed%2 else 0)
        if a.gear[0][0] in a.immune:
            human += 36
        if any(a.step([human,agent.action(a)])):
            break
    damage = initial-(a.boss.hp if a.boss else 0)
    score = damage+3*sum(a.hp)+150*a.rescues[1]-180*a.downs
    return list(map(float,(score,damage,*a.hp,a.rescues[1],a.downs,a.boss is None,t+1)))


def evaluate(pool,seeds,phase,options,limit):
    # Compara las opciones de una fase con semillas compartidas y calcula la media de cada métrica.
    jobs = [(s,phase,r,limit) for s in seeds for r in options]
    rows = list(pool.map(trial,jobs))
    return {r:dict(zip(METRICS,(round(mean(col),3) for col in zip(*rows[i::len(options)]))))
            for i,r in enumerate(options)}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--long',action='store_true',help='Compare deployed ranges with baseline')
    args = parser.parse_args()
    with ProcessPoolExecutor(8) as pool:
        for phase in (2,1):
            if args.long:
                result = evaluate(pool,range(200,216),phase,[0,Partner.boss_ranges[phase-1]],18000)
                print(phase,'long',json.dumps(result),flush=True)
                continue
            train = evaluate(pool,range(24),phase,[0,100,145,200],660)
            print(phase,'train',json.dumps(train),flush=True)
            best = max(train,key=lambda r:train[r]['score'])
            test = evaluate(pool,range(100,116),phase,sorted({0,best}),1080)
            print(phase,'test',json.dumps(test),flush=True)
