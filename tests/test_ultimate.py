import unittest
import numpy as np

from ai.agents.partner import Partner
from ai.agents.pickups import pickup_move
from game.combat.ultimate import CAPACITY, DAMAGE
from game.combat.state import FPS
from game.engine.dungeon import Dungeon, Monster


class UltimateTests(unittest.TestCase):
    def setUp(self):
        self.a = a = Dungeon(9,boss_only=True)
        self.u = a.ultimate
        a.walls = []
        a.pos[:] = [[120,200],[120,240]]
        a.boss.pos[:] = [380,220]
        self.ally = Partner.simulation(a.wave)

    def test_collection_is_independent_and_full_bar_leaves_pickups(self):
        a,u = self.a,self.u
        a.step([0,0])
        self.assertEqual(len(u.orbs),2)
        u.orbs = [a.pos[0].copy() for _ in range(CAPACITY+1)]
        u.collect(a)
        self.assertEqual(u.charge,[CAPACITY,0])
        self.assertEqual(len(u.orbs),1)
        a.pos[1][:] = a.pos[0]
        u.collect(a)
        self.assertEqual(u.charge,[CAPACITY,1])
        self.assertFalse(u.orbs)
        a.reset(9)
        self.assertEqual(a.ultimate.charge,[0,0])

    def test_orb_interval_and_stock_limit(self):
        a,u = self.a,self.u
        for tick,count in [(1,2),(4*FPS+1,2),(5*FPS+1,4),(10*FPS+1,4)]:
            a.tick = tick
            u.step(a)
            self.assertEqual(len(u.orbs),count)
        u.charge[:] = [5,5]
        self.assertFalse(u.available(a,0))
        self.assertFalse(u.available(a,1))

    def test_two_hits_ignore_walls_and_do_not_repeat(self):
        a,u = self.a,self.u
        a.walls = [(230,220)]
        u.charge[:] = [CAPACITY,CAPACITY]
        u.request[0] = True
        a.step([0,self.ally.action(a)])
        self.assertEqual(u.fired,[0,1])
        self.assertEqual(u.charge,[0,0])
        for _ in range(30):
            a.step([0,0])
        self.assertEqual(a.boss.hp,10000-2*DAMAGE)
        self.assertEqual(a.boss.hp,7600)
        self.assertFalse(a.adaptation)

    def test_not_consumed_during_invulnerability_or_while_down(self):
        a,u = self.a,self.u
        u.charge[:] = [CAPACITY,CAPACITY]
        a.leap = (a.boss.pos.copy(),a.boss.pos.copy(),48)
        u.request[0] = True
        a.step([0,self.ally.action(a)])
        self.assertEqual(u.charge,[CAPACITY,CAPACITY])
        a.leap = None
        a.hp[0] = 0
        u.request[0] = True
        a.step([0,0])
        self.assertEqual(u.charge,[CAPACITY,CAPACITY])
        a = Dungeon(9,gojo_only=True)
        self.assertEqual(a.gojo.shield,500)
        a.ultimate.charge[:] = [CAPACITY,CAPACITY]
        a.ultimate.request[0] = True
        a.step([0,self.ally.action(a)])
        self.assertEqual(a.ultimate.charge,[CAPACITY,CAPACITY])

    def test_ally_picks_up_and_fires(self):
        a,u = self.a,self.u
        a.items.clear()
        u.orbs = [np.array([120.,300.])]
        u.charge[1] = CAPACITY-1
        self.assertEqual(pickup_move(a,1),3)
        a.tick = 2
        for _ in range(24):
            a.step([0,self.ally.action(a)])
            if u.fired:
                break
        self.assertEqual(u.fired,[1])

    def test_wave_piercing_and_carry_over(self):
        a = Dungeon(5)
        a.walls = []
        a.pending = 0
        a.monsters = [Monster(a.pos[0]+[x,0],60,0) for x in (90,130,170)]
        u = a.ultimate
        u.charge[:] = [CAPACITY,2]
        u.request[0] = True
        for _ in range(20):
            a.step([0,0])
        self.assertEqual(a.kills,3)
        self.assertEqual(u.charge,[0,2])
        a.next_wave()
        self.assertEqual(u.charge,[0,2])
