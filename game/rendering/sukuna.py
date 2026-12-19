"""Heian encounter presentation. Frame choice is driven by the simulation clock."""
import math
import pygame as pg
from game.combat.sukuna import MOVES, INTRO, HP
from game.physics.map import WIDTH, HEIGHT
from game.rendering.sukuna_atlas import Atlas, FRAMES

RED = (255,61,82)
GOLD = (255,193,97)
PAPER = (255,234,203)
INK = (22,10,22)
LABELS = {
    'awakening': ('Encarnación','Prepárate para el combate'),
    'rush': ('Asalto','Sal del círculo'),
    'split': ('Desmantelar','Esquiva o busca cobertura'),
    'cleave': ('Hendir','Castiga el escudo activo'),
    'bolt': ('Kamutoke','Separa los rayos'),
    'flash': ('Destello negro','Evita el impacto'),
    'web': ('Telaraña','Sal de la cruz'),
    'world': ('Corte del mundo','Atraviesa muros'),
    'shrine': ('Santuario Malevolente','Huye del dominio'),
    'furnace': ('Horno divino','Escapa de la explosión'),
    'quake': ('Ruptura','Vigila las dos marcas'),
    'flurry': ('Ráfaga','Tres golpes seguidos')
}


def seq(name,t):
    return name,min(len(FRAMES[name])-1,max(0,int(t*len(FRAMES[name]))))


def chain(names,t):
    index = max(0,int(t*sum(len(FRAMES[name]) for name in names)))
    for name in names:
        if index<len(FRAMES[name]):
            return name,index
        index -= len(FRAMES[name])
    return names[-1],-1


