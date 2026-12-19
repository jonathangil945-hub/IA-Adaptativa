"""Xbox layout via SDL GameController. Combat still uses eight directions."""
from dataclasses import dataclass
import json
from pathlib import Path
import pygame as pg
from pygame._sdl2 import controller

CONFIG = Path('data/gamepad.json')
BUTTONS = {
    'A': pg.CONTROLLER_BUTTON_A, 'B': pg.CONTROLLER_BUTTON_B,
    'X': pg.CONTROLLER_BUTTON_X, 'Y': pg.CONTROLLER_BUTTON_Y,
    'LB': pg.CONTROLLER_BUTTON_LEFTSHOULDER, 'RB': pg.CONTROLLER_BUTTON_RIGHTSHOULDER,
    'LS': pg.CONTROLLER_BUTTON_LEFTSTICK, 'RS': pg.CONTROLLER_BUTTON_RIGHTSTICK,
    'Start': pg.CONTROLLER_BUTTON_START, 'Back': pg.CONTROLLER_BUTTON_BACK,
}
TRIGGERS = {'LT': pg.CONTROLLER_AXIS_TRIGGERLEFT, 'RT': pg.CONTROLLER_AXIS_TRIGGERRIGHT}
KEYS = [*BUTTONS,*TRIGGERS]
DEFAULT = dict(fire='RT',shield='LT',wall='RB',pick='X',swap='Y',restart='Start',ultimate='LB')


def load_config():
    try:
        data = json.loads(CONFIG.read_text(encoding='utf-8'))
        binds = data['buttons']
        if isinstance(binds,dict) and set(binds)==set(DEFAULT)-{'ultimate'}:
            binds['ultimate'] = next(k for k in ('LB','B','LS','RS','A','RB','X',*KEYS)
                                     if k not in binds.values())
        zone = data['zone']
        stick = data['stick']
        if (isinstance(binds,dict) and binds.keys()==DEFAULT.keys()
                and all(v in KEYS for v in binds.values())
                and len(set(binds.values()))==len(DEFAULT)
                and type(zone) is int and 5<=zone<=50 and stick in ('left','right')):
            return binds,zone,stick
    except (OSError,ValueError,TypeError,KeyError):
        pass
    return DEFAULT.copy(),27,'left'


@dataclass
class PadInput:
    direction: tuple = (0, 0)
    fire: bool = False
    shield: bool = False
    wall: bool = False
    gear: int = 0
    restart: bool = False
    aim: tuple = (0,0)
    ultimate: bool = False


class Gamepad:
    def __init__(self):
        self.binds,self.zone,self.stick = load_config()
        self.pressed = set()
        self.device = None
        self.previous = set()
        self.retry = 0

    def save(self):
        CONFIG.parent.mkdir(parents=True,exist_ok=True)
        temp = CONFIG.with_suffix('.tmp')
        temp.write_text(json.dumps(dict(buttons=self.binds,zone=self.zone,stick=self.stick),
                                   indent=2),encoding='utf-8')
        temp.replace(CONFIG)

    def bind(self,action,key):
        for other,current in self.binds.items():
            if current == key:
                self.binds[other] = self.binds[action]
                break
        self.binds[action] = key

    def close(self):
        if self.device is not None:
            self.device.quit()
            self.device = None
        self.previous.clear()

    def poll(self):
        self.pressed.clear()
        try:
            if self.device is not None and not self.device.attached():
                self.close()
                self.retry = 0
            if self.device is None:
                now = pg.time.get_ticks()
                if now < self.retry:
                    return PadInput()
                self.retry = now + 500
                if not controller.get_init():
                    controller.init()
                for index in range(controller.get_count()):
                    if controller.is_controller(index):
                        self.device = controller.Controller(index)
                        break
                if self.device is None:
                    return PadInput()
            return self.read()
        except pg.error:
            self.close()
            self.retry = pg.time.get_ticks() + 500
            return PadInput()

    def read(self):
        axis = self.device.get_axis
        button = self.device.get_button
        x = button(pg.CONTROLLER_BUTTON_DPAD_RIGHT) - button(pg.CONTROLLER_BUTTON_DPAD_LEFT)
        y = button(pg.CONTROLLER_BUTTON_DPAD_DOWN) - button(pg.CONTROLLER_BUTTON_DPAD_UP)
        if not (x or y):
            if self.stick == 'right':
                x,y = axis(pg.CONTROLLER_AXIS_RIGHTX),axis(pg.CONTROLLER_AXIS_RIGHTY)
            else:
                x,y = axis(pg.CONTROLLER_AXIS_LEFTX),axis(pg.CONTROLLER_AXIS_LEFTY)
            if x*x + y*y < (32767*self.zone/100)**2:
                x,y = 0,0

        axes = ((pg.CONTROLLER_AXIS_LEFTX,pg.CONTROLLER_AXIS_LEFTY) if self.stick=='right'
                else (pg.CONTROLLER_AXIS_RIGHTX,pg.CONTROLLER_AXIS_RIGHTY))
        aim = tuple(axis(k) for k in axes)
        if sum(n*n for n in aim)<(32767*self.zone/100)**2:
            aim = (0,0)
        held = {name for name,key in BUTTONS.items() if button(key)}
        # Separate press/release thresholds avoid toggles from trigger jitter.
        for key,trigger in TRIGGERS.items():
            if axis(trigger) > (4000 if key in self.previous else 9000):
                held.add(key)
        self.pressed = held - self.previous
        pressed = {action for action,key in self.binds.items() if key in self.pressed}
        self.previous = held
        return PadInput(
            direction=(x,y),
            aim=aim,
            fire=self.binds['fire'] in held,
            shield='shield' in pressed,
            wall='wall' in pressed,
            gear=36 if 'pick' in pressed else 72 if 'swap' in pressed else 0,
            restart='restart' in pressed,
            ultimate='ultimate' in pressed,
        )
