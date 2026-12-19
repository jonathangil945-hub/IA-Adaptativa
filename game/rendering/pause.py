import pygame as pg
from game.gamepad import DEFAULT, KEYS
from game.rendering.view import INK, CYAN, WHITE, GOLD, GREEN


class PauseMenu:
    rows = ('Disparar','Escudo','Colocar pared','Rueda de armas','Arma anterior',
            'Reiniciar partida','Ulti Púrpura','Stick de movimiento','Zona muerta','Restaurar controles','Continuar',
            'Volver al inicio  (M)')

    def __init__(self,pad):
        self.pad = pad
        self.home_requested = False
        self.active = self.capture = False
        self.index = 0
        self.status = ''
        self.boxes = [pg.Rect(215,79+i*19,290,18) for i in range(len(self.rows))]

    def change(self,step=0,key=None):
        p = self.pad
        if self.index < len(DEFAULT):
            action = list(DEFAULT)[self.index]
            if key is None and not step:
                self.capture = True
                return
            if key is None:
                key = KEYS[(KEYS.index(p.binds[action])+step)%len(KEYS)]
            p.bind(action,key)
            self.capture = False
        elif self.index == len(DEFAULT):
            p.stick = 'right' if p.stick=='left' else 'left'
        elif self.index == len(DEFAULT)+1:
            p.zone = max(5,min(50,p.zone+(step or 1)*2))
        elif step:
            return
        elif self.index == len(DEFAULT)+2:
            p.binds,p.zone,p.stick = DEFAULT.copy(),27,'left'
        else:
            self.home_requested = self.index==len(self.rows)-1
            self.active = False
            return
        try:
            p.save()
            self.status = 'Cambios guardados'
        except OSError:
            self.status = 'Sin guardar en disco. Cambios solo para esta sesión.'

    def handle(self,events,screen,canvas):
        paused = self.active
        if self.capture and len(self.pad.pressed)==1:
            self.change(key=next(iter(self.pad.pressed)))
        for event in events:
            if event.type==pg.KEYDOWN and event.key==pg.K_ESCAPE:
                if self.capture:
                    self.capture = False
                else:
                    self.active = not self.active
                    self.index = 0
                return True
            if not self.active or self.capture:
                continue
            if event.type==pg.KEYDOWN:
                if event.key in (pg.K_UP,pg.K_DOWN):
                    self.index = (self.index+(1 if event.key==pg.K_DOWN else -1))%len(self.rows)
                elif event.key in (pg.K_LEFT,pg.K_RIGHT):
                    self.change(1 if event.key==pg.K_RIGHT else -1)
                elif event.key==pg.K_RETURN:
                    self.change()
            if event.type==pg.MOUSEBUTTONDOWN and event.button==1:
                x = event.pos[0]*720//screen.get_width()
                y = event.pos[1]*405//screen.get_height()
                for i,box in enumerate(self.boxes):
                    if box.collidepoint(x,y):
                        self.index = i
                        step = -1 if x<box.left+25 else 1 if x>=box.right-25 else 0
                        self.change(step if i<len(DEFAULT)+2 else 0)
                        break
        return paused

    def draw(self,view):
        original = view.canvas
        view.canvas = pg.transform.scale(original,(720,405))
        try:
            self.draw_panel(view)
            pg.transform.scale(view.canvas,original.get_size(),original)
        finally:
            view.canvas = original

    def draw_panel(self,view):
        c = view.canvas
        dim = pg.Surface(c.get_size(),pg.SRCALPHA)
        dim.fill((9,7,22,185))
        c.blit(dim,(0,0))
        pg.draw.rect(c,INK,(204,35,312,335))
        pg.draw.rect(c,CYAN,(204,35,312,335),2)
        view.label('PAUSA   /   MANDO',218,47,CYAN)
        p = self.pad
        view.label('Conectado' if p.device else 'Sin conexión',425,47,GREEN if p.device else GOLD)
        view.label('Pulsa un botón para probarlo. Esc para volver.',218,63)
        values = [p.binds[a] for a in DEFAULT]+['Izquierdo' if p.stick=='left' else 'Derecho',f'{p.zone}%']
        for i,(box,title) in enumerate(zip(self.boxes,self.rows)):
            selected = i==self.index
            pg.draw.rect(c,(53,74,104) if selected else (40,36,59),box)
            if selected:
                pg.draw.rect(c,CYAN,box,1)
            view.label(title,243,box.y+5,WHITE if i!=len(self.rows)-2 else GREEN)
            if i<len(values):
                value = values[i]
                view.label('<',224,box.y+5,CYAN)
                view.label('>',489,box.y+5,CYAN)
                if selected and self.capture:
                    value = '...'
                view.label(value,411,box.y+5,GREEN if value in p.previous else GOLD)
        if self.capture:
            view.label('Pulsa el botón nuevo o Esc para cancelar.',218,316,GOLD)
        else:
            view.label('Clic o Enter para asignar. Flechas para ajustar.',218,316)
        view.label('Entrada: '+(' + '.join(sorted(p.previous)) or '-'),218,332,CYAN)
        view.label(self.status or 'Los botones repetidos se intercambian.',218,348)
