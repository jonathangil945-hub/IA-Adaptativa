"""Sprite coordinates on JustOruma's supplied Gojo sheet."""
import math
from functools import lru_cache
from game.rendering import gojo_atlas as art
from game.physics.map import WIDTH, HEIGHT
from pathlib import Path
import pygame as pg

from game.combat.gojo import CASTS, TELEPORT_TICKS

COLORS = {'blue':(61,181,255),'red':(255,70,100),'punch':(255,191,88),
          'void':(174,114,255),'purple':(241,80,255),'infinity':(81,255,255),
          'heal':(100,255,148),'blink':(201,218,255),'dive':(255,149,62)}
LABELS = {
    'blue': ('Azul','Escapa de la atracción'),
    'red': ('Rojo','Sal del área de repulsión'),
    'purple': ('Púrpura','¡Muévete de lado! Atraviesa muros'),
    'void': ('Vacío Infinito','Sal del dominio antes del cierre'),
    'punch': ('Golpe','Aléjate de Gojo'),
    'dive': ('Impacto aéreo','¡Sal del círculo naranja!'),
    'heal': ('Técnica inversa','Regenera 300 HP'),
    'blink': ('Teletransporte','Vigila el punto de llegada')
}

COLORS.update(barrage=(127,207,255),reversal=(255,86,129))
LABELS.update(barrage=('Ráfaga de patadas','¡Tres impactos! Aléjate'),
              reversal=('Rojo aéreo','Sal del círculo carmesí'))
IDLE, ORB, SHOT, BURST = art.IDLE, art.ORB, art.SHOT, art.BURST


