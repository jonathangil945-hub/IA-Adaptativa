import os
import unittest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pygame as pg
import main
from game.gamepad import Gamepad, PadInput
from game.rendering.pause import PauseMenu
from game.engine.arena import Arena


class GamepadTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/'gamepad.json'
        self.enterContext(patch.object(main.encounters,'DB',Path(folder.name)/'encounters.db'))
        config = patch('game.gamepad.CONFIG',self.path)
        config.start()
        self.addCleanup(config.stop)
        self.axes = {}
        self.buttons = set()
        self.device = Mock()
        self.device.attached.return_value = True
        self.device.get_axis.side_effect = lambda k: self.axes.get(k,0)
        self.device.get_button.side_effect = self.buttons.__contains__
        mock = patch('game.gamepad.controller')
        self.sdl = mock.start()
        self.addCleanup(mock.stop)
        self.sdl.get_count.return_value = 1
        self.sdl.Controller.return_value = self.device
        self.pad = Gamepad()

    def test_dead_zone_and_dpad(self):
        self.axes[pg.CONTROLLER_AXIS_LEFTX] = 6000
        self.assertEqual(self.pad.poll(),PadInput())
        self.axes[pg.CONTROLLER_AXIS_LEFTY] = -18000
        self.assertEqual(self.pad.poll().direction,(6000,-18000))
        self.buttons.update([pg.CONTROLLER_BUTTON_DPAD_LEFT,pg.CONTROLLER_BUTTON_DPAD_DOWN])
        self.assertEqual(self.pad.poll().direction,(-1,1))

    def test_hold_and_release(self):
        self.axes[pg.CONTROLLER_AXIS_TRIGGERLEFT] = 22000
        self.axes[pg.CONTROLLER_AXIS_TRIGGERRIGHT] = 32000
        self.buttons.update([pg.CONTROLLER_BUTTON_X,pg.CONTROLLER_BUTTON_RIGHTSHOULDER])
        self.assertEqual(self.pad.poll(),PadInput(fire=True,shield=True,wall=True,gear=36))
        self.axes[pg.CONTROLLER_AXIS_TRIGGERLEFT] = 7000
        self.assertEqual(self.pad.poll(),PadInput(fire=True))
        self.axes.clear()
        self.buttons.clear()
        self.assertEqual(self.pad.poll(),PadInput())
        self.axes[pg.CONTROLLER_AXIS_TRIGGERLEFT] = 15000
        self.buttons.update([pg.CONTROLLER_BUTTON_START,pg.CONTROLLER_BUTTON_Y])
        self.assertEqual(self.pad.poll(),PadInput(shield=True,gear=72,restart=True))
        self.assertEqual(self.pad.poll(),PadInput())

    def test_ultimate_press_and_legacy_binding(self):
        import json
        self.buttons.add(pg.CONTROLLER_BUTTON_LEFTSHOULDER)
        self.assertTrue(self.pad.poll().ultimate)
        self.assertFalse(self.pad.poll().ultimate)
        buttons = self.pad.binds.copy()
        del buttons['ultimate']
        buttons['fire'] = 'LB'
        self.path.write_text(json.dumps(dict(buttons=buttons,zone=21,stick='right')))
        saved = Gamepad()
        self.assertEqual(saved.binds['fire'],'LB')
        self.assertNotEqual(saved.binds['ultimate'],'LB')
        self.assertEqual(saved.zone,21)

    def test_hotplug(self):
        with patch.object(pg.time,'get_ticks',side_effect=[0,100,700]):
            self.buttons.add(pg.CONTROLLER_BUTTON_X)
            self.assertEqual(self.pad.poll().gear,36)
            self.device.attached.return_value = False
            self.sdl.get_count.return_value = 0
            self.assertEqual(self.pad.poll(),PadInput())
            self.device.quit.assert_called_once()
            self.sdl.get_count.return_value = 1
            self.device.attached.return_value = True
            self.assertEqual(self.pad.poll().gear,36)

    def test_settings(self):
        menu = PauseMenu(self.pad)
        menu.change(key='LT')
        menu.index = menu.rows.index('Stick de movimiento')
        menu.change()
        menu.index = menu.rows.index('Zona muerta')
        menu.change(1)
        saved = Gamepad()
        self.assertEqual((saved.binds['fire'],saved.binds['shield']),('LT','RT'))
        self.assertEqual((saved.stick,saved.zone),('right',29))
        self.axes.update({pg.CONTROLLER_AXIS_RIGHTX:18000,pg.CONTROLLER_AXIS_TRIGGERLEFT:30000})
        self.assertEqual(saved.poll(),PadInput(direction=(18000,0),fire=True))
        menu.index = menu.rows.index('Restaurar controles')
        menu.change()
        self.assertEqual(Gamepad().binds['fire'],'RT')
        self.path.write_text('{broken')
        self.assertEqual(Gamepad().stick,'left')

    def test_pause_capture(self):
        esc = pg.event.Event(pg.KEYDOWN,key=pg.K_ESCAPE)
        click = pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=(600,158))
        arena = Arena(3)
        def events():
            yield [esc]
            yield [click]
            self.buttons.add(pg.CONTROLLER_BUTTON_START)
            yield []
            self.buttons.clear()
            yield [esc]
            yield []
            yield [pg.event.Event(pg.QUIT)]
        with (patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'),
              patch.object(main,'Arena',return_value=arena),
              patch.object(main,'opponent',return_value=('rules',lambda a,o:0)) as opponent,
              patch.object(pg.event,'get',side_effect=events())):
            main.main(initial='duel')
        self.assertEqual(arena.tick,1)
        self.assertEqual(arena.cool[0],0)
        opponent.assert_called_once()
        self.assertEqual(Gamepad().binds['fire'],'Start')

    def test_live_arsenal(self):
        arena = Arena(3)
        arena.walls = []
        self.axes.update({pg.CONTROLLER_AXIS_LEFTX:28000,pg.CONTROLLER_AXIS_RIGHTY:28000})
        def events():
            yield []
            yield []
            self.assertEqual(arena.tick,2)
            self.assertGreater(arena.pos[0,0],100)
            self.assertEqual(arena.gear[0],[0,None])
            self.assertGreater(arena.cool[1],0)
            self.axes[pg.CONTROLLER_AXIS_RIGHTY] = 0
            yield []
            self.assertEqual(arena.gear[0],[3,0])
            yield [pg.event.Event(pg.KEYDOWN,key=pg.K_6)]
            yield [pg.event.Event(pg.QUIT)]
        with (patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'),
              patch.object(main,'Arena',return_value=arena),
              patch.object(main,'opponent',return_value=('test',lambda a,o:9)),
              patch.object(pg.event,'get',side_effect=events())):
            main.main(initial='duel')
        self.assertEqual(arena.gear[0],[5,3])
        self.assertEqual(arena.tick,4)

    def test_match(self):
        self.axes.update({pg.CONTROLLER_AXIS_LEFTX:28000,pg.CONTROLLER_AXIS_LEFTY:-27000,
                          pg.CONTROLLER_AXIS_TRIGGERLEFT:25000,pg.CONTROLLER_AXIS_TRIGGERRIGHT:31000})
        self.buttons.add(pg.CONTROLLER_BUTTON_RIGHTSHOULDER)
        arena = Arena(3)
        arena.walls = []
        with (patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'),
              patch.object(main,'Arena',return_value=arena),
              patch.object(main,'opponent',return_value=('rules',lambda a,o:0)),
              patch.object(pg.event,'get',side_effect=[[],[],[pg.event.Event(pg.QUIT)]])):
            main.main(initial='duel')
        self.assertGreater(arena.pos[0,0],100)
        self.assertLess(arena.pos[0,1],arena.pos[1,1])
        self.assertTrue(arena.players[0].active)
        self.assertGreater(arena.cool[0],0)
        self.assertEqual(arena.charges[0],2)