class SukunaArt(Atlas):
    def __init__(self):
        super().__init__()
        self.small = pg.font.Font(None,17)
        self.large = pg.font.Font(None,27)
        self.tint = pg.Surface((WIDTH,HEIGHT),pg.SRCALPHA)
        self.tint.fill((52,2,17,84))
        self.layer = self.tint.copy()
        # Inlaid brass and red lacquer. Keep the darkest values on the floor.
        center = (WIDTH//2,HEIGHT//2)
        for r in (114,119,186,193,209,211):
            pg.draw.circle(self.tint,(106,46,46,106),center,r,1)
        for i in range(48):
            v = pg.Vector2(1,0).rotate(i*7.5)
            pg.draw.line(self.tint,(178,80,46,122),center+v*194,center+v*208,1 if i%4 else 3)
            if not i%4:
                side = v.rotate(90)
                pg.draw.polygon(self.tint,(156,46,46,115),
                    [center+v*132,center+v*159+side*6,center+v*184,center+v*159-side*6])
        for x in (9,WIDTH-10):
            for y in range(68,HEIGHT-44,36):
                pg.draw.polygon(self.tint,(214,82,41,122),[(x,y-9),(x+3,y),(x,y+9),(x-3,y)])

    def put(self,c,frame,p,feet=False,flip=False,angle=0,scale=1):
        image = self.sprite(*frame,flip)
        if scale!=1:
            image = pg.transform.scale_by(image,scale)
        if angle:
            image = pg.transform.rotate(image,angle)
        box = image.get_rect()
        if feet:
            box.midbottom = p
        else:
            box.center = p
        c.blit(image,box)

    def label(self,c,text,p,color=PAPER,big=False):
        image = (self.large if big else self.small).render(text,False,color)
        c.blit(image,image.get_rect(center=p))

    def field(self,c,a):
        s = a.sukuna
        c.blit(self.tint,(0,0))
        t = a.tick
        # Ember trails rise behind the warning layer.
        for j in range(36+12*a.phase):
            x = (j*131+int(10*math.sin(j+t*.022)))%WIDTH
            y = HEIGHT-(j*107+t*(1+j%3)//3)%HEIGHT
            pg.draw.line(c,(153+18*(j%5),45+j%60,39),(x,y),(x-1,y+2+j%3))
        if not s.skill or s.awakening:
            return
        age = t-s.release
        if s.skill=='shrine':
            self.domain(c,a,age)
        if 0<=t-s.flare<7:
            intensity = (7-(t-s.flare))*6
            self.layer.fill((255,83,28,intensity))
            c.blit(self.layer,(0,0))
        layer = self.layer
        layer.fill((0,0,0,0))
        if age<0:
            for direction in s.volley:
                v = pg.Vector2(direction)
                p = pg.Vector2(s.origin)
                pg.draw.line(layer,(*PAPER,154),p+v*31,p+v*62,1)
                pg.draw.circle(layer,RED,p+v*62,2)
        for z in s.marks:
            left = z.starts-t
            color = GOLD if s.skill in ('bolt','furnace') else RED
            if left<0 and s.skill not in ('flurry','shrine'):
                continue
            ratio = max(0,left/(z.starts-s.start))
            r = z.radius
            p = pg.Vector2(z.pos)
            if z.axes:
                for axis in z.axes:
                    u = pg.Vector2(axis)*1100
                    side = pg.Vector2(-axis[1],axis[0])*r
                    pg.draw.polygon(layer,(*color,66),[p-u-side,p+u-side,p+u+side,p-u+side])
                    for d in (side,-side):
                        pg.draw.line(layer,(*color,235),p-u+d,p+u+d,2)
                        pg.draw.line(layer,(*PAPER,160),p-u+d*ratio,p+u+d*ratio,1)
            else:
                pg.draw.circle(layer,(*color,46),p,r)
                pg.draw.circle(layer,(*color,250),p,r,2)
                if left>0:
                    pg.draw.circle(layer,(*PAPER,200),p,round(r*ratio),1)
                for k in range(12):
                    v = pg.Vector2(1,0).rotate(k*30+t*1.25)
                    pg.draw.line(layer,color,p+v*(r-6),p+v*(r+2),2)
        c.blit(layer,(0,0))

    def domain(self,c,a,age):
        s = a.sukuna
        p = pg.Vector2(s.center)
        self.layer.fill((40,0,6,126))
        delay,_,radius,_ = MOVES['shrine']
        pg.draw.circle(self.layer,(110,0,12,122),p,round(radius))
        for k in range(28):
            v = pg.Vector2(1,0).rotate(k*360/28+age*.15)
            pg.draw.line(self.layer,(246,28,37,65),p+v*(radius*.58),p+v*(radius-3),2)
        c.blit(self.layer,(0,0))
        base = (min(WIDTH-105,max(105,p.x)),min(HEIGHT-12,max(277,p.y+34)))
        if a.phase==3:
            self.put(c,seq('aberration',(age+delay)/(delay-9)),base,True)
            for sign in (-1,1):
                self.put(c,('smoke',((age+delay)//6)%10),(base[0]+sign*100,base[1]),True)
        else:
            self.put(c,('temple',0),base,True)
        if age<0:
            self.put(c,('domain',int(age>-48)),(WIDTH//2,139))
            self.put(c,seq('swirl',(age+delay)/delay),p)
        else:
            for k in range(22):
                v = pg.Vector2(1,0).rotate(k*137+age*.9)
                q = p+v*(37+(k*53+age)%int(radius-58))
                self.put(c,('stars',((age+k*9)//3)%5),q,scale=.58)

    def intro(self,c,a,m):
        t = a.tick-a.sukuna.start
        x,y = map(int,m.pos)
        if t<48:
            self.put(c,seq('ice',t/48),(x,y-48))
        if t<92:
            self.put(c,seq('vessel',t/92),(x,y+14),True)
            if 20<=t<56:
                self.put(c,seq('relic',(t-20)/36),(x-24,y-126+(t-20)*2))
            if t>=56:
                self.put(c,seq('charge',(t-56)/36),(x,y-42),True)
        else:
            self.put(c,seq('incarnation',(t-92)/(INTRO-92)),(x,y+14),True)
        # A short title card leaves the playable area visible.
        if 10<=t<136:
            pg.draw.rect(c,INK,(18,85,272,74))
            pg.draw.rect(c,RED,(18,85,3,74))
            self.put(c,('banner',0),(155,111),scale=.56)
            self.label(c,'EL REY DE LAS MALDICIONES',(155,143),GOLD)
            if t<88:
                self.put(c,('duel',0),(122,218),scale=.61)
                self.put(c,('signature',0),(260,218),scale=.44)

    def attack(self,c,a,m):
        s = a.sukuna
        key = s.skill
        p = pg.Vector2(s.center)
        age = a.tick-s.release
        delay,duration,_,_ = MOVES[key]
        t = max(0,min(1,1+age/delay))
        u = max(0,age/duration)
        # The blink and jump take 14 frames. Pause the underlying combo there.
        combo = (age+delay-(14 if age>=0 else 0))/(delay+duration-14)
        angle = -pg.Vector2(s.axis).as_polar()[1]
        if key in ('rush','flash','cleave','flurry'):
            if -14<=age<-7:
                return seq('dash',(age+14)/7),0
            if -7<=age<0:
                return seq('leap',(age+7)/7),24
        if key=='rush':
            if age>=0:
                self.put(c,seq('cross',u),p)
            return chain(('rush','kick'),combo),0
        if key=='cleave':
            if age>=0:
                self.put(c,seq('cuts',u),p)
            return chain(('cleave','grab','palm'),combo),0
        if key=='flurry':
            if age>=0:
                effect = ('aircut',0) if age<5 else ('dart',0) if 14<=age<19 else seq('cut',(age%14)/14)
                self.put(c,effect,p+pg.Vector2(23,-18).rotate(age*12))
            return chain(('rise','air','drop','land'),combo),round(34*math.sin(math.pi*u))
        if key=='flash':
            if age>=0:
                self.put(c,seq('black',u),p)
                self.put(c,seq('sparks',u),p+pg.Vector2(0,-28))
            return seq('flash',t),0
        if key in ('world','web','split'):
            if age>=0:
                for v in s.marks[0].axes:
                    axis = pg.Vector2(v)
                    if key=='world':
                        side = axis.rotate(90)
                        for width,color in ((26,(95,15,34)),(13,RED),(6,PAPER)):
                            pg.draw.line(c,color,p-axis*1100,p+axis*1100,max(1,round(width*(1-u))))
                        for i in range(36):
                            q = p+axis*(i*38-670)+side*((i*13%27-13)*u*4)
                            pg.draw.line(c,RED if i%2 else PAPER,q,q+axis*19,2)
                        self.put(c,seq('wave',u),m.pos+s.axis*(u*1060),angle=angle)
                        continue
                    for k in (-4,-3,-2,-1,0,1,2,3,4):
                        q = p+axis*(k*140+u*90)
                        pg.draw.line(c,PAPER,q-axis*72,q+axis*72,max(1,int(8*(1-u))))
                        if key=='web':
                            self.put(c,seq('mesh',u),q)
                        else:
                            self.put(c,('lines',0),q,angle=angle)
            if key=='world':
                if age<0:
                    self.put(c,seq('glyph',t),(m.pos[0]+52,m.pos[1]-40))
                else:
                    self.put(c,seq('wake',u),p)
                return chain(('chant','chant','world'),(age+delay)/(delay+duration)),0
            if key=='web':
                self.put(c,seq('mesh',t),p)
                return seq('web',t),0
            if age>=0:
                self.put(c,seq('diagonal',u),p)
                self.put(c,('down',0),p)
            return chain(('split','triple','swing'),(age+delay)/(delay+duration)),0
        if key in ('bolt','quake'):
            for z in s.marks:
                dt = a.tick-z.starts
                if dt>=0:
                    if key=='bolt':
                        self.put(c,seq('lightning',dt/18),z.pos,True)
                    else:
                        self.put(c,seq('spikes',dt/19),z.pos,True)
            if key=='quake' and age>=0:
                self.put(c,('eruption',0),m.pos,True)
            return seq(key,t),0
        if key=='shrine':
            return seq('shrine',t),0
        if key=='furnace':
            if -24<=age<0:
                self.put(c,seq('embers',(age+24)/24),m.pos+42*s.axis,angle=angle)
                q = m.pos+(s.center-m.pos)*(age+24)/24
                self.put(c,('arrow',age%3),q,angle=angle,scale=1.6)
            if age>=0:
                self.put(c,seq('blast',u),p+pg.Vector2(0,48),True)
            return chain(('bow','furnace'),t),0
        return ('idle',0),0

    def draw(self,c,a,m):
        s = a.sukuna
        if s.awakening:
            self.intro(c,a,m)
            return
        x,y = map(int,m.pos)
        pg.draw.ellipse(c,INK,(x-23,y+7,46,11))
        if s.skill:
            frame,lift = self.attack(c,a,m)
        else:
            frame,lift = ('move' if a.tick%20<12 else 'idle',a.tick//4%3),0
        if 0<=a.tick-s.last_hit<4 and not s.skill:
            frame = ('hurt',a.tick//4%4)
        if 0<=a.tick-s.stagger<21:
            frame = ('hurt',(a.tick-s.stagger)//3)
        self.put(c,frame,(x,y+14-lift),True,s.facing<0,scale=1.16)

    def hud(self,c,a):
        s = a.sukuna
        x = WIDTH//2
        pg.draw.polygon(c,INK,[(x-165,23),(x+165,23),(x+154,84),(x-154,84)])
        pg.draw.line(c,RED,(x-164,23),(x+164,23),2)
        self.put(c,('seal',0),(x-140,46),scale=.65)
        self.label(c,'RYOMEN SUKUNA   /   '+('I','II','III')[a.phase-1],(x-28,36),GOLD)
        self.label(c,f'{a.boss.hp} HP',(x+101,36))
        pg.draw.rect(c,(84,34,47),(x-117,46,257,7))
        pg.draw.rect(c,RED,(x-117,46,round(257*a.boss.hp/HP),7))
        for threshold in (.32,.68):
            pg.draw.rect(c,INK,(x-117+round(257*threshold),45,2,9))
        name,hint = LABELS.get(s.skill,('Era Heian','Ataca ahora'))
        if 0<=a.tick-s.stagger<21:
            name,hint = 'Guardia rota','¡Ataca!'
        self.label(c,name+'  ·  '+hint,(x,68))
