import os
import unittest
from unittest.mock import patch, Mock

import pygame as pg
from ai.agents.partner import Partner
from game.audio import CombatAudio
from game.combat.shadows import ARTS, SUMMON, RETURN
from game.combat.sukuna import INTRO
from game.engine.dungeon import Dungeon
from game.rendering.view import View
from game.rendering.home import Home
from game.rendering.shadows import FRAMES


class ShadowTest(unittest.TestCase):
    def test_invocation_pause_and_resume(self):
        import main
        a = self.a
        a.bullets.append((a.boss.pos.copy(),a.pos[0]*0,1,50000,1))
        now = 0
        def events():
            nonlocal now
            yield [pg.event.Event(pg.KEYDOWN,key=pg.K_LEFT),pg.event.Event(pg.KEYDOWN,key=pg.K_RETURN)]
            yield []
            self.assertAlmostEqual(pg.mixer.Channel(2).get_sound().get_length(),17.531,places=2)
            now = 3000
            yield []
            self.assertEqual(a.tick-a.interlude,180)
            yield [pg.event.Event(pg.KEYDOWN,key=pg.K_ESCAPE)]
            now += 4500
            yield [pg.event.Event(pg.KEYDOWN,key=pg.K_ESCAPE)]
            yield []
            self.assertEqual(a.tick-a.interlude,180)
            now = 4500+17530
            yield []
            self.assertEqual(a.chapter,1)
            now += 10
            yield []
            self.assertEqual(a.chapter,2)
            yield [pg.event.Event(pg.QUIT)]
        with (patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'),
              patch.object(main,'Dungeon',return_value=a),
              patch.object(main,'Session') as session,
              patch.object(pg.time,'get_ticks',side_effect=lambda:now),
              patch.object(pg.event,'get',side_effect=events())):
            session.return_value.action.return_value = 0
            main.main()

    def setUp(self):
        self.a = Dungeon(6,shadows_only=True)

    def test_three_chapters(self):
        a = self.a
        for chapter,duration in ((1,SUMMON),(2,RETURN)):
            self.assertEqual(a.chapter,chapter)
            a.hp[:] = [0,38]
            a.bullets.append((a.boss.pos.copy(),a.pos[0]*0,1,50000,1))
            self.assertEqual(a.step([0,0]),(False,False))
            self.assertIsNone(a.boss)
            for _ in range(duration):
                self.assertEqual(a.step([9,9]),(False,False))
            self.assertEqual(a.hp.tolist(),[50,50])
            self.assertEqual(len(a.monsters),1)
            self.assertIsNone(a.shadows)
            if chapter==1:
                self.assertIsNone(a.sukuna)
                a.strike(a.boss,350,0)
                self.assertEqual(a.immune,[0])
        self.assertTrue(a.sukuna.awakening)
        self.assertFalse(a.immune)
        for _ in range(INTRO):
            a.step([0,0])
        a.strike(a.boss,50000)
        self.assertEqual(a.step([0,0]),(True,False))
        a.reset()
        self.assertEqual(a.chapter,1)
        self.assertIsNotNone(a.shadows)

    def test_enraged_slice(self):
        a = self.a
        a.boss.hp = 4500
        a.shadows.ready = 1
        a.step([0,0])
        self.assertEqual(a.phase,2)
        self.assertEqual(len(a.shadows.marks[0].axes),2)
        self.assertEqual(a.shadows.release-a.tick,27)
        a.shadows.cast(a,a.boss,'deer',0)
        self.assertEqual(a.shadows.release-a.tick,65)

    def test_lightning_and_heal(self):
        a = self.a
        a.pos[0] = a.pos[1]
        a.shadows.cast(a,a.boss,'nue',0)
        for _ in range(49):
            a.step([0,0])
        self.assertEqual(a.hp.tolist(),[72,72])
        a.shadows.cast(a,a.boss,'deer',0)
        a.strike(a.boss,250)
        before = a.boss.hp
        for _ in range(66):
            a.step([0,0])
        self.assertEqual(a.boss.hp,before)

    def test_visuals_audio_and_rotation(self):
        with patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'):
            pg.init()
            self.addCleanup(pg.quit)
            screen = pg.display.set_mode((882,496))
            v = View()
            audio = CombatAudio()
            home = Home()
            home.index = 5
            home.draw(screen,v,Mock(active=False))
            for name,frames in FRAMES.items():
                for i in range(len(frames)):
                    self.assertTrue(v.shadows_art.sprite(name,i).get_bounding_rect().width,(name,i))
            a = self.a
            ally = Partner.simulation(a.wave)
            seen = set()
            for t in range(1150):
                a.hp[:] = 100
                a.step([0,ally.action(a)%9])
                audio.after_step(a)
                if a.shadows.skill:
                    seen.add(a.shadows.skill)
                if t%5==0:
                    v.draw(screen,a,False,'Aliada')
            self.assertEqual(seen,set(ARTS))
            for duration in (SUMMON,RETURN):
                a.strike(a.boss,50000)
                for t in range(duration):
                    audio.after_step(a)
                    if duration==SUMMON or t%7==0:
                        v.draw(screen,a,False,'Aliada')
                    a.step([0,0])
            v.draw(screen,a,False,'Aliada')

