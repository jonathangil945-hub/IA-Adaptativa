import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from stable_baselines3.common.env_checker import check_env
from ai.environment.duel import DuelEnv
from ai.memory import history
from ai.memory import strategy
from ai.training import train
from ai.agents.opponents import human_policy


class LearningTest(unittest.TestCase):
    def test_outcomes_and_variants(self):
        with tempfile.TemporaryDirectory() as d, patch.object(history,'DB',Path(d)/'test.db'):
            for hp,params in zip(([0,100],[100,0],[50,50]),strategy.DUEL):
                self.assertEqual(history.duel_plan(),params)
                history.save_match([{'actions':[9,0]}],hp,params=params)
            self.assertNotIn(history.duel_plan(),strategy.DUEL)
            self.assertEqual(len(list(history.recent(weighted=True))),4)
            db = history.connect()
            self.assertEqual(db.execute('SELECT outcome FROM strategies ORDER BY id').fetchall(),
                             [(1,),(-1,),(0,)])
            db.close()

    def test_env(self):
        check_env(DuelEnv())

    def test_queue_recovery(self):
        with tempfile.TemporaryDirectory() as d, patch.object(history,'DB',Path(d)/'test.db'), patch.object(train,'ROOT',Path(d)):
            for action in (1,2):
                history.save_match([{'actions':[action,0]}],[100,0])
            with patch.object(train,'train',side_effect=RuntimeError):
                with self.assertRaises(RuntimeError):
                    train.drain_queue(256,1)
            self.assertEqual(history.next_job(),1)
            self.assertEqual(len(list(history.recent(until=1))),1)
            with patch.object(train,'train') as run:
                train.drain_queue(256,1)
                self.assertEqual([call.kwargs['match_id'] for call in run.call_args_list],[1,2])
            self.assertIsNone(history.next_job())

    def test_pipeline(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch.object(history,'DB',root/'test.db'), patch.object(train,'ROOT',root):
                obs = DuelEnv().reset(seed=2)[0]
                frames = [dict(player_obs=obs.tolist(),actions=[10,0])]
                history.save_match(frames,[100,0])
                self.assertEqual(next(history.recent()),frames)
                self.assertEqual(history.profile(),(1,1))
                self.assertEqual(human_policy()(obs),10)
                result = train.train(256,mode='human',games=1)
                self.assertEqual(result['cloned'],2)
                self.assertTrue((root/result['model']).exists())
                self.assertEqual((root/'active.txt').exists(),result['accepted'])
                (root/'active.txt').write_text(result['model'])
                with patch.object(train,'evaluate',side_effect=[1,-1]):
                    other = train.train(256,True,'self',1)
                self.assertFalse(other['accepted'])
                self.assertEqual((root/'active.txt').read_text(),result['model'])
