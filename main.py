import subprocess
import sys
from pathlib import Path

import numpy as np
import pygame as pg

from ai.agents.baseline import baseline
from ai.agents.pickups import pursue
from ai.memory.history import profile, save_match, duel_plan, next_job
from game.engine.arena import Arena, MOVES, FPS
from game.rendering.view import View
from game.combat.cover import DEPLOY
from game.combat.shadows import SUMMON
from game.gamepad import Gamepad
from game.audio import CombatAudio
from game.rendering.pause import PauseMenu
from game.rendering.home import Home
from game.rendering.weapon_wheel import WeaponWheel
from game.engine.dungeon import Dungeon
from ai.agents.partner import Partner
from ai.agents.hybrid import Session
from ai.memory import encounters


def opponent():
    pointer = Path('models/cover/active.txt')
    if pointer.exists():
        import torch
        from stable_baselines3 import PPO
        torch.set_num_threads(1)
        name = pointer.read_text().strip()
        model = PPO.load(pointer.parent/name,device='cpu')
        return name, lambda a,obs: pursue(a,1,int(model.predict(obs,deterministic=True)[0]))
    params = duel_plan()
    style = (*profile(),*params)
    def decide(a,obs):
        return baseline(a,1,style)
    decide.params = params
    return 'rules',decide


def adapt():
    with open('data/matches/training.log','a',encoding='utf-8') as log:
        return subprocess.Popen([sys.executable,'-m','ai.training.train','--queue','--steps','2048'],
                                stdout=log,stderr=subprocess.STDOUT)


def practice_worker():
    with open('data/matches/practice.log','a',encoding='utf-8') as log:
        return subprocess.Popen([sys.executable,'-m','ai.training.hybrid','--queue'],
                                stdout=log,stderr=subprocess.STDOUT)


