import argparse
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

import numpy as np
import torch
from stable_baselines3 import PPO

from ai.environment.duel import DuelEnv
from ai.agents.baseline import baseline
from ai.agents.pickups import pursue
from ai.agents.opponents import frozen, human_policy
from ai.agents.hybrid import Policy, move
from ai.memory.history import profile, recent, duel_plan, next_job, complete_job

ROOT = Path('models/cover')


def clone_actions(model,history):
    # Ajusta el actor para aumentar la probabilidad de las acciones humanas compatibles.
    """Maximum likelihood fit of the actor to compatible human inputs."""
    pairs = [(f['player_obs'],f['actions'][0]) for episode in history for f in episode
             if len(f['player_obs'])==model.observation_space.shape[0]
             and 0<=f['actions'][0]<model.action_space.n]
    if not pairs:
        return 0
    obs = torch.tensor([x for x,_ in pairs],dtype=torch.float32)
    actions = torch.tensor([y for _,y in pairs],dtype=torch.long)
    policy = model.policy
    policy.set_training_mode(True)
    optimizer = torch.optim.Adam(policy.parameters(),lr=.0003)
    for indices in torch.randperm(len(pairs))[:8192].split(128):
        loss = -policy.get_distribution(obs[indices]).log_prob(actions[indices]).mean()
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(policy.parameters(),.5)
        optimizer.step()
    return min(8192,len(pairs))


def evaluate(policy, style, games, humans=None):
    # Mide el resultado medio de la política frente al estilo de rival indicado.
    scores = []
    for seed in range(games):
        env = DuelEnv(human_policy(humans) if humans else None)
        obs,_ = env.reset(seed=73000+seed)
        tactics = Policy('duel') if not policy else None
        while True:
            action = pursue(env.arena,1,policy(obs)) if policy else move(env.arena,1,baseline(env.arena,1,style),
                                                     tactics.decide(env.arena))
            obs,_,done,timeout,_ = env.step(action)
            if done or timeout:
                break
        diff = float(env.arena.hp[1]-env.arena.hp[0])
        scores.append(float(np.sign(diff))+diff/200)
        env.close()
    return float(np.mean(scores))


def train(steps, resume=False, mode='rules', games=4, match_id=None):
    # Entrena un candidato PPO y compara su rendimiento antes de decidir si sustituye al modelo activo.
    torch.set_num_threads(1)
    ROOT.mkdir(exist_ok=True,parents=True)
    pointer = ROOT/'active.txt'
    current = pointer.read_text().strip() if pointer.exists() else None
    champion = PPO.load(ROOT/current,device='cpu') if current else None
    rival = None
    history = list(recent(weighted=True,until=match_id)) if mode == 'human' else []
    if history:
        rival = human_policy(history)
    if mode == 'self' and champion:
        rival = frozen(champion)
    env = DuelEnv(rival)
    draft = ROOT/'candidate.txt'
    source = draft.read_text().strip() if draft.exists() else current
    if resume and source:
        model = PPO.load(ROOT/source,env=env,device='cpu')
    else:
        model = PPO('MlpPolicy',env,n_steps=256,batch_size=64,device='cpu',verbose=0)
    cloned = clone_actions(model,history)
    if history and champion:
        # Alternate human-style episodes with a frozen, independently loaded opponent.
        env.rotation = [rival,frozen(champion),None]
    model.learn(total_timesteps=steps,reset_num_timesteps=not resume)
    env.close()
    name = uuid4().hex
    file = name+'.zip'
    model.save(ROOT/file)
    style = (*profile(),*duel_plan())
    results = {}
    for human in ([None,history] if history else [None]):
        key = 'human' if human else 'rules'
        previous = evaluate(frozen(champion) if champion else None,style,games,human)
        new = evaluate(frozen(model),style,games,human)
        results[key] = [previous,new]
    accepted = (all(b>=a for a,b in results.values()) and
                any(b>a for a,b in results.values()))
    report = dict(model=file,previous=current,source=source if resume else None,cloned=cloned,
                  games=games,mode=mode,scores=results,accepted=accepted,match_id=match_id)
    (ROOT/(name+'.json')).write_text(json.dumps(report,indent=2))
    for target in ([draft,pointer] if accepted else [draft]):
        tmp = ROOT/(name+'.tmp')
        tmp.write_text(file)
        os.replace(tmp,target)
    print(report,flush=True)
    return report


def drain_queue(steps,games):
    # Procesa las partidas pendientes bajo un bloqueo independiente del historial de juego.
    # A separate SQLite writer lock survives game restarts without blocking match saves.
    ROOT.mkdir(exist_ok=True,parents=True)
    with closing(sqlite3.connect(ROOT/'worker.sqlite3',timeout=1)) as lock:
        try:
            lock.execute('BEGIN IMMEDIATE')
        except sqlite3.OperationalError as exc:
            if exc.sqlite_errorcode==sqlite3.SQLITE_BUSY:
                return
            raise
        while (job := next_job()) is not None:
            train(steps,True,'human',games,match_id=job)
            complete_job(job)


def main():
    # Interpreta los argumentos para ejecutar el entrenamiento solicitado o atender la cola.
    p = argparse.ArgumentParser()
    p.add_argument('--steps',type=int,default=100000)
    p.add_argument('--resume',action='store_true')
    p.add_argument('--queue',action='store_true')
    p.add_argument('--mode',choices=['human','rules','self'],default='rules')
    p.add_argument('--games',type=int,default=4)
    args = p.parse_args()
    if min(args.steps,args.games)<1:
        p.error('Los pasos y las partidas deben ser positivos')
    if args.queue:
        drain_queue(args.steps,args.games)
    else:
        train(args.steps,args.resume,args.mode,args.games)


if __name__ == '__main__':
    main()
