import unittest
import numpy as np
from ai.agents.baseline import baseline
from ai.agents.hybrid import move
from ai.agents.partner import Partner
from ai.agents.pickups import pickup_move, pursue
from game.engine.arena import Arena
from game.engine.dungeon import Dungeon
from game.combat.hazards import poison


class PickupTests(unittest.TestCase):
    def test_cross_map(self):
        for team in (True,False):
            a = Dungeon(2) if team else Arena(2)
            if team:
                ally = Partner.simulation(1)
                a.monsters.clear()
                a.pending = 0
                a.rest = 600
            a.pos[:] = [[100,70],[150,250]]
            a.walls = [(350,250),(510,250)]
            a.gear[1] = [1,0]
            a.items = [(np.array([720,250]),'damage')]
            for _ in range(320):
                base = ally.action(a) if team else baseline(a,1)
                a.step([0,move(a,1,base,3)])
                if not a.items:
                    break
            self.assertFalse(a.items,team)
            self.assertEqual(a.players[1].count('damage'),1)

    def test_priority_and_retarget(self):
        a = Dungeon(2)
        a.pos[:] = [[90,80],[100,200]]
        a.walls = []
        a.items = [(np.array([100,150]),'med'),(np.array([300,200]),'rate')]
        self.assertEqual(pickup_move(a,1),1)
        a.hp[1] = 25
        self.assertEqual(pickup_move(a,1),4)
        poison(a,a.items[0][0])
        self.assertEqual(pickup_move(a,1),1)
        a.items.pop()
        self.assertIsNone(pickup_move(a,1))

    def test_keep_dodge_and_other_controls(self):
        a = Arena(8)
        a.walls = []
        a.items = [(a.pos[1]-[300,0],'speed')]
        self.assertEqual(pursue(a,1,27),29)
        a.bullets.append((a.pos[1]-[45,0],np.array([8.,0.]),0,10))
        self.assertEqual(pursue(a,1,30),30)