class GojoArt:
    def __init__(self):
        root = Path(__file__).resolve().parents[2]
        path = root/'posibles diseños'/'dmkq1yv-05108ed2-6847-4abc-a7aa-86e3f3b0ec72.png'
        self.sheet = pg.image.load(str(path)).convert()
        self.key = self.sheet.get_at((100,150))
        self.layer = pg.Surface((WIDTH,HEIGHT),pg.SRCALPHA)
        self.space = self.layer.copy()
        self.space.fill((10,24,89,59))
        for i in range(56):
            x,y = (i*173)%WIDTH,(i*93)%HEIGHT
            pg.draw.line(self.space,(109,150,232,70),(x,y),(x+10,y-10))
        self.font = pg.font.Font(None,20)

    @lru_cache(maxsize=640)
    def sprite(self,box,flip=False):
        x,y,r,b = box
        frame = self.sheet.subsurface((x,y,r-x,b-y)).copy()
        frame.set_colorkey(self.key)
        frame = frame.subsurface(frame.get_bounding_rect()).copy()
        return pg.transform.flip(frame,True,False) if flip else frame

    def put(self,c,box,p,flip=False,angle=0,scale=1,feet=False):
        sprite = self.sprite(box,flip)
        if scale!=1:
            sprite = pg.transform.scale_by(sprite,scale)
        if angle:
            sprite = pg.transform.rotate(sprite,angle)
        rect = sprite.get_rect()
        if feet:
            rect.midbottom = p
        else:
            rect.center = p
        c.blit(sprite,rect)

    def field(self,c,a):
        g = a.gojo
        c.blit(self.space,(0,0))
        for i in range(32):
            x,y = (i*317+int(6*math.sin(i+a.tick*.025)))%WIDTH,(i*179-a.tick//2)%HEIGHT
            pg.draw.circle(c,(84,126,191) if i%3 else (124,207,255),(x,y),1)
        if g.skill!='void':
            return
        age = a.tick-g.release
        r = round(g.zone.radius)
        p = pg.Vector2(g.center)
        t = a.tick
        power = min(1,(t-g.start)/CASTS['void'][0])
        self.layer.fill((2,2,28,int(power*136)))
        for k in range(10):
            pg.draw.circle(self.layer,(12,9,42+4*k,round(100+135*power)),p,r-k*15)
        pg.draw.circle(self.layer,(1,2,17,245),p,60)
        c.blit(self.layer,(0,0))
        # An accretion disk curves around the dark center. Leave terrain legible.
        for i in range(118):
            v = pg.Vector2(1,0).rotate(i*137.51+t*.22)
            d = 56+(i*41+t*(1+i%3))%(r-70)
            color = ((64,81,171),(172,161,255),(71,200,255),(227,245,255))[i%4]
            pg.draw.line(c,color,p+v*d,p+v*(d+int(power*10)),1+i%2)
        for k in range(9):
            pts = []
            for j in range(101):
                u = math.tau*j/100
                dx = (r-24-k*5)*math.cos(u)
                dy = (16+2*k)*math.sin(u)
                dy += math.copysign(max(0,1-(dx/68)**2)**.5*43,dy)
                pts.append(p+pg.Vector2(dx,dy).rotate(-17))
            pg.draw.lines(c,((43,117,244),(218,225,255),(137,86,245))[k%3],False,pts,1)
        for n in range(4):
            pg.draw.circle(c,((57,89,215),(157,90,255),(114,215,255),(246,252,255))[n],p,61-2*n,2)
        pg.draw.circle(c,(7,6,29),p,54)
        pg.draw.circle(c,(170,108,255),p,r,3)
        pg.draw.circle(c,(190,240,255),p,r-5,1)
        if age<0:
            pg.draw.circle(c,(255,255,255),p,round(r*(1-power)),2)
        for i in range(24):
            v = pg.Vector2(1,0).rotate(i*15+t*.6)
            pg.draw.line(c,(214,250,255),p+v*(r-11),p+v*r,2)

    def purple(self,c,g,pos,ratio,age):
        axis = pg.Vector2(g.axis)
        side = axis.rotate(90)
        angle = -axis.as_polar()[1]
        if age<0:
            radius = CASTS['purple'][1]
            for d in (-radius,0,radius):
                start = pos+side*d
                pg.draw.line(c,COLORS['purple'],start,start+axis*1100,1 if d else 2)
            if .32<=ratio<.69:
                self.put(c,art.at(art.MERGE,(ratio-.32)/.37),pos+axis*44)
            if ratio>=.69:
                self.put(c,art.at(ORB,(ratio-.69)/.31),pos+axis*46)
            return art.at(art.FUSION+art.RELEASE,ratio)
        if age<9:
            self.put(c,art.at(art.RECOIL,age/9),pos+axis*40,angle=angle)
        self.put(c,SHOT[(age//3)%4],g.center,angle=angle)
        return art.RELEASE[-1]

    def move(self,c,a,m,pos):
        g = a.gojo
        skill = g.skill
        if not skill:
            if a.tick<40:
                return art.at(art.VARIANTS+art.IDLE,a.tick/40)
            if g.shield:
                return art.INFINITY[(a.tick//3)%len(art.INFINITY)]
            return art.WALK[(a.tick//4)%4]
        age = a.tick-g.release
        elapsed = a.tick-g.start
        delay,_,duration = CASTS[skill]
        t = min(1,elapsed/delay)
        u = max(0,age/duration)
        side = g.facing
        if skill=='purple':
            return self.purple(c,g,pos,t,age)
        if skill=='heal':
            return art.at(art.HEAL,t)
        if skill=='void':
            if age>=0:
                self.put(c,art.at(art.WIND,u),pos+(0,14),scale=1.4)
            return art.at(art.VOID,t)
        if skill=='blue':
            self.put(c,art.at(art.BLUE,elapsed/(delay+duration)),g.center,scale=1.6)
            if age>=0:
                for j in range(8):
                    v = pg.Vector2(1,0).rotate(a.tick*5+45*j)
                    pg.draw.line(c,(60,213,255),g.center+v*72,g.center+v.rotate(16)*53,2)
            return art.at(art.BLUE_CAST,t)
        if skill in ('red','reversal'):
            if age>=0:
                self.put(c,art.at(art.RED,u),g.center,scale=1.7)
                pg.draw.circle(c,(255,177,160),g.center,round(g.zone.radius*min(1,u*2)),2)
            if skill=='red':
                if age<0 and t>.48:
                    point = m.pos+(g.center-m.pos)*((t-.48)/.52)
                    self.put(c,art.at(art.RED_TRAIL,(t-.48)/.52),point,angle=-pg.Vector2(g.axis).as_polar()[1])
                return art.at(art.RED_CAST,elapsed/(delay+duration))
            if age<0:
                pos.y -= round(54*math.sin(math.pi*t))
                self.put(c,art.at(art.PULSE,t),g.center,scale=2)
            return art.at(art.REVERSE,t)
        if skill=='blink':
            pg.draw.circle(c,COLORS[skill],g.center,17,2)
            if age<0:
                return art.at(art.BLINK,t)
            self.put(c,art.at(art.SPEED,u),g.origin)
            return art.at(art.RETURN,1-u)
        if skill=='punch':
            return art.at(art.PUNCH,t)
        if skill=='barrage':
            if elapsed<TELEPORT_TICKS:
                self.put(c,art.at(art.AFTER,elapsed/TELEPORT_TICKS),g.center)
                return art.at(art.RUN,elapsed/TELEPORT_TICKS)
            if age>=0:
                self.put(c,art.at(art.AIRWAVE,(age%12)/12),pos+(side*46,0),side<0)
            return art.at(art.COMBO+art.KICK,(elapsed-TELEPORT_TICKS)/(delay+duration-TELEPORT_TICKS))
        if elapsed<TELEPORT_TICKS:
            return art.at(art.FADE,elapsed/TELEPORT_TICKS)
        if age<0:
            pos.y -= round(min(68,max(0,pos.y-60))*min(1,-age/13)**2)
            flight = (elapsed-TELEPORT_TICKS)/(delay-TELEPORT_TICKS)
            self.put(c,art.at(art.ICE,flight),g.origin)
            return art.at(art.AIR,flight)
        for d in (-1,1):
            self.put(c,art.at(art.IMPACT,u),pos+(d*30,15),feet=True)
        pg.draw.circle(c,(255,236,158),g.center,round(g.zone.radius*u),3)
        return art.PUNCH[-1]

    def draw(self,c,a,m):
        g = a.gojo
        pos = pg.Vector2(m.pos)
        pg.draw.ellipse(c,(13,9,31),(pos.x-18,pos.y+8,36,9))
        frame = self.move(c,a,m,pos)
        if g.burst:
            p,t = g.burst
            if a.tick-t<24:
                self.put(c,BURST[(a.tick-t)//4],p)
        if g.shield:
            core = pos+(0,-8)
            pg.draw.circle(c,COLORS['infinity'],core,36,1)
            for k in range(3):
                pts = [core+pg.Vector2(42*math.cos(j*.13),17*math.sin(j*.13)).rotate(k*60+a.tick*1.6)
                       for j in range(49)]
                pg.draw.lines(c,((86,160,255),(86,226,255),(183,159,255))[k],True,pts)
                pg.draw.circle(c,(232,249,255),pts[(a.tick+k*15)%49],2)
        if a.tick-g.broken_at<15:
            self.put(c,art.at(art.HURT,(a.tick-g.broken_at)/15),pos+(0,14),feet=True)
        else:
            self.put(c,frame,pos+(0,14),g.facing<0,scale=1.12,feet=True)

    def panel(self,c,a):
        self.put(c,art.PORTRAIT,(WIDTH//2-146,58),scale=.84)
        if a.tick<40:
            self.put(c,art.BUST,(WIDTH-75,118),scale=.65)
        if a.tick-a.gojo.enraged_at<63:
            x = WIDTH-61 if a.pos[0,0]<WIDTH/2 else 61
            self.put(c,art.FULL,(x,180),scale=.56)
            title = self.font.render('SEIS OJOS',False,(131,238,255),(9,12,36))
            c.blit(title,title.get_rect(center=(x,302)))

    def finish(self,c,a):
        if a.boss:
            self.put(c,art.BADGE,(WIDTH//2-48,161))
            self.put(c,art.WIN[pg.time.get_ticks()//125%len(art.WIN)],(WIDTH//2+34,161),scale=1.55)
        else:
            self.put(c,art.HURT[-1],(WIDTH//2,175),scale=1.55)
