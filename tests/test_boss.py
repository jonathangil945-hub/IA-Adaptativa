import math
import os
import unittest
from unittest.mock import patch
import pygame as pg
from game.engine.arena import Arena, WIDTH, HEIGHT
from game.engine.dungeon import Dungeon, Monster, HOSTILE
from game.combat.arsenal import SWORD
from game.combat.hazards import poison, blast
from game.rendering.view import View
from ai.environment.duel import DuelEnv
from ai.agents.partner import Partner


class BossTests(unittest.TestCase):
    def test_extra_fire_and_poison(self):
        from game.combat.hazards import FireRing
        for mode in ('gojo_only','sukuna_only'):
            a = Dungeon(7,**{mode:True})
            a.walls = []
            if a.sukuna:
                a.sukuna.skill = None
                a.sukuna.ready = 999
            a.next_fire_ring = a.next_poison = 1
            a.pos[0][:] = a.boss.pos
            a.step([0,0])
            self.assertEqual(len(a.bullets),24)
            self.assertIsInstance(a.bullets[0][-1],FireRing)
            self.assertEqual([z.starts for z in a.zones],[31,31])
            a.step([0,0])
            self.assertEqual(a.hp[0],80)
            a.boss.hp = 4900
            a.next_fire_ring = 3
            a.step([0,0])
            self.assertEqual(len(a.bullets),32)

    def test_adaptation_no_longer_targets_players(self):
        a = Dungeon(5,boss_only=True)
        a.walls = []
        a.boss.pos[:] = (360,240)
        a.pos[:] = [[200,240],[620,240]]
        a.strike(a.boss,500,0)
        self.assertEqual(a.immune,[0])
        self.assertFalse(a.zones)
        for _ in range(54):
            a.step([0,0])
        self.assertEqual(list(a.hp),[100,100])

    def test_domain_escape_requires_fast_reaction_from_center(self):
        for mode,windup,damage in [('gojo_only',71,14),('sukuna_only',84,12)]:
            for wait in (4,5):
                with self.subTest(mode=mode,wait=wait):
                    a = Dungeon(9,**{mode:True})
                    a.walls = []
                    a.items.clear()
                    a.pos[0][:] = a.boss.pos[:] = [350,240]
                    if a.gojo:
                        a.gojo.cast(a,a.boss,'void',a.pos[0])
                    else:
                        a.sukuna.cast(a,a.boss,'shrine',0)
                    for tick in range(windup):
                        a.step([int(tick>=wait),0])
                    self.assertEqual(a.hp[0],100 if wait==4 else 100-damage)

    def test_both_heroes_move_faster_only_during_boss(self):
        for direct in (False,True):
            a = Dungeon(9,boss_only=direct)
            if not direct:
                self.assertEqual([a.speed(i) for i in range(2)],[2.5,2.5])
                a.summon_boss()
            self.assertEqual([a.speed(i) for i in range(2)],[3.125,3.125])
            a.players[1].collect('speed')
            self.assertEqual(a.speed(1),3.125*1.5)
            a.strike(a.boss,a.boss.hp,0)
            self.assertEqual([a.speed(i) for i in range(2)],[2.5,3.75])

    def test_boss_preserves_dodge_and_line_of_fire(self):
        from ai.agents.hybrid import move
        a = Dungeon(9,boss_only=True)
        ally = Partner.simulation(a.wave)
        a.players[1].energy = 0
        a.charges[1] = 1
        a.boss.pos[:] = a.pos[1]+[0,70]
        a.bullets.append((a.pos[1]+[0,20],a.pos[1]*0+[0,-1.45],HOSTILE,32))
        action = ally.action(a)
        self.assertLess(action,108)
        self.assertEqual(move(a,1,action,3),action)
        self.assertEqual(move(a,1,9,3),9)

    def test_partner_revives_in_clear_window(self):
        a = Dungeon(9,boss_only=True)
        ally = Partner.simulation(a.wave)
        a.hp[0] = 0
        a.pos[1][:] = a.pos[0]+[0,20]
        a.boss.cooldown = 500
        for _ in range(120):
            a.step([0,ally.action(a)])
        self.assertEqual(a.rescues[1],1)

    def test_partner_risks_poison_but_waits_out_blast(self):
        a = Dungeon(9,boss_only=True)
        ally = Partner.simulation(a.wave)
        a.hp[0] = 0
        poison(a,a.pos[0])
        ally.action(a)
        self.assertTrue(a.rescue_allowed)
        blast(a,a.pos[0])
        ally.action(a)
        self.assertFalse(a.rescue_allowed)

    def test_direct_practice(self):
        a = Dungeon(9,boss_only=True)
        for seed in range(10):
            self.assertEqual(a.monsters,[a.boss])
            self.assertEqual((a.pending,a.wave,a.boss.hp),(0,10,10000))
            self.assertEqual(a.step([0,0]),(False,False))
            a.strike(a.boss,500,0)
            self.assertGreater(a.wheel_flash,a.tick)
            a.strike(a.boss,10000,1)
            self.assertEqual(a.step([0,0]),(True,False))
            a.reset(seed)
            self.assertFalse(a.immune)
        a.hp[:] = 0
        self.assertEqual(a.step([0,0]),(True,False))

    def setUp(self):
        self.a = Dungeon(18)
        self.a.walls = []
        self.a.monsters.clear()
        self.a.pending = 0

    def test_map_and_sword(self):
        self.assertAlmostEqual(WIDTH*HEIGHT/(720*405),1.5,places=3)
        env = DuelEnv()
        for seed in range(25):
            a = Arena(seed)
            a.select_weapon(0,SWORD)
            self.assertTrue(a.walkable(a.pos[0]))
            a.step([0,0])
            self.assertEqual(a.gear[0],[SWORD,0])
            self.assertTrue(env.observation_space.contains(a.observe(0)))
        a.walls.clear()
        a.pos[1] = a.pos[0]+[40,0]
        a.step([9,18])
        self.assertEqual(a.players[1].energy,8)
        self.assertFalse(a.bullets)

    def test_slash(self):
        a = self.a
        a.gear[0][0] = SWORD
        a.pos[0] = [250,250]
        a.walls = [(280,250)]
        a.monsters = [Monster(a.pos[0]+d,80,0) for d in
                      ([-40,0],[0,-40],[60,0],[0,80])]
        for _ in range(27):
            a.step([9,0])
        self.assertEqual([m.hp for m in a.monsters],[38,38,80,80])
        self.assertEqual(a.hp[1],100)
        a.step([9,0])
        self.assertEqual(a.kills,2)

    def test_sword_push(self):
        a = self.a
        a.pos[1] = [300,200]
        a.gear[1][0] = SWORD
        for kind,ranged in [('normal',False),('poison',False),('blast',False),
                            ('normal',True),('boss',False)]:
            m = Monster(a.pos[1]+[24,32],100,0,ranged=ranged,kind=kind)
            a.monsters = [m]
            a.fire(1)
            self.assertEqual(m.hp,58)
            if kind=='boss':
                self.assertIsNone(m.push)
                self.assertEqual(math.dist(a.pos[1],m.pos),40)
            else:
                for _ in range(6):
                    a.chase(m)
                self.assertAlmostEqual(math.dist(a.pos[1],m.pos),58)
                self.assertIsNone(m.push)

    def test_sword_push_stops_at_wall(self):
        a = self.a
        a.pos[0] = [200,200]
        a.walls = [(280,200)]
        m = Monster(a.pos[0]+[45,0],100,0)
        a.monsters = [m]
        a.slash(0,42,64)
        for _ in range(6):
            a.chase(m)
        self.assertEqual(m.pos[0],250)
        self.assertTrue(a.walkable(m.pos))

    def test_poison_expires_and_does_not_stack(self):
        a = self.a
        m = Monster(a.pos[0].copy(),1,0,kind='poison')
        a.monsters.append(m)
        a.strike(m,1)
        a.items.clear()
        poison(a,a.pos[0])
        a.step([0,0])
        self.assertEqual(a.hp[0],96)
        for _ in range(239):
            a.step([0,0])
        self.assertFalse(a.zones)
        self.assertEqual(a.hp[0],68)

    def test_blast_warning(self):
        a = self.a
        a.monsters.append(Monster(a.pos[0]+[5,0],80,0,kind='blast'))
        a.step([0,0])
        self.assertFalse(a.monsters)
        self.assertEqual(a.zones[0].kind,'blast')
        for _ in range(41):
            a.step([0,1])
        self.assertEqual(a.hp[0],100)
        a.step([0,0])
        self.assertEqual(a.hp.tolist(),[76,100])

    def test_boss_phases_and_reward(self):
        a = self.a
        a.wave = 10
        a.step([0,0])
        m = a.boss
        self.assertEqual(m.hp,10_000)
        self.assertFalse(a.rest)
        m.cooldown = 1
        a.step([0,0])
        self.assertEqual(len(a.bullets),24)
        self.assertTrue(all(math.hypot(*v)<2 and owner==HOSTILE and dmg==32
                            for _,v,owner,dmg in a.bullets))
        a.strike(m,4999)
        a.step([0,0])
        self.assertEqual(a.phase,1)
        a.strike(m,1)
        a.step([0,0])
        self.assertEqual(a.phase,2)
        self.assertEqual(len(a.zones),2)
        self.assertTrue(all(z.starts-a.tick==60 for z in a.zones))
        a.strike(m,5000)
        a.step([0,0])
        self.assertFalse(a.zones or a.bullets)
        self.assertEqual(sum(a.bonuses.values()),1)
        a.rest = 1
        a.step([0,0])
        self.assertEqual(a.wave,11)
        self.assertEqual(a.bonuses[a.last_bonus],1)
        a.reset()
        self.assertEqual(sum(a.bonuses.values()),0)

    def test_faster_adaptation_and_volley_during_cut(self):
        a = self.a
        a.summon_boss()
        m = a.boss
        a.hit(m.pos,0,349,0)
        self.assertFalse(a.immune)
        a.hit(m.pos,1,1,0)
        self.assertEqual(a.immune,[0])
        m.pos[:] = [300,200]
        a.pos[:] = [[500,200],[510,245]]
        a.next_cut = 0
        m.cooldown = 2
        a.step([0,0])
        a.step([0,0])
        self.assertIsNotNone(a.cut_warning)
        self.assertEqual(m.cooldown,66)
        self.assertEqual(len(a.bullets),24)
        self.assertAlmostEqual(math.hypot(*a.bullets[0][1]),1.9)

    def test_wheel(self):
        a = self.a
        a.summon_boss()
        m = a.boss
        a.hit(m.pos,0,500)
        a.hit(m.pos,1,100)
        self.assertEqual(m.hp,9600)
        self.assertGreater(a.wheel_flash,a.tick)
        a.pos[0] = m.pos+[30,0]
        a.slash(0,500,64)
        self.assertEqual(m.hp,9200)
        a.hit(m.pos,1,500,1)
        self.assertEqual(a.immune,[0,SWORD,1])
        before = m.hp
        a.tick += 3600
        a.hit(m.pos,1,500)
        self.assertEqual(m.hp,before)
        a.hit(m.pos,0,500,2)
        self.assertEqual(a.immune,[SWORD,1,2])
        a.hit(m.pos,1,100)
        self.assertEqual(before-m.hp,500)
        a.gear[0] = [2,1]
        a.select_weapon(0,0)
        self.assertEqual(a.gear[0][0],0)

    def test_weapon_at_launch(self):
        a = self.a
        a.summon_boss()
        a.boss.pos = a.pos[0]+[80,0]
        a.fire(0)
        a.gear[0][0] = 3
        for _ in range(10):
            a.update_bullets()
        self.assertEqual(a.adaptation,{0:10})

    def test_partner_rearms(self):
        a = self.a
        a.summon_boss()
        a.boss.pos[:] = [700,260]
        ai = Partner.simulation(1)
        a.immune = [0]
        a.gear[1] = [0,3]
        self.assertEqual(ai.action(a)%108//36,2)
        a.immune.append(3)
        self.assertEqual(ai.action(a)%108//36,1)
        a.step([0,ai.action(a)])
        self.assertNotIn(a.gear[1][0],a.immune)

    def test_crescent(self):
        a = self.a
        a.summon_boss()
        a.boss.pos[:] = [300,200]
        a.pos[:] = [[500,200],[510,245]]
        a.next_cut = 0
        a.boss.cooldown = 300
        a.step([0,0])
        self.assertIsNotNone(a.cut_warning)
        for _ in range(95):
            a.step([0,0])
        self.assertEqual(a.hp.tolist(),[72,72])

    def test_leap(self):
        a = self.a
        a.summon_boss()
        a.boss.pos[:] = [300,200]
        a.pos[:] = [[520,200],[540,220]]
        a.next_leap = 0
        a.step([0,0])
        self.assertIsNotNone(a.leap)
        for _ in range(48):
            a.step([0,1])
        self.assertIsNone(a.leap)
        self.assertEqual(a.hp.tolist(),[65,100])
        self.assertEqual(a.boss.pos.tolist(),[520,200])

    def test_slam(self):
        a = self.a
        a.summon_boss()
        a.boss.pos[:] = [300,200]
        a.boss.cooldown = 200
        a.next_slam = 0
        a.pos[:] = [[230,200],[370,200]]
        for _ in range(48):
            a.step([0,1])
        self.assertEqual(a.hp.tolist(),[100,100])
        self.assertEqual(a.zones[0].kind,'slam')
        a.step([0,0])
        self.assertEqual(a.hp.tolist(),[70,100])
        a.step([0,0])
        self.assertEqual(a.hp[0],70)

    def test_display(self):
        a = self.a
        a.summon_boss()
        a.gear[0][0] = SWORD
        a.fire(0)
        poison(a,a.pos[0])
        blast(a,a.pos[1])
        with patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'):
            pg.init()
            try:
                screen = pg.display.set_mode((1280,720))
                view = View()
                view.draw(screen,a,False,'Escolta')
                self.assertEqual(len(view.guardian.poses),10)
                for pose in view.guardian.poses:
                    self.assertGreater(pose.get_bounding_rect().height,60)
            finally:
                pg.quit()
