import unittest
import numpy as np
from ai.agents.baseline import baseline
from ai.environment.duel import DuelEnv
from game.combat.cover import DEPLOY
from game.engine.arena import Arena, PERIOD


class CoverTest(unittest.TestCase):
    def setUp(self):
        self.a = Arena(2)
        self.a.walls = []
        self.a.pos[:] = [[240,200],[480,200]]

    def test_damage_and_collision(self):
        a = self.a
        a.step([DEPLOY,0])
        self.assertEqual(a.charges,[2,3])
        self.assertFalse(a.visible())
        self.assertEqual(a.panels[0].hp,100)
        for _ in range(20):
            a.step([1,0])
        self.assertLessEqual(a.pos[0,0],256)
        for n in range(10):
            side = n%2
            v = np.array([12 if side==0 else -12,0])
            a.bullets.append((np.array([270,200])-v,v,side,10))
            a.step([0,0])
            if n<9:
                self.assertEqual(a.panels[0].hp,90-10*n)
        self.assertTrue(a.visible())
        self.assertEqual(a.hp.tolist(),[100,100])
        self.assertTrue(a.walkable([270,200]))

    def test_orientation_and_failures(self):
        a = self.a
        a.pos[1] = [240,350]
        a.walls = [(240,250)]
        self.assertFalse(a.deploy(0))
        self.assertEqual(a.charges[0],3)
        a.walls.clear()
        a.step([DEPLOY+18,0])
        self.assertTrue(a.players[0].active)
        self.assertEqual(a.panels[0].w,24)
        self.assertFalse(a.deploy(0))
        self.assertEqual(a.charges[0],2)
        a.charges[1] = 0
        self.assertFalse(a.deploy(1))
        a.reset()
        self.assertEqual(a.charges,[3,3])
        self.assertFalse(a.panels)

    def test_supply_and_privacy(self):
        a = self.a
        for n in range(1,6):
            a.tick = PERIOD*n-1
            a.step([0,0])
        self.assertEqual(len(a.packs),5)
        self.assertEqual(len(a.items),5)
        self.assertTrue(DuelEnv().observation_space.contains(a.observe(0)))
        a.pos[1] = a.packs[0]
        a.step([0,0])
        self.assertEqual(a.charges[1],4)
        obs = a.observe(0)
        a.charges[1] = 0
        np.testing.assert_array_equal(obs,a.observe(0))

    def test_bot_without_shield(self):
        a = self.a
        a.players[1].energy = 0
        a.players[1].recovery = 200
        a.bullets.append((np.array([420,200]),np.array([8,0]),0,10))
        a.step([0,baseline(a,1)])
        self.assertEqual(a.charges,[3,2])
        self.assertFalse(a.visible())
