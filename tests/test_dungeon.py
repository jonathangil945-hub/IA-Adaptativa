import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pygame as pg
import main
from ai.agents.partner import Partner
from game.engine.dungeon import Dungeon, Monster, REVIVE, DROP_PERIOD, HOSTILE, SHOT_DELAY


class DungeonTest(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(main.encounters,'DB',Path(folder)/'encounters.db'))
        self.a = Dungeon(4)
        self.a.walls = []
        self.a.monsters.clear()
        self.a.pending = 0

    def test_dash_wall_and_cooldown(self):
        a = self.a
        a.walls = [(150,a.pos[0,1])]
        a.dash_requested = True
        a.step([0,0])
        self.assertEqual(a.pos[0,0],120)
        a.walls.clear()
        a.dash_requested = True
        a.step([0,0])
        self.assertEqual(a.pos[0,0],120)
        a.tick = a.dash_ready[0]-1
        a.dash_requested = True
        a.step([0,0])
        self.assertEqual(a.pos[0,0],210)

    def test_partner_escape(self):
        a = self.a
        a.monsters.append(Monster(a.pos[1]+[20,0],20,0))
        a.monsters.append(Monster(a.pos[1]+[20,15],20,0))
        a.step([0,0])
        self.assertEqual(a.dash_ready,[0,1+a.dash_cooldown])
        self.assertGreater(a.grace[1],0)
        self.assertLess(a.pos[1,0],95)

    def test_melee_and_loot(self):
        a = self.a
        m = Monster(a.pos[0]+[45,0],100,1.5)
        a.monsters.append(m)
        a.items = [(m.pos.copy(),'med')]
        a.step([0,0])
        self.assertEqual(a.hp[0],100)
        self.assertEqual(len(a.items),1)
        self.assertLess(m.speed,a.speed(0))
        m.pos = a.pos[0]+[20,0]
        a.step([0,0])
        self.assertLess(a.hp[0],100)
        self.assertFalse(a.bullets)
        a.tick = DROP_PERIOD-1
        a.step([0,0])
        self.assertEqual(len(a.items),2)

    def test_no_friendly_fire(self):
        a = self.a
        a.pos[1] = a.pos[0]+[30,0]
        a.monsters.append(Monster(a.pos[0]+[110,0],10,1))
        for _ in range(15):
            a.step([9,0])
        self.assertEqual(a.kills,1)
        self.assertEqual(a.hp.tolist(),[100,100])

    def test_rescue(self):
        a = self.a
        a.hp[1] = 0
        a.pos[0] = a.pos[1]+[20,0]
        a.items = [(a.pos[1].copy(),'med')]
        for _ in range(REVIVE-1):
            a.step([0,10])
        self.assertEqual(a.hp[1],0)
        a.step([0,0])
        self.assertEqual(a.hp[1],45)
        self.assertEqual(a.rescues,[1,0])
        a.hp[:] = 0
        self.assertTrue(a.step([0,0])[0])

    def test_ai_rescue_and_learning(self):
        a = self.a
        a.hp[0] = 0
        a.pos[0] = [95,180]
        a.pos[1] = [240,180]
        a.walls = [(160,a.pos[0,1])]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'test.db'
            ai = Partner(path)
            first = ai.tactic
            for _ in range(295):
                a.step([0,ai.action(a)])
                if a.hp[0]:
                    break
            self.assertEqual(a.hp[0],45)
            self.assertEqual(a.rescues,[0,1])
            ai.finish(a)
            self.assertNotEqual(Partner(path).tactic,first)

    def test_waves(self):
        a = self.a
        for wave in range(1,51):
            self.assertEqual(a.wave,wave)
            a.monsters.clear()
            a.pending = 0
            self.assertEqual(a.step([0,0]),(False,False))
            if wave%10==0:
                self.assertEqual(a.boss.hp,13_500 if a.sukuna else 10_000)
                if a.sukuna:
                    a.tick = a.sukuna.end-1
                    a.step([0,0])
                if a.gojo:
                    a.strike(a.boss,a.gojo.shield)
                a.strike(a.boss,a.boss.hp)
                a.step([0,0])
                self.assertEqual(sum(a.bonuses.values()),wave//10)
            self.assertTrue(a.rest)
            a.rest = 1
            a.step([0,0])
            self.assertTrue(any(m.ranged for m in a.monsters))
            self.assertTrue(all(m.speed<a.speed(0) for m in a.monsters))
            self.assertEqual(a.pending+len(a.monsters),10+5*a.wave)
            self.assertEqual(a.enemy_damage,7+a.wave)

    def test_ranged(self):
        a = self.a
        m = Monster(a.pos[0]+[140,0],100,1,ranged=True)
        a.monsters.append(m)
        a.step([0,0])
        self.assertEqual(m.cooldown,SHOT_DELAY)
        self.assertEqual(a.bullets[0][2:],(HOSTILE,8))
        for _ in range(SHOT_DELAY-1):
            a.step([0,0])
        self.assertEqual(a.hp.tolist(),[92,100])
        self.assertFalse(a.bullets)
        a.step([18,0])
        self.assertEqual(len(a.bullets),1)
        for _ in range(75):
            a.step([0,0])
        self.assertEqual(a.players[0].energy,42)
        self.assertEqual(a.hp[0],92)
        a.walls = [(160,a.pos[0,1])]
        m.cooldown = 0
        a.step([0,0])
        self.assertFalse(a.bullets)

    def test_danger_delays_rescue(self):
        a = self.a
        a.hp[:] = [0,15]
        a.pos[1] = a.pos[0]+[20,0]
        a.players[1].energy = 0
        a.monsters.append(Monster(a.pos[0]+[35,0],100,1))
        with tempfile.TemporaryDirectory() as d:
            partner = Partner(Path(d)/'team.db')
            a.step([0,partner.action(a)])
            self.assertFalse(a.rescue_allowed)
            self.assertEqual(a.progress[0],0)
            a.monsters.clear()
            a.step([0,partner.action(a)])
            self.assertTrue(a.rescue_allowed)
            self.assertEqual(a.progress[0],1)

    def test_direct_boss_defeat_is_learned_once(self):
        from contextlib import closing
        a = Dungeon(4,boss_only=True)
        a.hp[:] = [0,10]
        a.players[1].energy = 0
        a.bullets.append((a.pos[1].copy(),a.pos[1]*0+[1,0],HOSTILE,32))
        agent = Partner(main.encounters.DB.with_name('team.db'))
        events = [[],[],[],[pg.event.Event(pg.QUIT)]]
        with (patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'),
              patch.object(main.Home,'handle',return_value='boss'),
              patch.object(main,'Dungeon',return_value=a),
              patch.object(main,'Partner',return_value=agent),
              patch.object(pg.event,'get',side_effect=events)):
            main.main()
        with closing(main.encounters.connect()) as db:
            self.assertEqual(db.execute('SELECT mode,outcome FROM encounters').fetchall(),
                             [('boss',-1)])
            self.assertEqual(db.execute('SELECT visits FROM feedback').fetchall(),[(1,)])
            self.assertLess(db.execute('SELECT value FROM feedback').fetchone()[0],0)

    def test_home(self):
        key = lambda k: pg.event.Event(pg.KEYDOWN,key=k)
        events = [[key(pg.K_RIGHT),key(pg.K_RETURN)],[],[key(pg.K_ESCAPE)],
                  [key(pg.K_UP),key(pg.K_RETURN)],
                  [pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=(170,350))],
                  [],[pg.event.Event(pg.QUIT)]]
        with (patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'),
              patch.object(main,'Partner') as partner,
              patch.object(main,'opponent',return_value=('rules',lambda a,o:0)) as rival,
              patch.object(pg.event,'get',side_effect=events)):
            partner.return_value.action.return_value = 0
            main.main()
            partner.return_value.action.assert_called_once()
            rival.assert_called_once()