def main(initial=None,resume_queue=False):
    pg.init()
    audio = CombatAudio()
    screen = pg.display.set_mode((1280,720))
    pg.display.set_caption('Soul AI | Arena')
    clock = pg.time.Clock()
    view = View()
    pad = Gamepad()
    menu = PauseMenu(pad)
    home = Home()
    wheel_menu = WeaponWheel()
    arena = Arena() if initial=='duel' else None
    session = Session(False) if arena is not None else None
    practice = None
    queued = resume_queue
    partner = None
    if arena is not None:
        name, decide = opponent()
    frames = []
    finished = False
    pending = resume_queue
    movie_start = movie_pause = None
    worker = None
    while True:
        toggle = False
        clicked = False
        gear = 0
        deploy = False
        ultimate = False
        restart = False
        events = pg.event.get()
        if any(event.type==pg.QUIT for event in events):
            if session is not None:
                session.feedback.save()
            pad.close()
            pg.quit()
            return
        controls = pad.poll()
        if queued and (practice is None or practice.poll() is not None):
            if encounters.pending():
                practice = practice_worker()
            queued = False
        view.gamepad = pad.device is not None
        view.binds = pad.binds
        if pending and (worker is None or worker.poll() is not None):
            if next_job() is not None:
                worker = adapt()
            pending = False
        if arena is None:
            choice = None
            if not menu.handle(events,screen,view.canvas):
                choice = home.handle(events,screen,pad,controls)
            menu.home_requested = False
            home.draw(screen,view,menu)
            if choice:
                if choice in ('coop','boss','gojo','sukuna','shadows'):
                    arena = Dungeon(boss_only=choice=='boss',gojo_only=choice=='gojo',
                                    sukuna_only=choice=='sukuna',shadows_only=choice=='shadows')
                    partner = Partner()
                else:
                    arena,partner = Arena(),None
                    name,decide = opponent()
                frames,finished,view.until = [],False,0
                session = Session(arena.cooperative)
            clock.tick(FPS)
            continue
        mode = partner.tactic if partner else ('Híbrida' if name=='rules' else 'PPO')
        if not partner and worker and worker.poll() is None:
            mode += ' + entrenando'
        if not menu.capture and (any(e.type==pg.KEYDOWN and e.key==pg.K_m for e in events)
                                 or ('Back' in pad.pressed and (menu.active or 'Back' not in pad.binds.values()))):
            session.feedback.save()
            audio.stop_ritual()
            arena = None
            menu.active = False
            wheel_menu.active = False
            frames = []
            continue
        cinematic = arena.cooperative and arena.interlude is not None
        choosing = not cinematic and not finished and not menu.active and wheel_menu.handle(events,screen,pad,controls,arena)
        if not choosing and menu.handle(events,screen,view.canvas):
            if cinematic and movie_pause is None:
                movie_pause = pg.time.get_ticks()
            if cinematic and pg.mixer.get_init():
                pg.mixer.pause()
            if menu.home_requested:
                menu.home_requested = False
                audio.stop_ritual()
                session.feedback.save()
                arena = None
                frames = []
                continue
            view.draw(screen,arena,finished,mode,menu if menu.active else None)
            clock.tick(FPS)
            continue
        if cinematic and pg.mixer.get_init():
            pg.mixer.unpause()
        if cinematic and movie_pause is not None:
            if movie_start is not None:
                movie_start += pg.time.get_ticks()-movie_pause
            movie_pause = None
        for event in events:
            if event.type == pg.MOUSEBUTTONDOWN and not choosing:
                clicked |= event.button == 1
                toggle |= event.button == 3
            if event.type == pg.KEYDOWN:
                if event.key == pg.K_c:
                    deploy = True
                if event.key == pg.K_g:
                    ultimate = True
                if not choosing and not finished and pg.K_1<=event.key<=pg.K_6:
                    arena.select_weapon(0,event.key-pg.K_1)
                if event.key == pg.K_q and not choosing:
                    gear = 72
                if event.key == pg.K_e:
                    toggle = True
                if event.key == pg.K_r:
                    restart = True
        toggle |= controls.shield
        deploy |= controls.wall
        if not choosing and controls.gear==72:
            gear = 72
        if restart or controls.restart:
            audio.stop_ritual()
            wheel_menu.active = False
            session.feedback.save()
            arena.reset()
            session = Session(arena.cooperative)
            view.until = 0
            if not partner:
                name, decide = opponent()
            frames = []
            finished = False
        if not finished:
            k = pg.key.get_pressed()
            direction = [int(k[pg.K_d])-int(k[pg.K_a]),int(k[pg.K_s])-int(k[pg.K_w])]
            if not any(direction):
                direction = controls.direction
            firing = controls.fire or clicked or (not choosing and pg.mouse.get_pressed()[0]) or k[pg.K_SPACE]
            action = int(np.argmax(MOVES@direction))+9*int(firing)+18*toggle+gear
            action += DEPLOY*deploy
            if partner:
                arena.dash_requested = not choosing and (
                    any(e.type==pg.KEYDOWN and e.key in (pg.K_LSHIFT,pg.K_RSHIFT) for e in events)
                    or 'A' in pad.pressed)
                if (ultimate or controls.ultimate) and not choosing:
                    arena.ultimate.request[0] = True
                if arena.interlude is not None:
                    actions = [0,0]
                else:
                    base = session.partner_action(arena,partner)
                    actions = [action,session.action(arena,action,base)]
                resting = arena.rest
            else:
                obs = arena.observe(1)
                base = decide(arena,obs)
                actions = [action,session.action(arena,action,base)]
                frames.append(dict(player_obs=arena.observe(0).tolist(),
                                   ai_obs=obs.tolist(),actions=actions))
            if partner and arena.interlude is not None and arena.chapter==1:
                # Sound runs in real time even if a slow display misses frames.
                elapsed = pg.time.get_ticks()-movie_start
                frame = min(SUMMON,elapsed*FPS//1000)
                arena.tick = arena.interlude+frame
                done, timeout = arena.advance_chapter()
            else:
                done, timeout = arena.step(actions)
                audio.after_step(arena)
                if partner and arena.interlude is not None and arena.chapter==1:
                    movie_start = pg.time.get_ticks()
                    movie_pause = None
            if deploy:
                view.notice = ('Pared creada' if arena.deployed[0] else
                               'Sin espacio' if arena.charges[0] else 'Sin cargas')
                view.until = arena.tick+60
            finished = done or timeout
            session.observe(arena,finished)
            if finished or (partner and arena.rest and not resting):
                record = session.finish(arena)
                direct = arena.cooperative and arena.boss_only
                if direct and arena.gojo_only:
                    record['boss_name'] = 'gojo'
                if direct and arena.sukuna_only:
                    record['boss_name'] = 'sukuna'
                if direct and arena.shadows_only:
                    record['boss_name'] = 'shadows'
                encounters.store(record,boss=direct)
                if resume_queue and finished and not direct:
                    if practice is None or practice.poll() is not None:
                        practice = practice_worker()
                    else:
                        queued = True
                if partner and not direct:
                    partner.finish(arena)
                    if not finished:
                        session = Session(True)
            if not partner and finished:
                save_match(frames,arena.hp,name,getattr(decide,'params',None))
                if worker is None or worker.poll() is not None:
                    worker = adapt()
                else:
                    pending = True
        if finished or arena.hp[0]<=0 or (arena.cooperative and arena.interlude is not None):
            wheel_menu.active = False
        view.draw(screen,arena,finished,mode,wheel_menu if wheel_menu.active else None)
        clock.tick(FPS)


if __name__ == '__main__':
    main(resume_queue=True)
