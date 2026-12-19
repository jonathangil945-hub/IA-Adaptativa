"""Arisrad's Megumi vessel sheet and the Eight-Handled Sword ritual."""
import math
from pathlib import Path
import numpy as np
import pygame as pg
from game.rendering.sukuna_atlas import Atlas,row
from game.combat.shadows import ARTS, RETURN
from game.rendering.invocation import Invocation
from game.physics.map import WIDTH, HEIGHT

GOLD = (255,200,103)
ROSE = (255,57,113)
ICE = (120,231,254)
PEARL = (255,242,222)
DARK = (11,8,24)
V = pg.Vector2
FRAMES = {
    'idle':row(123,204,60,100,144,187,244,298,355,411,468,523),
    'jump':row(109,205,568,615,680,739,786,831,873,926),
    'slice':row(245,318,60,96,131,177,218),
    'blade':row(222,317,222,257,299,371,469),
    'combo':row(247,321,465,507,558,618,668,721,780,831,878,928),
    'fist':row(273,323,937,1054),
    'cross':row(364,429,62,110,163,212),
    'spark':row(329,419,217,249,326,405,485,576),
    'kick':row(365,429,569,608,665,727,777,826,877,925)+row(451,523,126,183,224,284,352),
    'hurt':row(548,632,60,107,149,212,256,316,362,425),
    'pierce':row(665,738,57,111,168,213),
    'ray':row(690,715,213,354,505,679,773,868),
    'shrine':row(797,875,62,101,145,185,226,267),
    'temple':row(745,878,294,416),
    'mesh':row(782,871,489,535,609,683,758,834),
    'pool':row(927,1040,65,133,202,292,386,477,568),
    'nue':row(1110,1185,61,96,136),
    'bird':row(1068,1176,160,248,360,469,587),
    'bolt':row(968,1196,601,691,766,857,931,989),
    'dogs':row(1212,1280,57,98,145),
    'hound':row(1212,1283,224,295,360,449,530),
    'deer':row(1353,1420,60,104,147),
    'stag':row(1320,1420,183,274,365),
    'heal':row(1348,1391,370,408,445,480,516,554),
    'ox':row(1444,1510,59,103,158),
    'bull':row(1446,1510,197,284,379,525,632,733,837,950),
    'sign':row(1597,1668,78,117,159),
    'wheel':row(1608,1656,182,231),
    'summon':[(243,1535,322,1612),(334,1555,427,1650),(438,1600,526,1668),(563,1590,630,1668)],
    'guard':row(1705,1809,58,128,204)+row(1706,1810,267,339,413)+row(1718,1811,573,655,742,836),
    'arc':row(1716,1810,420,474,526,557),
    'wake':row(1730,1801,850,1008),
}


