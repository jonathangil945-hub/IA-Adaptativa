import unittest
from types import SimpleNamespace
import pygame as pg
from game.gamepad import PadInput
from game.rendering.weapon_wheel import WeaponWheel
from ai.agents.baseline import baseline
from ai.environment.duel import DuelEnv
from game.engine.arena import Arena


class ArsenalTest(unittest.TestCase):
    def test_wheel_inputs(self):
        pg.font.init()
        a = Arena(2)
        a.cool[0] = 11
        wheel = WeaponWheel()
        screen = pg.Surface((1280,720))
        def handle(events=(),buttons=(),**controls):
            return wheel.handle(events,screen,SimpleNamespace(pressed=buttons),PadInput(**controls),a)
        def key(k):
            return pg.event.Event(pg.KEYDOWN,key=k)
        handle([key(pg.K_f)])
        handle([key(pg.K_6)])
        self.assertEqual(a.gear[0],[5,0])
        self.assertFalse(handle(aim=(10000,0)))
        handle(direction=(30000,0),aim=(0,30000))
        handle(aim=(12000,0))
        self.assertEqual(a.gear[0],[5,0])
        handle()
        self.assertEqual(a.gear[0],[3,5])
        handle(aim=(0,-30000))
        handle(buttons=('B',),aim=(0,-30000))
        self.assertFalse(handle(aim=(0,-30000)))
        handle()
        self.assertEqual(a.gear[0],[3,5])
        handle(gear=36)
        handle([key(pg.K_LEFT),key(pg.K_ESCAPE)])
        self.assertEqual(a.gear[0],[3,5])
        handle(gear=36)
        handle([pg.event.Event(pg.MOUSEBUTTONDOWN,pos=(640,150),button=1)])
        self.assertEqual(a.gear[0],[0,3])
        self.assertEqual((a.tick,a.cool[0]),(0,11))
        self.assertFalse(wheel.active)

    def test_loadout(self):
        a = Arena(2)
        for index, expected in enumerate(([1,0],[2,1],[3,2],[4,3])):
            a.step([0,0])
            self.assertNotEqual(a.gear[0],expected)
            a.step([36,0])
            self.assertEqual(a.gear[0],expected)
            self.assertFalse(a.players[0].active)
        a.step([72,0])
        self.assertEqual(a.gear[0],[3,4])
        a.step([36,0])
        self.assertEqual(a.gear[0],[4,3])
        a.reset()
        self.assertEqual(a.gear[0],[0,None])

    def test_patterns(self):
        env = DuelEnv()
        for k,(count,delay) in enumerate([(1,12),(1,5),(5,22),(1,30),(2,14)]):
            env.reset(seed=k)
            a = env.arena
            a.gear[1] = [k,0]
            a.step([0,27])
            self.assertTrue(env.observation_space.contains(a.observe(1)))
            self.assertEqual(len(a.bullets),count)
            self.assertEqual(a.cool[1],delay)
            a.step([0,81])
            self.assertTrue(a.players[1].active)
            self.assertEqual(a.cool[1],delay-1)
            a.players[1].collect('triple')
            a.gear[1][0] = k
            a.bullets.clear()
            a.fire(1)
            self.assertEqual(len(a.bullets),count+2)

    def test_menu_and_bot(self):
        for seed in range(20):
            a = Arena(seed)
            self.assertFalse(hasattr(a,'stands'))
            for _ in range(70):
                a.step([0,baseline(a,1)])
                if a.gear[1][0]:
                    break
            self.assertNotEqual(a.gear[1][0],0)
