import os
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import pygame as pg
import main
from ai.memory import history
from game.engine.arena import Arena
from game.rendering.view import View


class ViewTest(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(main.encounters,'DB',Path(folder)/'encounters.db'))

    def test_match_loop(self):
        events = [[pg.event.Event(pg.KEYDOWN,key=pg.K_e)],[],[pg.event.Event(pg.QUIT)]]
        arena = Arena(1)
        arena.hp[0] = 10
        arena.pos[1] = [120,arena.pos[0,1]]
        arena.players[0].energy = 5
        arena.bullets = [(arena.pos[1].copy(),arena.pos[0]*0+[-8,0],1,15)]
        with (tempfile.TemporaryDirectory() as folder,
              patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'),
              patch.object(history,'DB',Path(folder)/'test.db'),
              patch.object(main.encounters,'DB',Path(folder)/'encounters.db'),
              patch('ai.agents.hybrid.ROOT',Path(folder)/'models'),
              patch.object(main,'Arena',return_value=arena),
              patch.object(main,'opponent',return_value=('rules',lambda a,o:0)),
              patch.object(main,'adapt') as adapt,
              patch.object(pg.event,'get',side_effect=events)):
            main.main(initial='duel')
            adapt.assert_called_once()
            self.assertEqual(next(history.recent())[0]['actions'],[18,0])
            self.assertEqual(arena.players[0].energy,0)

    def test_mouse(self):
        click = lambda button: pg.event.Event(pg.MOUSEBUTTONDOWN,button=button)
        events = [[click(1),click(3)],[],[click(3)],[pg.event.Event(pg.QUIT)]]
        arena = Arena(2)
        with (patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'),
              patch.object(main,'Arena',return_value=arena),
              patch.object(main,'opponent',return_value=('rules',lambda a,o:0)),
              patch.object(arena,'step',wraps=arena.step) as step,
              patch.object(pg.mouse,'get_pressed',side_effect=[(1,0,1),(0,0,1)]),
              patch.object(pg.event,'get',side_effect=events)):
            main.main(initial='duel')
            self.assertEqual([call.args[0][0] for call in step.call_args_list],[27,9,18])
            self.assertFalse(arena.players[0].active)

    def test_cover_key_and_display(self):
        arena = Arena(2)
        arena.walls = []
        arena.spawn(pack=True)
        events = [[pg.event.Event(pg.KEYDOWN,key=pg.K_c)], [pg.event.Event(pg.QUIT)]]
        with (patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'),
              patch.object(main,'Arena',return_value=arena),
              patch.object(main,'opponent',return_value=('rules',lambda a,o:0)),
              patch.object(pg.event,'get',side_effect=events)):
            main.main(initial='duel')
            self.assertEqual(arena.charges,[2,3])
            self.assertEqual(arena.panels[0].hp,100)

    def test_render(self):
        with patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'):
            pg.init()
            try:
                screen = pg.display.set_mode((1280,720))
                a = Arena()
                a.spawn()
                a.players[0].collect('speed')
                a.step([27,9])
                view = View()
                view.draw(screen,a,False,'Reglas')
                a.players[0].absorb(50)
                view.draw(screen,a,True,'PPO')
            finally:
                pg.quit()
