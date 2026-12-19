import os
import unittest
from unittest.mock import patch
import tempfile
from pathlib import Path
import numpy as np
import pygame as pg
from game.engine.dungeon import Dungeon, DROP_PERIOD, FPS
from game.combat.sukuna import INTRO, HP, MOVES
from game.rendering.view import View
from game.rendering.sukuna_atlas import FRAMES
from ai.agents.partner import Partner
from ai.agents.hybrid import Session


class SukunaTest(unittest.TestCase):
    def setUp(self):
        a = self.a = Dungeon(6,sukuna_only=True)
        a.walls = []
        a.pos[:] = [[300,250],[600,300]]
        a.boss.pos[:] = [500,250]
        self.s = a.sukuna

    def test_extra_supplies(self):
        for roll,extra in ((.142,True),(.143,False)):
            a = Dungeon(6,sukuna_only=True)
            a.tick = DROP_PERIOD*2//3-1
            count = len(a.items)
            with patch.object(a.rng,'random',return_value=roll):
                a.step([0,0])
            self.assertEqual(len(a.items),count+1+extra)
            if extra:
                self.assertIn(a.items[-1][1],('med','charge'))

    def test_dash_cooldown_for_both_heroes(self):
        a = self.a
        for i in (0,1):
            a.dash(i,np.array([1,0]))
            self.assertEqual(a.dash_ready[i]-a.tick,1.5*FPS)
        self.assertEqual(Dungeon(6,gojo_only=True).dash_cooldown,3*FPS)

    def test_awakening_reset_and_victory(self):
        a = self.a
        a.strike(a.boss,HP)
        self.assertEqual(a.boss.hp,HP)
        a.ultimate.charge[0] = 6
        self.assertFalse(a.ultimate.available(a,0))
        for _ in range(INTRO):
            a.step([0,0])
        self.assertTrue(a.ultimate.available(a,0))
        a.strike(a.boss,HP)
        self.assertTrue(a.step([0,0])[0])
        self.assertFalse(a.zones)
        a.reset(9)
        self.assertTrue(a.sukuna.awakening)
        self.assertEqual(a.boss.hp,HP)

    def test_dash_dodges_and_three_hits(self):
        a = self.a
        self.s.cast(a,a.boss,'rush',0)
        for _ in range(35):
            a.step([2,0])
        self.assertEqual(a.hp[0],100)
        np.testing.assert_array_equal(a.boss.pos,[300,250])
        self.s.cast(a,a.boss,'flurry',0)
        for _ in range(66):
            a.step([0,0])
        self.assertEqual(a.hp[0],49)

    def test_cover_and_world_slash(self):
        a = self.a
        a.walls = [(400,250)]
        for skill,hp in [('split',100),('world',57)]:
            self.s.cast(a,a.boss,skill,0)
            a.tick = self.s.release-1
            a.step([0,0])
            self.assertEqual(a.hp[0],hp)
            self.assertEqual(a.hp[1],100)

    def test_shrine_and_phase_three(self):
        a = self.a
        self.s.cast(a,a.boss,'shrine',0)
        self.assertAlmostEqual(self.s.marks[0].radius,247.8)
        self.assertTrue(self.s.marks[0].contains(a.pos[0]+[247,0]))
        self.assertFalse(self.s.marks[0].contains(a.pos[0]+[248,0]))
        for _ in range(self.s.end):
            a.step([0,0])
        self.assertEqual(list(a.hp),[28,100])
        a.boss.hp = 4200
        a.step([0,0])
        self.assertEqual(a.phase,3)
        ally = Partner.simulation(a.wave)
        self.assertIsInstance(ally.action(a),int)

    def test_fan_hits_once_at_point_blank_range(self):
        a = self.a
        a.boss.hp = 4000
        a.phase = 3
        a.pos[1][:] = a.boss.pos
        self.s.cast(a,a.boss,'bolt',0)
        a.tick = self.s.release-1
        a.step([0,0])
        self.assertEqual(len(a.bullets),11)
        a.step([0,0])
        self.assertEqual(a.hp[1],84)

    def test_learning(self):
        a = self.a
        with tempfile.TemporaryDirectory() as tmp, patch('ai.memory.encounters.DB',Path(tmp)/'learn.db'):
            ally = Partner.simulation(a.wave)
            session = Session(True)
            for _ in range(190):
                base = session.partner_action(a,ally)
                a.step([0,session.action(a,0,base)])
                session.observe(a,False)
            record = session.finish(a)
            self.assertTrue(all(row[1].startswith('sukuna:') for row in record['boss_choices']))

    def test_render_and_real_rotation(self):
        a = self.a
        with patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'):
            pg.init()
            self.addCleanup(pg.quit)
            screen = pg.display.set_mode((882,496))
            v = View()
            for name,frames in FRAMES.items():
                for i in range(len(frames)):
                    self.assertTrue(v.sukuna_art.sprite(name,i).get_bounding_rect().width,(name,i))
            seen = set()
            ally = Partner.simulation(a.wave)
            for t in range(3300):
                a.hp[:] = 100
                if t in (1010,2150):
                    a.boss.hp -= 4700
                a.step([0,ally.action(a)])
                if self.s.skill:
                    seen.add(self.s.skill)
                if t%11==0 or self.s.release==a.tick:
                    v.draw(screen,a,False,'Aliada')
            self.assertEqual(seen,set(MOVES)|{'awakening'})
