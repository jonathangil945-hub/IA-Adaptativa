import unittest
import numpy as np
from game.engine.arena import Arena, OBS_SIZE, PERIOD
from game.combat.state import RECOVERY, DURATION
from game.physics.map import free, WIDTH, HEIGHT


class ArenaTest(unittest.TestCase):
    def test_reset(self):
        a = Arena(3)
        self.assertEqual(a.observe(0).shape,(OBS_SIZE,))
        self.assertEqual(a.hp.tolist(),[100,100])
        self.assertEqual(a.walls,Arena(3).walls)
        self.assertNotEqual(a.walls,Arena(4).walls)
        a.step([1,2])
        self.assertEqual(a.pos[:,0].tolist(),[102.5,WIDTH-102.5])

    def test_map(self):
        for seed in range(30):
            a = Arena(seed)
            cells = {(x,y) for x in range(20,WIDTH,10) for y in range(30,HEIGHT,10)
                     if free(x,y,a.walls)}
            todo = [(100,180)]
            while todo:
                x,y = todo.pop()
                if (x,y) in cells:
                    cells.remove((x,y))
                    todo.extend([(x+10,y),(x-10,y),(x,y+10),(x,y-10)])
            self.assertFalse(cells)

    def test_cover(self):
        a = Arena()
        a.walls = [(180,HEIGHT/2)]
        self.assertFalse(a.visible())
        for _ in range(100):
            a.step([10,0])
        self.assertLessEqual(a.pos[0,0],150)
        self.assertEqual(a.hp[1],100)
        self.assertFalse(a.bullets)

    def test_shield(self):
        a = Arena()
        a.pos[1] = [130,HEIGHT/2]
        a.step([28,9])
        self.assertTrue(a.players[0].active)
        self.assertGreater(a.pos[0,0],100)
        self.assertEqual(len(a.bullets),2)
        a.step([0,0])
        f = a.players[0]
        self.assertEqual(f.energy,40)
        self.assertLess(a.hp[1],100)
        f.update(True)
        self.assertEqual(f.absorb(10),10)
        self.assertEqual(f.energy,40)
        f.update(True)
        self.assertEqual(f.absorb(45),5)
        for _ in range(RECOVERY-1):
            f.update(True)
        self.assertFalse(f.active)
        f.update(False)
        self.assertEqual(f.energy,50)

    def test_items(self):
        a = Arena()
        a.tick = PERIOD-1
        a.step([0,0])
        self.assertEqual(len(a.items),1)
        a.hp[0] = 10
        f = a.players[0]
        f.energy = 0
        a.items = [(a.pos[0].copy(),k) for k in ('med','charge','regen','speed','speed','triple','damage','rate')]
        a.step([9,0])
        self.assertEqual((a.hp[0],f.energy,len(a.bullets),a.cool[0]),(40,50,3,6))
        self.assertEqual(a.bullets[0][3],15)
        a.step([1,0])
        self.assertEqual(a.pos[0,0],105)
        for _ in range(DURATION-1):
            a.step([0,0])
        self.assertEqual(a.hp[0],65)
        self.assertFalse(f.effects)

    def test_private(self):
        a = Arena()
        obs = a.observe(1)
        a.players[0].energy = 17
        a.cool[0] = 6
        np.testing.assert_array_equal(obs,a.observe(1))
