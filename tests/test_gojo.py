import unittest
import os
import tempfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import pygame as pg
import numpy as np
from game.engine.dungeon import Dungeon
from game.combat.gojo import CASTS
from game.combat.ultimate import CAPACITY
from game.rendering.view import View
from ai.agents.partner import Partner
from ai.memory import encounters


class GojoTest(unittest.TestCase):
    def test_fourth_card_and_learning(self):
        import main
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(encounters,'DB',folder/'encounters.db'))
        agent = Partner(folder/'team.db')
        events = [[pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=(890,312))],
                  [],[pg.event.Event(pg.QUIT)]]
        with (patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'),
              patch.object(main,'Partner',return_value=agent),
              patch.object(pg.event,'get',side_effect=events)):
            main.main()
        with closing(encounters.connect()) as db:
            row = db.execute('SELECT role,context FROM feedback').fetchone()
            self.assertEqual(row,('boss','gojo:1:0:0'))

    def test_dungeon_rotation(self):
        a = Dungeon(1)
        for wave in (10,20,30,40):
            a.wave = wave-1
            a.next_wave()
            a.monsters.clear()
            a.pending = 0
            a.step([0,0])
            self.assertEqual(a.gojo is not None,wave==20)
            self.assertEqual(a.sukuna is not None,wave==30)

    def setUp(self):
        a = self.a = Dungeon(9,gojo_only=True)
        a.walls = []
        a.boss.pos[:] = (370,260)
        a.pos[:] = ((460,260),(550,260))

    def activate(self,skill):
        a = self.a
        a.gojo.cast(a,a.boss,skill,a.pos[0])
        a.tick = a.gojo.release-1
        a.step([0,0])

    def test_infinity_returns_after_nine_seconds(self):
        a = self.a
        self.assertEqual(a.gojo.shield,500)
        a.strike(a.boss,499,0)
        self.assertEqual(a.gojo.shield,1)
        a.strike(a.boss,900,0)
        self.assertEqual((a.gojo.shield,a.boss.hp),(0,10000))
        a.tick = 538
        a.step([0,0])
        a.strike(a.boss,100,0)
        self.assertEqual(a.boss.hp,9900)
        a.step([0,0])
        self.assertEqual(a.gojo.shield,500)
        a.strike(a.boss,500,0)
        self.assertEqual((a.boss.hp,a.gojo.restore_at),(9900,1080))

    def test_ally_breaks_barrier_before_using_ultimate(self):
        a = self.a
        ally = Partner.simulation(a.wave)
        a.ultimate.charge[1] = CAPACITY
        a.step([0,ally.action(a)])
        self.assertIsNotNone(a.fired[1])
        self.assertEqual(a.ultimate.charge[1],CAPACITY)
        a.strike(a.boss,500)
        a.step([0,ally.action(a)])
        self.assertEqual(a.ultimate.fired,[1])

    def test_limited_healing(self):
        a = self.a
        a.strike(a.boss,500)
        a.step([0,0])
        a.strike(a.boss,5500,0)
        a.tick = a.gojo.ready-1
        a.step([0,0])
        self.assertEqual(a.gojo.skill,'heal')
        a.tick = a.gojo.release-1
        a.step([0,0])
        self.assertEqual((a.phase,a.boss.hp),(2,4800))
        a.strike(a.boss,1500)
        self.assertFalse(a.gojo.can_heal(a.boss,a.tick+1199))
        a.tick += 1200
        self.activate('heal')
        self.assertEqual(a.boss.hp,3600)
        a.strike(a.boss,500)
        a.strike(a.boss,500)
        self.assertFalse(a.gojo.can_heal(a.boss,a.tick+1200))
        self.assertFalse(a.immune)
        a.strike(a.boss,5000)
        self.assertTrue(a.step([0,0])[0])
        a.reset(1)
        self.assertIsNone(a.gojo.skill)
        self.assertEqual((a.gojo.shield,a.gojo.heals),(500,0))

    def test_purple_splash_does_not_hit_twice(self):
        a = self.a
        a.pos[1][:] = [460,320]
        self.activate('purple')
        for _ in range(15):
            a.step([0,0])
        self.assertEqual(list(a.hp),[48,74])

    def test_attraction_and_repulsion(self):
        a = self.a
        self.activate('blue')
        self.assertLess(a.pos[1,0],550)
        self.assertEqual(a.hp[0],94)
        self.activate('red')
        self.assertGreater(a.pos[0,0],460)
        self.assertEqual(a.hp[0],66)

    def test_void(self):
        a = self.a
        a.pos[0][:] = a.boss.pos+[208,0]
        a.pos[1][:] = a.boss.pos+[0,209]
        self.activate('void')
        self.assertAlmostEqual(a.gojo.zone.radius,208.6)
        self.assertEqual(list(a.hp),[86,100])
        p = a.pos.copy()
        a.step([1,1])
        self.assertTrue(np.array_equal(a.pos[0],p[0]))
        self.assertGreater(a.pos[1,0],p[1,0])
        a.tick = a.gojo.end
        a.step([1,1])
        self.assertGreater(a.pos[0,0],p[0,0])

    def test_kick_combo_and_airborne_red(self):
        for skill,damage in [('barrage',39),('reversal',33)]:
            a = Dungeon(8,gojo_only=True)
            a.walls = []
            a.gojo.cast(a,a.boss,skill,a.pos[0])
            for _ in range(a.gojo.end):
                a.step([0,0])
            self.assertEqual(a.hp[0],100-damage)

    def test_purple_crosses_cover_once_per_hero(self):
        a = self.a
        a.walls = [(415,260)]
        self.activate('purple')
        for _ in range(40):
            a.step([0,0])
        self.assertEqual(list(a.hp),[48,48])

    def test_dive_locks_target_hits_once_and_can_be_dodged(self):
        a = self.a
        a.gojo.cast(a,a.boss,'dive',a.pos[0])
        landing = a.pos[0].copy()
        a.pos[1][:] = landing+[0,40]
        for _ in range(CASTS['dive'][0]-1):
            a.step([1,0])
        np.testing.assert_array_equal(a.boss.pos,landing)
        self.assertEqual(list(a.hp),[100,100])
        a.step([1,0])
        self.assertGreater(a.pos[1,1],landing[1]+40)
        for _ in range(12):
            a.step([0,0])
        self.assertEqual(list(a.hp),[100,68])

    def test_second_phase_chains_three_dives_on_alternating_targets(self):
        a = self.a
        a.boss.hp = 4900
        a.gojo.heals = 1  # The 75% heal was used before this phase.
        a.pos[1][:] = (670,260)
        targets = []
        for _ in range(200):
            a.step([0,0])
            if a.gojo.skill=='dive' and a.tick==a.gojo.start:
                targets.append(a.gojo.last_dive)
        self.assertEqual(targets,[0,1,0])
        self.assertEqual(list(a.hp),[36,68])

    def test_rotation_and_rendering(self):
        a = self.a
        ally = Partner.simulation(a.wave)
        with patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'):
            pg.init()
            self.addCleanup(pg.quit)
            screen = pg.display.set_mode((882,496))
            v = View()
            seen = set()
            for t in range(2200):
                if t==500:
                    a.boss.hp = 4900
                a.hp[:] = 100
                a.step([0,ally.action(a)])
                g = a.gojo
                if not g.skill:
                    continue
                seen.add(g.skill)
                if t%12==0 or a.tick==g.release:
                    v.draw(screen,a,False,'Aliada')
            self.assertEqual(seen,set(CASTS))
