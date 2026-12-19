"""Local combat sounds. The simulation never needs an audio device."""
from pathlib import Path

import numpy as np
import pygame as pg
from game.combat.arsenal import SWORD
from game.combat.hazards import WHEEL_FLASH
from game.combat.gojo import CASTS
from game.combat.state import FPS
from game.combat.shadows import VOICE


def combat_sounds(rate,channels):
    rng = np.random.default_rng(71)
    def sound(duration,start,end,noise,volume,decay=5):
        t = np.arange(round(duration*rate))/rate
        # Exponential pitch glide with a short attack and a click-free release.
        k = np.log(end/start)/duration
        phase = 2*np.pi*start*np.expm1(k*t)/k
        wave = np.sin(phase)+.24*np.sin(2.01*phase)
        air = np.convolve(rng.standard_normal(len(t)),np.ones(9)/3,'same')
        env = np.exp(-decay*t/duration)*np.minimum(1,t*800)*np.clip((duration-t)*90,0,1)
        samples = ((wave+noise*air)*env*volume*28000).clip(-32767,32767).astype(np.int16)
        if channels>1:
            samples = np.repeat(samples[:,None],channels,axis=1)
        return pg.sndarray.make_sound(samples)

    return {
        'thunder': sound(1.35,245,27,1.24,.38,4),
        'beast': sound(.72,162,42,.38,.36,2),
        'blue': sound(1.2,590,78,.11,.22,1.5),
        'red': sound(.42,270,34,.55,.32),
        'purple': sound(.9,470,41,.46,.33,2),
        'void': sound(.92,112,55,.05,.28,1.2),
        'infinity': sound(.6,650,1230,.03,.13,3),
        'blink': sound(.18,1100,150,.26,.18),
        'dive': sound(.42,175,30,.74,.37,4),
        'barrage': sound(.36,420,64,.54,.25,2),
        'reversal': sound(.62,580,32,.55,.31,3),
        'awakening': sound(1.1,43,250,.42,.28,1.8),
        'shrine': sound(2.2,128,36,.23,.34,1.1),
        'furnace': sound(1.2,168,34,.85,.36,3),
        'slash': sound(.26,1560,103,.58,.19),
        'bolt': sound(.56,980,55,1.1,.28),
        'world': sound(.75,1440,39,.37,.32,2),
        'heal': sound(.5,295,880,.02,.16,2),
        'punch': sound(.14,145,35,.6,.32),
        'fusion': sound(CASTS['purple'][0]/FPS,78,670,.07,.13,.3),
        0: sound(.15,880,145,.06,.22),
        1: sound(.075,1450,370,.12,.13),
        2: sound(.22,510,88,.52,.22),
        3: sound(.32,325,47,.23,.30),
        4: sound(.17,1190,295,.04,.18),
        SWORD: sound(.21,2800,500,2.3,.085),
        'jump': sound(.42,95,980,.55,.24,2),
        'land': sound(.72,151,32,.42,.37),
    }


class CombatAudio:
    def __init__(self):
        mixer = pg.mixer.get_init()
        self.sounds = {}
        if mixer:
            rate,fmt,channels = mixer
            if fmt==-16:
                self.sounds = combat_sounds(rate,channels)
            self.sounds['wheel'] = wheel_sound()
            self.sounds['ritual'] = pg.mixer.Sound(str(VOICE))
            pg.mixer.set_num_channels(16)
            pg.mixer.set_reserved(3)

    def stop_ritual(self):
        if 'ritual' in self.sounds:
            self.sounds['ritual'].stop()

    def play(self,key,player=None):
        sound = self.sounds.get(key)
        if sound is None:
            return
        if player is None:
            pg.mixer.Channel(2 if key=='ritual' else 0 if key=='wheel' else 1).play(sound)
        else:
            channel = sound.play()
            if channel is not None:
                channel.set_volume(1 if player==0 else .65)

    def after_step(self,arena):
        if arena.cooperative and arena.interlude is not None:
            age = arena.tick-arena.interlude
            if arena.chapter==1:
                if age==0:
                    if self.sounds:
                        pg.mixer.stop()
                    self.play('ritual')
            elif age==0:
                self.play('awakening')
            return
        for player,key in enumerate(arena.fired):
            if key is not None:
                self.play(key,player)
        if arena.cooperative:
            shadow = arena.shadows
            if shadow and shadow.skill:
                if shadow.start==arena.tick:
                    self.play('blink')
                elif shadow.flare==arena.tick:
                    self.play({'nue':'thunder','dogs':'beast','ox':'beast','deer':'heal',
                               'kick':'dive','combo':'punch','pierce':'bolt'}.get(shadow.skill,'slash'))
            s = arena.sukuna
            if s and arena.boss and s.skill:
                if s.awakening and arena.tick==s.start+92:
                    self.play('awakening')
                elif s.skill=='shrine' and arena.tick==s.start:
                    self.play('shrine')
                elif s.flare==arena.tick:
                    self.play(s.skill if s.skill in ('bolt','world','furnace') else
                              'dive' if s.skill in ('rush','flash','quake') else 'slash')
            for i in arena.ultimate.fired:
                self.play('purple',i)
            g = arena.gojo
            if g and arena.boss and arena.tick==g.restored_at:
                self.play('infinity')
            if g and arena.boss and g.skill:
                if g.skill=='dive' and arena.tick==g.start:
                    self.play('blink')
                if g.skill=='purple' and arena.tick==g.start:
                    self.play('fusion')
                if arena.tick==g.release:
                    self.play(g.skill)
            if arena.wheel_flash==arena.tick+WHEEL_FLASH:
                self.play('wheel')
            if arena.jump_event:
                self.play(arena.jump_event)


WHEEL_FILE = Path(__file__).resolve().parents[1]/'assets'/'sounds'/'wheel.wav'


def wheel_sound():
    mixer = pg.mixer.get_init()
    if not mixer:
        return None
    for path in (WHEEL_FILE, WHEEL_FILE.with_suffix('.mp3')):
        if not path.is_file():
            continue
        try:
            return pg.mixer.Sound(str(path))
        except (pg.error, OSError):
            pass
    rate, fmt, channels = mixer
    if fmt != -16:
        return None
    t = np.arange(int(rate*2.2))/rate
    rng = np.random.default_rng(12)
    signal = np.zeros_like(t)
    # Three accelerating ratchet clicks, followed by a heavy resonant strike.
    for start in (0, .064, .108, .14):
        u = np.maximum(0, t-start)
        signal += (u>0)*np.exp(-u*125)*rng.normal(0,.24,len(t))
    u = np.maximum(0, t-.14)
    for hz, weight, decay in ((89,.65,12),(352,.45,2.9),(623,.75,2.2),
                              (626,.4,2.5),(1480,.32,4),(2317,.22,6),(4010,.15,9)):
        signal += weight*np.sin(2*np.pi*hz*u)*np.exp(-decay*u)
    signal *= np.minimum(1,(2.2-t)*10)
    pcm = (signal*(23000/np.max(np.abs(signal)))).astype(np.int16)
    if channels>1:
        pcm = np.repeat(pcm[:,None],channels,axis=1)
    return pg.sndarray.make_sound(pcm)
