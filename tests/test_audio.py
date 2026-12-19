import unittest
from unittest.mock import Mock, call, patch

from game.audio import CombatAudio
from game.engine.arena import Arena
from game.engine.dungeon import Dungeon
from game.combat.hazards import LEAP_TIME


class AudioTests(unittest.TestCase):
    def setUp(self):
        with patch('game.audio.pg.mixer.get_init',return_value=None):
            self.audio = CombatAudio()
        self.audio.play = Mock()

    def test_adaptation_plays_wheel_once(self):
        a = Dungeon(4,boss_only=True)
        a.strike(a.boss,500,0)
        self.audio.after_step(a)
        a.step([0,0])
        self.audio.after_step(a)
        self.audio.play.assert_called_once_with('wheel')

    def test_simultaneous_fire_and_reload(self):
        a = Arena(1)
        a.select_weapon(1,2)
        for _ in range(3):
            a.step([9,9])
            self.audio.after_step(a)
        self.assertEqual(self.audio.play.call_args_list,[call(0,0),call(2,1)])

    def test_leap_once_each_and_no_empty_shots(self):
        a = Dungeon(1,boss_only=True)
        a.next_leap = 1
        for _ in range(LEAP_TIME+3):
            a.step([0,0])
            self.audio.after_step(a)
        self.assertEqual(self.audio.play.call_args_list,[call('jump'),call('land')])
        a = Dungeon(1)
        a.monsters.clear()
        a.pending = 0
        a.step([9,9])
        self.assertEqual(a.fired,[None,None])
