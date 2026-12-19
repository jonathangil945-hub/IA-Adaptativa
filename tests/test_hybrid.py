import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np

from ai.agents import hybrid
from ai.agents.partner import Partner
from ai.memory import encounters
from ai.training import hybrid as trainer
from game.engine.dungeon import Dungeon
from game.engine.arena import Arena


class HybridTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for mod,key,value in [(encounters,'DB',self.root/'db.sqlite3'),
                              (trainer,'ROOT',self.root),(hybrid,'ROOT',self.root)]:
            mock = patch.object(mod,key,value)
            mock.start()
            self.addCleanup(mock.stop)

    def test_imitation_and_reward(self):
        a = Arena(4)
        a.walls = []
        frames = [dict(player_obs=a.observe(0),actions=[10])]
        table = {}
        hybrid.imitate(table,hybrid.demonstrations(frames))
        policy = hybrid.Policy('duel',table)
        self.assertEqual(policy.decide(a),1)
        a.hp[1] = 0
        hybrid.learn(table,policy.end(a,-1))
        self.assertLess(table['201'][1][1],0)
        self.assertNotEqual(hybrid.Policy('duel',table).decide(a),1)

    def test_live_duel_learns_before_finish_and_after_restart(self):
        a = Arena(4)
        session = hybrid.Session(False)
        session.action(a,0,0)
        a.hp[1] -= 25
        session.observe(a,False)
        a.tick += hybrid.INTERVAL
        session.action(a,0,0)
        self.assertNotEqual(session.agents['duel'].choice,0)
        session.feedback.save()
        new = hybrid.Session(False)
        new.action(Arena(4),0,0)
        self.assertNotEqual(new.agents['duel'].choice,0)

    def test_live_boss_keeps_phase_memory_separate(self):
        a = Dungeon(4,boss_only=True)
        agent = Partner.simulation(a.wave)
        session = hybrid.Session(True)
        session.action(a,0,session.partner_action(a,agent))
        a.hp[1] -= 32
        session.observe(a,False)
        a.phase = 2
        session.action(a,0,session.partner_action(a,agent))
        self.assertEqual(agent.boss_ranges,Partner.boss_ranges)
        a.hp[:] = 0
        session.observe(a,True)
        record = session.finish(a)
        encounters.store(record,boss=True)
        self.assertFalse(encounters.pending())
        self.assertEqual(len(record['boss_choices']),2)
        self.assertFalse(record['traces']['swarm'])
        a.reset(4)
        new = hybrid.Session(True)
        new.partner_action(a,agent)
        self.assertNotEqual(agent.boss_ranges,Partner.boss_ranges)
        self.assertTrue(new.feedback.dirty)

    def test_wave_feedback_changes_ally_and_rewards_swarm(self):
        a = Dungeon(2)
        session = hybrid.Session(True)
        session.action(a,0,0)
        a.hp[1] -= 30
        session.observe(a,False)
        session.feedback.save()
        new = hybrid.Session(True)
        new.action(Dungeon(2),0,0)
        self.assertNotEqual(new.agents['ally'].choice,0)
        self.assertEqual(new.agents['swarm'].choice,0)

    def test_isolated_team_credit(self):
        a = Dungeon(2)
        a.walls = []
        agent = Partner.simulation(1)
        session = hybrid.Session(True)
        session.action(a,9,agent.action(a))
        a.hp[:] = 0
        rec = session.finish(a)
        self.assertLess(rec['traces']['ally'][0][2],0)
        self.assertGreater(rec['traces']['swarm'][0][2],0)
        encounters.store(rec)
        self.assertTrue(encounters.pending())
        with patch.object(trainer,'practice',side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                trainer.drain()
        self.assertTrue(encounters.pending())
        with patch.object(trainer,'practice') as run:
            trainer.drain()
            self.assertEqual(run.call_args.args[-1],('team',))
        self.assertFalse(encounters.pending())

    def test_version_gate(self):
        trainer.save('swarm',{'test':1},{'accepted':True})
        trainer.save('swarm',{'test':2},{'accepted':False})
        self.assertEqual(hybrid.load('swarm'),{'test':1})
        self.assertEqual(hybrid.load('swarm','draft'),{'test':2})
        self.assertFalse(hybrid.load('ally'))

    def test_practice_from_completed_wave(self):
        a = Dungeon(2)
        session = hybrid.Session(True)
        session.action(a,9,9)
        a.hp[:] = 0
        encounters.store(session.finish(a))
        for role in ('swarm','ally'):
            trainer.save(role,{'201':[[1]*5,[0.]*5,[0]*5]},{'accepted':True})
        trainer.drain(rounds=1,batch=1,games=1,workers=1)
        self.assertFalse(encounters.pending())
        for role in ('swarm','ally'):
            table = hybrid.load(role,'draft')
            self.assertGreater(sum(sum(row[2]) for row in table.values()),1)
            self.assertTrue(hybrid.load(role))

    def test_coordination_and_rescue(self):
        a = Dungeon(2)
        a.walls = []
        a.pos[:] = [[100,180],[100,220]]
        m = a.monsters[0]
        m.pos = np.array([230.,183.])
        a.hp[1] = 10
        a.formation = 1
        a.chase(m)
        self.assertGreater(m.pos[1],183)
        a.hp[0] = 0
        self.assertEqual(hybrid.move(a,1,10,4),10)

    def test_public_inputs(self):
        a = Dungeon(7)
        before = [hybrid.situation(a,r) for r in ('swarm','ally')]
        a.players[0].energy = 0
        a.charges[0] = 0
        a.cool[0] = 11
        self.assertEqual(before,[hybrid.situation(a,r) for r in ('swarm','ally')])

    def test_dodge_preserves_shield_and_fire(self):
        a = Arena(1)
        a.walls = []
        a.bullets.append((a.pos[1]-[65,0],np.array([8.,0.]),0,10))
        action = hybrid.move(a,1,27,1)
        self.assertEqual(action//9,3)
        self.assertIn(action%9,(3,4,5,6,7,8))
