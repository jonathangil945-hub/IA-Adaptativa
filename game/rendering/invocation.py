"""Pixel-art shots timed to the invocation soundtrack. All poses are local sprites."""
import math
import pygame as pg
from PIL import Image
from game.rendering.guardian import SOURCE

V = pg.Vector2
BLACK = (3,5,14)
BLUE = (94,180,218)
WHITE = (235,250,255)
GOLD = (255,211,119)
CENTER = V(220,122)


def ease(x):
    x = max(0,min(1,x))
    return x*x*(3-2*x)


class Invocation:
    def __init__(self,art):
        self.art = art
        self.stage = pg.Surface((441,248))
        self.light = self.stage.copy()
        self.city = self.stage.copy()
        self.paint_city()
        self.poses = []
        with Image.open(SOURCE) as sheet:
            for i,pivot in enumerate((115,111,110,111,111,112,111,111,111,111)):
                sheet.seek(i)
                body = sheet.convert('RGBA').crop((pivot-81,40,pivot+81,256))
                self.poses.append(pg.image.frombytes(body.tobytes(),body.size,'RGBA'))
        self.wolves = []
        for i in range(4):
            wolf = art.sprite('hound',i).copy()
            # The beasts are lit from below as the seal opens.
            wolf.fill((150,183,210,0),special_flags=pg.BLEND_RGBA_ADD)
            self.wolves.append(wolf)

    def paint_city(self):
        c = self.city
        c.fill(BLACK)
        for j in range(20,0,-1):
            k = 20-j
            pg.draw.circle(c,(6+k,13+2*k,29+3*k),(220,138),j*13)
        pg.draw.circle(c,(98,151,183),(283,69),26)
        pg.draw.circle(c,(24,49,82),(274,62),29)
        for j in range(22):
            x = j*21
            h = 16+(j*37)%74 if abs(x-220)>72 else 14
            pg.draw.rect(c,(9,17,34),(x,141-h,22,h))
            for y in range(146-h,137,8):
                for dx in (3,10,16):
                    if (j*7+y+dx)%5<2:
                        pg.draw.rect(c,(49,90,121),(x+dx,y,3,3))
        pg.draw.rect(c,(13,24,41),(0,140,441,109))
        for i in range(-8,9):
            pg.draw.line(c,(26,45,64),(220+i*12,140),(220+i*77,248))
        for y in (143,149,162,185,219):
            pg.draw.line(c,(26,45,64),(0,y),(441,y))
        for i in range(-6,7):
            x = 220+i*42
            pg.draw.polygon(c,(42,65,84),[(x,174),(x+23,174),(x+23+i*19,201),(x+i*19,201)])
        for x in (62,378):
            pg.draw.line(c,BLACK,(x,154),(x,74),3)
            d = 16 if x<220 else -16
            pg.draw.line(c,BLACK,(x,74),(x+d,71),3)
            pg.draw.circle(c,BLUE,(x+d,73),3)
            pg.draw.circle(c,WHITE,(x+d,73),1)

    def sign(self,t):
        c = self.stage
        # Draw the close-up on a coarser grid than the distant street.
        lift = round(15*ease((t-10)/52))
        def shape(color,points):
            pg.draw.polygon(c,color,[(220+2*x,112+2*y) for x,y in points])
        shape(BLACK,[(-95,76),(-77,43),(-42,27),(-29,0),(29,0),(42,27),(77,43),(95,76)])
        shape(BLACK,[(-8,-48),(8,-48),(8,-18),(-8,-18)])
        for side in (-1,1):
            def half(color,points):
                shape(color,[(side*x,y) for x,y in points])
            half((31,43,69),[(0,57),(39,25),(69,40),(39,35),(76,49),(90,75),(0,75)])
            half((67,82,107),[(26,30),(39,22),(72,42),(43,30),(22,53)])
            half((111,90,99),[(0,-33),(34,-24),(30,13),(19,29),(0,40)])
            half((174,135,130),[(0,-23),(24,-16),(21,17),(0,36)])
            half((87,70,91),[(2,0),(24,-6),(18,12),(8,9)])
            half(BLACK,[(3,4),(26,-4),(19,6),(10,8)])
            half((161,205,223),[(5,4),(21,0),(17,5),(11,6)])
            half((30,67,110),[(10,3),(16,1),(15,6),(11,6)])
            half(BLACK,[(10,10),(22,6),(17,11)])
            half(BLACK,[(22,13),(28,8),(18,22)])
            half(BLACK,[(0,-38),(12,-54),(16,-43),(30,-51),(26,-40),
                        (45,-43),(36,-31),(53,-28),(39,-19),(49,-12),
                        (32,-9),(29,14),(22,-15),(16,-4),(14,-17),(5,6),(0,-12)])
            half((24,38,63),[(4,-29),(14,-40),(11,-28),(28,-36),(20,-25),
                               (36,-28),(25,-21),(29,-10),(18,-23),(7,-15)])
            half((55,78,104),[(24,-34),(38,-39),(27,-31)])
        shape((74,65,79),[(0,6),(-4,16),(2,18)])
        shape(BLACK,[(-7,23),(9,21),(5,24)])
        for side in (-1,1):
            x = side*(22-lift//2)
            y = 45-lift+(7 if side<0 else -4)
            def hand(color,points):
                shape(color,[(x+side*u,y+v) for u,v in points])
            hand(BLACK,[(-18,50),(-18,0),(-11,-11),(4,-15),(17,-8),(20,8),(29,43)])
            hand((102,80,91),[(-15,50),(-15,1),(-9,-10),(4,-12),(15,-6),(17,9),(25,43)])
            hand((170,133,127),[(-14,46),(-14,0),(-6,-9),(13,-5),(11,10),(3,15),(9,40)])
            for j in range(4):
                h = j*5-8
                hand((93,73,88),[(-13,h),(-5,h-3),(11,h),(11,h+2),(-4,h)])
                hand((228,177,149),[(-12,h+1),(-6,h),(-9,h+3),(-13,h+3)])
            hand((195,151,139),[(-16,-4),(-10,-8),(-4,3),(-8,9),(-15,4)])
            hand((64,54,75),[(-14,19),(18,13),(19,17),(-13,23)])
        pg.transform.scale(pg.transform.scale(c,(221,124)),c.get_size(),c)

    def eyes(self,t):
        # A hard cut to the eyes under the fringe on the second phrase.
        c = self.stage
        c.fill((53,63,86))
        for sign in (-1,1):
            def shape(color,points):
                pg.draw.polygon(c,color,[(220+sign*x,y) for x,y in points])
            shape((81,97,120),[(0,93),(182,61),(151,172),(41,183),(13,145)])
            shape(BLACK,[(16,134),(148,74),(125,133),(76,149)])
            shape((168,205,227),[(26,134),(135,91),(118,129),(78,142)])
            x = 220+sign*78
            for r,color in ((23,BLACK),(20,BLUE),(15,(39,106,160)),(8,BLACK)):
                pg.draw.circle(c,color,(x,118),r)
            pg.draw.rect(c,WHITE,(x-11,110,7,5))
            shape(BLACK,[(13,135),(144,81),(156,63),(63,94)])
            shape((20,26,44),[(32,147),(90,157),(128,143),(89,166)])
            shape(BLACK,[(115,158),(128,146),(108,183)])
            for j in range(6):
                x0 = j*37
                shape((5,9,22),[(x0-27,17),(x0+45,17),(x0-9,110+33*math.sin(j*4))])
                shape((18,29,50),[(x0+13,26),(x0+23,27),(x0-6,84)])
        h = int(72-31*ease((t-74)/26)+30*ease((t-115)/20))
        pg.draw.rect(c,BLACK,(0,0,441,h))
        pg.draw.rect(c,BLACK,(0,248-h,441,h))

    def alley(self,t):
        c = self.stage
        c.blit(self.city,(0,0))
        if t<75:
            self.sign(t)
            return
        if t<135:
            self.eyes(t)
            return
        spread = ease((t-145)/122)
        r = 17+int(215*spread)
        pg.draw.ellipse(c,BLACK,(220-r,182-r*.17,r*2,r*.34))
        for j in range(4):
            w = int(r*((t+32*j)%128)/128)
            pg.draw.ellipse(c,(43,80,114),(220-w,182-w*.16,w*2,w*.32),1)
        for sign in (-1,1):
            for j in range(4):
                age = t-193-40*j
                if age<0:
                    continue
                x = 220+sign*(43+49*j)
                y = 184+6*j
                self.art.put(c,'pool',min(4,age//11),V(x,y),.85+.25*j,sign<0)
                wolf = self.wolves[(t//9+j)%4]
                wolf = pg.transform.scale_by(wolf,.71+j*.16)
                if sign>0:
                    wolf = pg.transform.flip(wolf,True,False)
                height = int(wolf.get_height()*ease(age/38))
                c.blit(wolf,(x-wolf.get_width()//2,y-height),(0,0,wolf.get_width(),height))
        self.art.put(c,'sign',1,(220,157),1.08)
        if t>355:
            # Shadows sweep inward on the low drum hit.
            for j in range(25):
                h = int(249*ease((t-355-j%5*5)/80))
                pg.draw.rect(c,BLACK,(j*18,248-h,19,h))

    def reveal(self,t):
        c = self.stage
        c.fill(BLACK)
        rise = ease((t-439)/126)
        release = ease((t-919)/48)
        zoom = 1+.38*ease((t-630)/260)+.38*release
        shake = max(0,1-abs(t-962)/32)
        p = V(220+round(5*shake*math.sin(t*4)),201+round(4*shake*math.cos(t*2)))
        for i in range(19,0,-1):
            v = (19-i)*rise
            pg.draw.circle(c,(3+int(v),5+int(v*2.6),14+int(v*3.3)),(220,129),i*11)
        for j in range(52):
            angle = j*137.5+t*.017
            d = V(1,0).rotate(angle)
            r = 29+(j*61+t*(1 if t<930 else 4))%234
            pg.draw.line(c,(31,57,78),CENTER+d*r,CENTER+d*(r+5+j%31))
        pg.draw.ellipse(c,(1,2,8),(37,176,366,52))
        for j in range(5):
            r = 38+(j*28+t*2)%140
            pg.draw.ellipse(c,(51,98,134),(220-r,201-r*.14,2*r,r*.28),1)
        # The camera tracks the shoulders as the body rises from the floor.
        feet = p+V(0,(zoom-1)*126)
        height = round(154*zoom*rise)
        wheel = feet-V(0,height+9)
        if rise>.12:
            self.art.halo(c,wheel,round(35*zoom),t*.53,(168,130,68))
        if t<570:
            body = self.art.sprite('summon',min(3,int(rise*4)))
            body = pg.transform.scale_by(body,2.1)
        else:
            pose = max(0,3-int((t-570)/37))
            if t>735:
                pose = min(3,(t-735)//48)
            body = pg.transform.scale_by(self.poses[pose],.76*zoom)
        box = body.get_rect(midtop=(feet.x,feet.y-height))
        c.blit(body,box,(0,0,box.width,height))
        if t<585:
            for sign in (-1,1):
                self.art.put(c,'pool',min(5,(t-430)//26),p+V(sign*65,8),1.24,sign<0)
            self.art.put(c,'pool',1,p+V(0,13),1.5)
        if t>=535 and t<970:
            # Tightening bands split at the name, leaving ragged ends.
            for j in range(12):
                u = ease((t-535-j*8)/58)
                slope = (1 if j%2 else -1)*(.18+.06*(j%5))
                y = box.top+zoom*(26+j*8)
                for sign in (-1,1):
                    x = sign*225
                    end = sign*(225*(1-u)+248*release)
                    pg.draw.line(c,(61,88,111),(220+x,y+x*slope),(220+end,y+end*slope))
                    if u==1:
                        a = V(220+sign*(33*zoom+215*release),y+sign*33*zoom*slope)
                        b = V(220+end,y+end*slope)
                        pg.draw.line(c,(112,130,148),a,b,6)
                        pg.draw.line(c,(221,234,224),a,b,4)
        if t>927:
            for j in range(55):
                d = V(1,0).rotate(j*137+t*.18)
                r = release*(40+j*9)+(t-927)*.4
                q = CENTER+d*r
                pg.draw.line(c,GOLD if j%3 else WHITE,q,q+d*(j%15+3),2)
        if t>972:
            # Push into the front-facing pose and open the jaw with the roar.
            u = ease((t-972)/44)
            x = 220+round(3*u*math.sin(t*2))
            y = box.top+round(47*zoom)
            h = round(2+u*10)
            pg.draw.ellipse(c,BLACK,(x-9,y-h//2,18,h+3))
            for j in range(-3,4):
                pg.draw.line(c,WHITE,(x+2*j,y-h//2+1),(x+2*j,y-h//2+2+j%2))
            if u>.4:
                pg.draw.line(c,(128,55,81),(x-4,y+h//2),(x+4,y+h//2))
            w = int(441-217*u)
            crop = c.subsurface((x-w//2,round(23*u),w,round(w*248/441))).copy()
            pg.transform.scale(crop,c.get_size(),c)

    def draw(self,canvas,t):
        c = self.stage
        if t<435:
            self.alley(t)
        else:
            self.reveal(t)
        for j in range(44):
            x = (j*89+t//3)%441
            y = 248-(j*57+t*(j%3+1)//2)%248
            if not 75<=t<135:
                pg.draw.line(c,GOLD if t>900 else BLUE,(x,y),(x+1,y-2))
        flash = max(0,1-abs(t-488)/8,1-abs(t-955)/12)
        if flash:
            self.light.fill((int(213*flash),int(232*flash),int(255*flash)))
            c.blit(self.light,(0,0),special_flags=pg.BLEND_RGB_ADD)
        for y in (0,232):
            pg.draw.rect(c,(1,2,7),(0,y,441,16))
        pg.transform.scale(c,canvas.get_size(),canvas)

