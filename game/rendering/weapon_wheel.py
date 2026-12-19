import math
import pygame as pg
from game.combat.arsenal import RELICS, SWORD
from game.combat.state import FPS
from game.physics.map import WIDTH, HEIGHT


CENTER = pg.Vector2(WIDTH//2,HEIGHT//2)
STEP = 360/len(RELICS)
WHITE = (247,249,255)
INK = (13,13,29)


def radial(angle,r):
    return CENTER + pg.Vector2(0,-r).rotate(angle)


def emblem(c,key,p,color):
    x,y = map(round,p)
    if key==SWORD:
        pg.draw.polygon(c,WHITE,[(x-7,y+3),(x+9,y-13),(x+14,y-14),(x+13,y-8),(x-3,y+7)])
        pg.draw.line(c,color,(x-10,y),(x,y+10),4)
        pg.draw.line(c,color,(x-5,y+5),(x-12,y+12),3)
        return
    for offset in ((0,),(-7,0,7),(-14,-7,0,7,14),(0,),(-7,7))[key]:
        q = (x+offset,y+abs(offset)//2)
        r = (8,3,3,7,6)[key]
        if key in (1,3):
            pg.draw.polygon(c,color,[(q[0]-r,q[1]),(q[0]-r-6,q[1]+12),(q[0]+r,q[1])])
        pg.draw.circle(c,color,q,r)
        pg.draw.circle(c,WHITE,(q[0]-1,q[1]-1),max(1,r//2))
    if key==0:
        pg.draw.circle(c,color,(x,y),13,1)


class WeaponWheel:
    def __init__(self):
        self.active = False
        self.wait_center = False
        self.by_stick = False
        self.title = pg.font.Font(None,30)
        self.overlay = pg.Surface((WIDTH,HEIGHT),pg.SRCALPHA)
        self.overlay.set_alpha(185)

    def aim(self,vector):
        angle = math.degrees(math.atan2(vector[0],-vector[1]))
        self.key = math.floor(angle/STEP+.5)%len(RELICS)

    def handle(self,events,screen,pad,controls,a):
        keys = [e.key for e in events if e.type==pg.KEYDOWN]
        centered = not any(controls.aim)
        if centered:
            self.wait_center = False
        # Keep the last deliberate direction while the stick springs back.
        tilted = not self.wait_center and math.hypot(*controls.aim)>=32767*.55
        opening = pg.K_f in keys or controls.gear==36
        if not self.active:
            if not (opening or tilted) or a.hp[0]<=0:
                return False
            self.active = True
            self.by_stick = tilted
            self.key = a.gear[0][0]
            self.current = self.key
            self.immune = getattr(a,'immune',())
            if tilted:
                self.aim(controls.aim)
            return True
        if pg.K_ESCAPE in keys or 'B' in pad.pressed or any(
                e.type==pg.MOUSEBUTTONDOWN and e.button==3 for e in events):
            self.active = False
            self.wait_center = not centered
            return True
        if tilted:
            self.by_stick = True
            self.aim(controls.aim)
        if self.by_stick:
            if centered:
                if getattr(pad,'device',True) is not None:
                    a.select_weapon(0,self.key)
                self.active = False
            return True
        confirm = opening or 'A' in pad.pressed or pg.K_RETURN in keys
        for e in events:
            step = 0
            if e.type==pg.KEYDOWN:
                if e.key in (pg.K_LEFT,pg.K_UP):
                    step = -1
                elif e.key in (pg.K_RIGHT,pg.K_DOWN):
                    step = 1
                elif pg.K_1<=e.key<pg.K_1+len(RELICS):
                    self.key = e.key-pg.K_1
                    confirm = True
            elif e.type==pg.MOUSEWHEEL:
                step = -e.y
            elif e.type in (pg.MOUSEMOTION,pg.MOUSEBUTTONDOWN):
                delta = pg.Vector2(e.pos[0]*WIDTH/screen.get_width(),
                                   e.pos[1]*HEIGHT/screen.get_height())-CENTER
                if delta.length()>32:
                    self.aim(delta)
                if e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                    confirm = True
            self.key = (self.key+step)%len(RELICS)
        if confirm:
            a.select_weapon(0,self.key)
            self.active = False
        return True

    def draw(self,v):
        c = self.overlay
        c.fill((0,0,0,0))
        def label(text,p,color=WHITE,font=None):
            sprite = (font or v.font).render(text,False,color)
            c.blit(sprite,sprite.get_rect(center=p))
        pg.draw.circle(c,INK,CENTER,195)
        for i,relic in enumerate(RELICS):
            angle = i*STEP
            arc = [angle+(n/30-.5)*(STEP-1.5) for n in range(31)]
            selected = i==self.key
            fill = tuple(26+n//4 for n in relic.color) if selected else (40,42,65)
            pg.draw.polygon(c,fill,[radial(t,188) for t in arc]+[radial(t,93) for t in reversed(arc)])
            if selected or i==self.current:
                pg.draw.lines(c,relic.color,False,[radial(t,190) for t in arc],4 if selected else 2)
            p = radial(angle,140)
            emblem(c,i,p-(0,8),relic.color)
            label(f'{i+1}  {relic.name}',p+(0,15))
            if i in self.immune:
                label('INMUNE',p+(0,30),(255,129,122))
        item = RELICS[self.key]
        pg.draw.rect(c,INK,(WIDTH//2-133,21,266,24))
        label('ARSENAL',CENTER-(0,216))
        label(item.name,CENTER-(0,39),item.color,self.title)
        label(item.style,CENTER-(0,15))
        label(f'Daño {item.damage}   /   {item.delay/FPS:.2f} s',CENTER+(0,7))
        status = 'Jefe inmune' if self.key in self.immune else 'Equipada' if self.key==self.current else 'Equipar'
        label(status,CENTER+(0,39),item.color)
        label('Suelta el stick para equipar   /   B cancelar' if self.by_stick else
              'Mueve el stick libre   /   B cancelar' if v.gamepad else
              'Ratón o flechas   /   Clic o Enter para equipar   /   Esc para volver',CENTER+(0,215))
        v.canvas.blit(c,(0,0))