class ShadowArt(Atlas):
    frames = FRAMES
    matte_threshold = 6
    matte_gain = 23

    def __init__(self):
        path = Path(__file__).resolve().parents[2]/'posibles diseños'/'dhfkki5-9c736cb3-9f6c-441c-8a94-1951ba2d0c78.jpg'
        self.sheet = pg.image.load(str(path)).convert()
        self.key = np.array(self.sheet.get_at((52,110))[:3],dtype=np.int16)
        self.large = pg.font.Font(None,45)
        self.medium = pg.font.Font(None,23)
        self.small = pg.font.Font(None,17)
        self.layer = pg.Surface((WIDTH,HEIGHT),pg.SRCALPHA)
        self.invocation = None

    def put(self,c,name,n,pos,scale=1,flip=False,angle=0):
        image = self.sprite(name,int(n)%len(self.frames[name]),flip)
        if scale!=1:
            image = pg.transform.scale_by(image,scale)
        if angle:
            image = pg.transform.rotate(image,angle)
        box = image.get_rect()
        if name=='pool':
            box.midbottom = pos
        else:
            box.center = pos
        c.blit(image,box)

    def text(self,c,msg,y,color,font):
        image = font.render(msg,True,color)
        c.blit(image,image.get_rect(center=(WIDTH//2,y)))

    def halo(self,c,p,r,t,color):
        for k in (1,.94,.38):
            pg.draw.circle(c,color,p,round(r*k),1)
        for j in range(8):
            d = V(1,0).rotate(j*45+t)
            side = d.rotate(90)
            pg.draw.line(c,color,p+d*r*.38,p+d*r,2)
            pg.draw.polygon(c,color,[p+d*r*1.12,p+d*r+side*r*.04,p+d*r*.89,p+d*r-side*r*.04])
            pg.draw.circle(c,GOLD,p+d*r,max(2,int(r*.04)),1)

    def field(self,c,a):
        s = a.shadows
        layer = self.layer
        layer.fill((23,1,38,83))
        self.halo(layer,V(WIDTH/2,HEIGHT/2),184,a.tick*.07,(106,56,126,83))
        color = (199,114,255) if s.skill=='nue' else ICE if s.skill=='shrine' else ROSE
        shown = set()
        for z in s.marks:
            if a.tick>=z.ends or tuple(z.pos) in shown:
                continue
            shown.add(tuple(z.pos))
            p = V(z.pos)
            r = z.radius
            left = max(0,z.starts-a.tick)
            glow = (*color,55 if left else 154)
            if z.axes:
                for axis in z.axes:
                    d = V(axis)*1100
                    side = V(axis).rotate(90)*r
                    pg.draw.polygon(layer,glow,[p-d-side,p+d-side,p+d+side,p-d+side])
                    for sign in (-1,1):
                        q = p+sign*side
                        pg.draw.line(layer,color,q-d,q+d,2)
                    pg.draw.line(layer,PEARL,p-d,p+d,1 if left else 5)
            else:
                pg.draw.circle(layer,glow,p,r)
                pg.draw.circle(layer,color,p,r,2)
                pg.draw.circle(layer,PEARL,p,int(r*min(1,left/(s.release-s.start))),1)
                for j in range(8):
                    d = V(1,0).rotate(j*45+a.tick)
                    pg.draw.line(layer,color,p+d*(r-7),p+d*(r+5),2)
        c.blit(layer,(0,0))

    def draw(self,c,a,m):
        s,t = a.shadows,a.tick
        p = V(m.pos)
        pg.draw.ellipse(c,DARK,(p.x-26,p.y+10,52,14))
        self.put(c,'pool',t//8%4,p+V(0,18),.62)
        k = s.skill
        if not k:
            pose = 'hurt' if t-s.hurt<6 else 'idle'
            self.put(c,pose,0 if pose=='hurt' else t//7%9,p,1.15,s.facing<0)
            return
        age = t-s.start
        hit = t-s.release
        q = V(s.center)
        d = V(s.direction)
        angle = -d.as_polar()[1]
        n = min(len(FRAMES[k])-1,age*len(FRAMES[k])//(s.end-s.start))
        if k in ('nue','dogs','ox','deer'):
            self.put(c,'pool',min(5,age//5),p+V(0,18),1.1)
        if k=='nue':
            self.put(c,'bird',age//5,p+V(0,-62 if p.y>110 else 66),1.25,s.facing<0)
            for z in s.marks:
                self.put(c,'bolt',4 if hit<0 else min(4,hit//4),V(z.pos)-V(0,99))
        elif k=='deer':
            self.put(c,'stag',age//12,p+V(-s.facing*51,-21),1.1,s.facing<0)
            for j in range(5):
                self.put(c,'heal',age//5+j,p+V(37*math.sin(j*5+age*.05),25-(age+j*17)%95))
        elif k=='ox':
            self.put(c,'bull',age//4,q+d*hit*9,1.25,s.facing>0)
        elif k=='dogs':
            for j,z in enumerate(s.marks):
                f = max(0,min(1.15,1+(t-z.starts)/30))
                dest = V(z.pos)
                self.put(c,'hound',age//4,p.lerp(dest,min(1,f))+V(0,(-1)**j*32*math.sin(f*math.pi)),1.3,dest.x<p.x)
        elif k=='shrine':
            self.put(c,'temple',0,q-V(0,45),1.6)
            if hit>=0:
                self.put(c,'mesh',hit//4,q,3.6)
        elif k in ('kick','combo') and -15<hit<0:
            p = p.lerp(q,(hit+15)/15)
            p.y -= 50*math.sin(-hit*math.pi/15)
            self.put(c,'jump',(hit+15)//2,p,1.15,s.facing<0)
            return
        if hit>=0 and k in ('pierce','slice','cross'):
            for axis in s.marks[0].axes:
                direction = V(axis)
                for j in range(-5,6):
                    point = q+direction*(j*98+hit*3)
                    if k=='pierce':
                        self.put(c,'ray',min(4,hit//4),point,1.2,angle=angle)
                    else:
                        self.put(c,'spark' if k=='cross' else 'blade',min(3,hit//3),point,1.35,angle=-45-direction.as_polar()[1])
        if k=='combo' and hit>=0:
            self.put(c,'fist',0,p+d*30,angle=angle)
        if 0<=t-s.flare<12 and k in ('combo','kick','dogs','ox','nue'):
            burst = t-s.flare
            for mark in s.marks:
                if mark.starts!=s.flare:
                    continue
                for j in range(14):
                    ray = V(1,0).rotate(j*360/14+burst*2)
                    radius = (10+burst*5)*(1 if j%2 else .73)
                    point = V(mark.pos)+ray*radius
                    pg.draw.line(c,PEARL if j%2 else ROSE,point,point+ray*(12-burst),2)
        self.put(c,k,n,p,1.15,s.facing<0)

    def hud(self,c,a):
        s = a.shadows
        pg.draw.rect(c,DARK,(296,24,290,55))
        self.text(c,f'SUKUNA   /   DIEZ SOMBRAS  {a.phase}     {a.boss.hp} HP',37,PEARL,self.small)
        pg.draw.rect(c,(78,31,64),(307,48,268,4))
        pg.draw.rect(c,ROSE,(307,48,round(268*a.boss.hp/a.boss.maximum),4))
        label = ARTS[s.skill][0] if s.skill else 'Megumi Fushiguro'
        if s.skill=='deer':
            label += '   /   250 de daño interrumpe'
        self.text(c,label,65,GOLD,self.small)

    def ritual(self,c,a):
        t = a.tick-a.interlude
        if a.chapter==1:
            if self.invocation is None:
                self.invocation = Invocation(self)
            self.invocation.draw(c,t)
            return
        duration = RETURN
        p = V(WIDTH/2,227)
        color = ROSE
        c.fill(DARK)
        for j in range(40,0,-1):
            f = (40-j)/40
            pg.draw.circle(c,(11+int(69*f),8+int(13*f),24+int(31*f)),p,j*11)
        for j in range(56):
            x = (j*199+t//3)%WIDTH
            y = 413-(j*127+t*(1+j%3))%348
            pg.draw.line(c,color,(x,y),(x+1,y-2-j%6))
        for r in range(7):
            w = 120+((t*3+54*r)%378)
            pg.draw.ellipse(c,(94,44,72),(p.x-w,318-w*.085,2*w,w*.17),1)
        self.halo(c,p,128+6*math.sin(t*.05),t*.46,color)
        self.halo(c,p,99,-t*.2,(168,72,82))
        pg.draw.ellipse(c,(7,5,15),(296,290,290,57))
        self.put(c,'pool',min(3,t//24),p+V(0,98),1.45)
        self.put(c,'idle',min(8,t//13),p+V(0,10),2.8)
        for j in range(5):
            d = V(1,0).rotate(72*j+t)
            self.put(c,'spark',t//5%4,p+d*max(15,175-t),1.1,angle=j*72)
        title = 'La encarnación'
        pg.draw.rect(c,(6,4,12),(0,0,WIDTH,57))
        pg.draw.rect(c,(6,4,12),(0,389,WIDTH,110))
        self.text(c,'D I E Z    S O M B R A S     /     I I I',31,color,self.medium)
        self.text(c,title,425,PEARL,self.large)
        pg.draw.line(c,(82,47,62),(245,466),(637,466))
        pg.draw.line(c,color,(245,466),(245+392*t/duration,466),2)
        flash = max(0,1-abs(t-duration)/10)
        if flash:
            self.layer.fill((*PEARL,int(220*flash)))
            c.blit(self.layer,(0,0))

