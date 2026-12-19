import pygame as pg
from game.gamepad import DEFAULT
from game.rendering.guardian import Guardian
from game.rendering.sukuna import SukunaArt
from game.rendering.shadows import ShadowArt
from game.rendering.gojo import GojoArt, COLORS as GOJO_COLORS, LABELS, CASTS
from game.rendering.gojo import ORB, SHOT, BURST
from game.combat.ultimate import CAPACITY
from game.combat.gojo import INFINITY_HP,VULNERABLE
from game.rendering.world_cut import draw_cut
from game.combat.hazards import ADAPT_STEP, FireRing, RING_WARNING, POISON_WARNING, ring_directions, LEAP_TIME, SLAM_TIME
from game.engine.dungeon import HOSTILE, REVIVE
from game.combat.arsenal import RELICS, SWORD
from game.engine.arena import LIMIT, FPS, WIDTH, HEIGHT
from game.combat.state import KINDS, RECOVERY

INK = (20,17,35)
WHITE = (255,241,209)
CYAN = (90,232,255)
GREEN = (102,227,143)
GOLD = (255,202,99)
COLORS = [(255,186,63),CYAN,(255,96,98),(255,139,54),GREEN,WHITE,(160,130,255)]
ICONS = ['III','>>','X','!!','+','H','E']
SPRITE = [
    '   ######   ',
    '  #aaaaaa#  ',
    ' #aawwaaaa# ',
    ' #aaaaaaaa# ',
    ' #a######a# ',
    ' #a#w##w#a# ',
    ' #a######a# ',
    '  #bbbbbb#  ',
    ' #aaayyaaa# ',
    ' #abyyyyba# ',
    ' #bbayyabb# ',
    '  ########  ',
    '  #bb##bb#  ',
    '  ####  ####',
]


class View:
    def __init__(self):
        self.until = 0
        self.guardian = None
        self._sukuna_art = None
        self.shadows_art = ShadowArt()
        self.gojo_art = GojoArt()
        self.gamepad = False
        self.binds = DEFAULT
        self.notice = ''
        self.canvas = pg.Surface((WIDTH,HEIGHT))
        self.font = pg.font.Font(None,16)
        self.floor = self.canvas.copy()
        self.floor.fill(INK)
        for y in range(24,HEIGHT,24):
            for x in range(0,WIDTH,24):
                tone = (x//24+y//24)%2*4
                pg.draw.rect(self.floor,(42+tone,39+tone,61+tone),(x,y,23,23))
                pg.draw.line(self.floor,(57,53,76),(x+1,y),(x+21,y))
        self.heroes = []
        for base,dark in [((53,157,242),(43,81,169)),((240,73,99),(149,43,84)),(GREEN,(24,116,100))]:
            sprite = pg.Surface((24,28),pg.SRCALPHA)
            palette = {'#':INK,'a':base,'b':dark,'w':WHITE,'y':(255,194,84)}
            for y,row in enumerate(SPRITE):
                for x,key in enumerate(row):
                    if key in palette:
                        pg.draw.rect(sprite,palette[key],(2*x,2*y,2,2))
            self.heroes.append(sprite)

    def label(self,text,x,y,color=WHITE):
        self.canvas.blit(self.font.render(text,False,color),(x,y))

    @property
    def sukuna_art(self):
        if self._sukuna_art is None:
            self._sukuna_art = SukunaArt()
        return self._sukuna_art

    def purple_effects(self,a):
        c = self.canvas
        u = a.ultimate
        for q in u.orbs:
            frame = self.gojo_art.sprite(ORB[(a.tick//6)%len(ORB)])
            pg.draw.circle(c,INK,q,14)
            pg.draw.circle(c,(220,133,255),q,14+(a.tick//8)%3,1)
            c.blit(pg.transform.scale(frame,(24,24)),(int(q[0])-12,int(q[1])-12))
        for shot in u.shots:
            frame = self.gojo_art.sprite(SHOT[(a.tick//3)%len(SHOT)])
            angle = pg.Vector2(shot.velocity).as_polar()[1]
            sprite = pg.transform.rotate(frame,-angle)
            pg.draw.circle(c,CYAN if shot.owner==0 else GREEN,shot.pos,37,2)
            c.blit(sprite,sprite.get_rect(center=shot.pos))
        for p,t in u.bursts:
            frame = self.gojo_art.sprite(BURST[(a.tick-t)//4])
            c.blit(frame,frame.get_rect(center=p))

    def ultimate_bars(self,a):
        key = self.binds['ultimate'] if self.gamepad else 'G'
        for i,count in enumerate(a.ultimate.charge):
            x = WIDTH-163 if i else 5
            ready = count==CAPACITY
            pg.draw.rect(self.canvas,INK,(x,22,158,29))
            title = 'IA' if i else f'TÚ [{key}]'
            status = 'LISTA' if ready else f'{count}/{CAPACITY}'
            self.label(f'{title}  Púrpura  {status}',x+5,24,GOLD if ready else WHITE)
            for n in range(CAPACITY):
                color = (230,118,255) if n<count else (68,48,95)
                left = n*148//CAPACITY
                right = (n+1)*148//CAPACITY
                pg.draw.rect(self.canvas,color,(x+5+left,40,right-left-3,6))

    def monsters(self,a):
        for m in a.monsters:
            if m.kind=='boss':
                if a.shadows:
                    self.shadows_art.draw(self.canvas,a,m)
                    continue
                if a.sukuna:
                    self.sukuna_art.draw(self.canvas,a,m)
                    continue
                if a.gojo:
                    self.gojo_art.draw(self.canvas,a,m)
                    continue
                if self.guardian is None:
                    self.guardian = Guardian()
                self.guardian.draw(self.canvas,a,m)
                continue
            x,y = map(int,m.pos)
            bob = (a.tick//10)%2
            pg.draw.ellipse(self.canvas,INK,(x-12,y+5,24,8))
            palette = {'#':INK,'v':(149,73,190),'l':(214,126,251),'e':GOLD,'w':WHITE}
            scale = 2
            if m.kind=='poison':
                palette.update(v=(61,153,58),l=(171,250,53),e=WHITE)
                pg.draw.circle(self.canvas,GREEN,(x+5,y-21),2)
            elif m.kind=='blast':
                palette.update(v=(205,38,73),l=(255,104,112),e=WHITE)
                self.label('!',x-2,y-29,GOLD)
            if m.ranged:
                palette.update(v=(199,66,38),l=(255,156,62),e=WHITE)
                pg.draw.circle(self.canvas,GOLD if m.cooldown<=30 else INK,(x,y-23),4)
                self.canvas.fill(COLORS[3],(x-2,y-25,4,4))
            for row,line in enumerate(('#        #','vl      lv',' vvvvvvvv ',
                                       ' vllllllv ','vvvvvvvvvv','v#ee##ee#v',
                                       'vv######vv','vv#w##w#vv',' vvvvvvvv ','  vv  vv  ')):
                for col,k in enumerate(line):
                    if k in palette:
                        self.canvas.fill(palette[k],(x+(col-5)*scale,y-1+(row-5)*scale+bob,scale,scale))
            self.canvas.fill(INK,(x-11,y-17,22,4))
            self.canvas.fill(COLORS[2],(x-10,y-16,round(20*m.hp/m.maximum),2))

    def warn_fire_ring(self,c,a):
        remaining = a.next_fire_ring-a.tick
        if not 0<remaining<=RING_WARNING:
            return
        for direction in ring_directions(a):
            p = a.boss.pos+direction*(43+remaining*.8)
            pg.draw.circle(c,(241,68,22),p,3)
            pg.draw.circle(c,(255,223,88),p,1)

    def draw(self,screen,a,finished,mode,menu=None):
        c = self.canvas
        c.blit(self.floor,(0,0))
        rect = pg.draw.rect
        if a.cooperative:
            if a.shadows:
                self.shadows_art.field(c,a)
            elif a.sukuna and a.boss:
                self.sukuna_art.field(c,a)
            elif a.boss and a.gojo:
                self.gojo_art.field(c,a)
            elif a.boss:
                if self.guardian is None:
                    self.guardian = Guardian()
                self.guardian.field(c,a)
            for z in a.zones:
                if z.kind in ('void','shadow') or (a.sukuna and z in a.sukuna.marks):
                    continue
                warning = z.starts>a.tick
                color = (255,63,82) if z.kind=='blast' else (152,250,62)
                if z.kind in ('slam','landing'):
                    color = GOLD
                color = GOJO_COLORS.get(z.kind,color)
                r = round(z.radius)
                layer = pg.Surface((2*r+2,2*r+2),pg.SRCALPHA)
                pg.draw.circle(layer,(*color,35 if warning else 118),(r,r),r)
                pg.draw.circle(layer,(*color,220),(r,r),r,2)
                if warning:
                    duration = CASTS[z.kind][0] if z.kind in CASTS else {'blast':42,'landing':LEAP_TIME,'slam':SLAM_TIME}.get(z.kind,FPS)
                    if z.kind=='poison' and (a.gojo or a.sukuna):
                        duration = POISON_WARNING
                    left = min(1,(z.starts-a.tick)/duration)
                    pg.draw.circle(layer,WHITE,(r,r),int(r*left),1)
                elif z.kind in ('blast','slam','landing'):
                    pg.draw.circle(layer,GOLD,(r,r),r,7)
                c.blit(layer,(int(z.pos[0])-r,int(z.pos[1])-r))
                if z.kind=='poison':
                    for i in range(8):
                        v = pg.Vector2(1,0).rotate(i*137+a.tick)
                        q = pg.Vector2(z.pos)+v*(r*(.36+.07*i))
                        pg.draw.circle(c,(192,255,98),q,2+(i+a.tick//6)%4,1)
        for x,y in a.walls:
            rect(c,INK,(x-20,y-20,40,42))
            rect(c,(66,57,88),(x-18,y-17,36,35))
            for row in range(3):
                for col in range(2):
                    box = (x-18+col*18,y-18+row*10,17,9)
                    rect(c,(107,96,132),box)
                    rect(c,(151,136,167),(*box[:2],17,2))
            rect(c,(173,140,99),(x-15,y+13,30,2))
        for p in a.packs:
            x,y = map(int,p)
            rect(c,INK,(x-12,y-11,24,23))
            rect(c,GOLD,(x-11,y-10,22,21),1)
            self.label('+' if self.gamepad else 'C+',x-5 if self.gamepad else x-9,y-5,GOLD)
        for b in a.panels:
            box = pg.Rect(b.x-b.w,b.y-b.h,2*b.w,2*b.h)
            rect(c,INK,box.inflate(4,4))
            rect(c,(102,71,56),box)
            rect(c,GOLD,box,1)
            for d in range(-16,24,8):
                if b.w<b.h:
                    rect(c,GOLD,(box.left,b.y+d,8,1))
                else:
                    rect(c,GOLD,(b.x+d,box.top,1,8))
            rect(c,INK,(b.x-13,box.top-7,26,5))
            rect(c,GREEN if b.hp>30 else COLORS[2],(b.x-12,box.top-6,round(24*b.hp/100),3))
        for p,k in a.items:
            x,y = map(int,p)
            n = KINDS.index(k)
            rect(c,INK,(x-10,y-10,20,20))
            rect(c,COLORS[n],(x-9,y-9,18,18),2)
            self.label(ICONS[n],x-5,y-5,COLORS[n])
        if a.cooperative:
            self.monsters(a)
            if a.boss and (a.gojo or a.sukuna):
                self.warn_fire_ring(c,a)
            self.purple_effects(a)
            for cut in a.cuts:
                draw_cut(c,cut,a.tick)
        for p,r,t in a.slashes:
            age = a.tick-t
            pg.draw.circle(c,GOLD,p,r,max(1,5-age//2))
            pg.draw.circle(c,WHITE,p,max(1,r-20+age*2),1)
        for i,p in enumerate(a.pos):
            x,y = map(int,p)
            f = a.players[i]
            if a.cooperative and not a.hp[i]:
                pg.draw.circle(c,INK,(x,y),14)
                rect(c,GOLD,(x-3,y-9,6,18))
                rect(c,GOLD,(x-9,y-3,18,6))
                rect(c,INK,(x-18,y-21,36,6))
                rect(c,GREEN,(x-17,y-20,int(34*a.progress[i]/REVIVE),4))
                continue
            pg.draw.ellipse(c,INK,(x-12,y+6,24,9))
            c.blit(self.heroes[2 if a.cooperative and i else i],(x-12,y-14))
            if a.cooperative and a.grace[i]:
                pg.draw.circle(c,GOLD,(x,y),16,1)
            rect(c,RELICS[a.gear[i][0]].color,(x+7,y,6,6))
            if f.active:
                pg.draw.circle(c,CYAN,(x,y),17,2)
                pg.draw.circle(c,WHITE,(x-10,y-12),2)
            rect(c,INK,(x-16,y-22,32,5))
            rect(c,GREEN,(x-15,y-21,round(a.hp[i]*.3),3))
            if a.cooperative:
                remaining = max(0,a.dash_ready[i]-a.tick)
                rect(c,INK,(x-16,y-26,32,4))
                rect(c,CYAN,(x-15,y-25,30-30*remaining//a.dash_cooldown,2))
            for n,(k,t) in enumerate(f.effects):
                idx = KINDS.index(k)
                self.label(ICONS[idx],min(x,WIDTH-70)+n*12,y+12,COLORS[idx])
        for p,velocity,owner,damage,*source in a.bullets:
            if owner==HOSTILE:
                if a.cooperative and a.sukuna and not (source and isinstance(source[0],FireRing)):
                    self.sukuna_art.put(c,('dart',0),p,angle=-pg.Vector2(velocity).as_polar()[1],scale=.48)
                    continue
                for length,size,color in ((9,3,(174,43,35)),(5,4,(244,62,20))):
                    pg.draw.circle(c,color,p-velocity*length,size)
                pg.draw.circle(c,INK,p,7,1)
                pg.draw.circle(c,(255,71,35),p,6)
                pg.draw.circle(c,GOLD,p,3)
                pg.draw.circle(c,(255,254,199),p,2)
                continue
            pg.draw.circle(c,CYAN if owner==0 else GREEN if a.cooperative else (255,119,88),p,4)
            pg.draw.circle(c,WHITE,p,2)
        f = a.players[0]
        rect(c,INK,(0,0,WIDTH,20))
        shield,pick,swap,wall,restart = (self.binds[k] for k in ('shield','pick','swap','wall','restart')) if self.gamepad else ('E','F','Q','C','R')
        self.label(f'HP {int(a.hp[0])}   {shield}',7,5)
        bar = 1-f.recovery/RECOVERY if f.recovery else f.energy/50
        rect(c,(63,54,85),(73,6,65,7))
        rect(c,CYAN if not f.recovery else COLORS[3],(73,6,int(bar*65),7))
        self.label(f'{f.recovery/FPS:.1f}s' if f.recovery else str(f.energy),144,5)
        status = f'Ola {a.wave}   {mode}' if a.cooperative else f'{(LIMIT-a.tick+59)//60}s   {mode}'
        if a.cooperative and a.boss_only:
            status = f'Diez Sombras  {a.chapter}/3' if a.chapter else 'Práctica'
        self.label(status,180,5)
        active, spare = a.gear[0]
        self.label(RELICS[active].name,320,5,RELICS[active].color)
        if active==SWORD:
            rect(c,GOLD,(320,16,int(44*(1-a.cool[0]/RELICS[SWORD].delay)),2))
        self.label('Stick libre' if self.gamepad else 'F: Armas',380,5)
        if a.tick < self.until:
            self.label(f'{wall}: {a.charges[0]}  {self.notice}',450,5,GOLD)
        else:
            hint = swap+': '+RELICS[spare].name if spare is not None else restart+': reiniciar'
            self.label(f'{wall}: Pared x{a.charges[0]}   {hint}',450,5,GOLD)
        rival = RELICS[a.gear[1][0]]
        self.label(f'IA {int(a.hp[1])}  {rival.name}',WIDTH-106,5,rival.color)
        if a.cooperative and not finished:
            self.ultimate_bars(a)
            power = a.bonuses
            self.label(f"Daño +{power['Daño']*4}  Ritmo +{power['Cadencia']*15}%  Cura +{power['Regeneración']}",607,5,GOLD)
            if a.shadows:
                self.shadows_art.hud(c,a)
            elif a.boss and a.sukuna:
                self.sukuna_art.hud(c,a)
            elif a.boss:
                x = WIDTH//2-126
                rect(c,INK,(x-3,24,258,78 if a.gojo else 57))
                name = 'SATORU GOJO' if a.gojo else 'MAHORAGA'
                self.label(f'{name}   Fase {a.phase}   {a.boss.hp}/{a.boss.maximum} HP',x+6,26,GOLD)
                rect(c,(76,40,66),(x,40,252,7))
                rect(c,COLORS[2] if a.phase==1 else GREEN,(x,40,round(252*a.boss.hp/a.boss.maximum),7))
                names = '  >  '.join(RELICS[k].name for k in a.immune)
                if not a.gojo:
                    self.label('Inmune: '+(names or 'ninguna'),x+6,51,GOLD)
                hint = f'{RELICS[active].name}   {a.adaptation.get(active,0)} / {ADAPT_STEP}'
                if active in a.immune:
                    hint = '¡Inmune! Cambia de arma'
                if a.tick<a.wheel_flash:
                    hint = 'Adaptación a '+RELICS[a.immune[-1]].name+'   +100 HP'
                if a.cut_warning:
                    hint = '¡Corte que parte el mundo!'
                if a.leap or a.tick<a.slam_at:
                    hint = '¡Sal del círculo dorado!'
                if a.gojo:
                    self.gojo_art.panel(c,a)
                    g = a.gojo
                    title,hint = LABELS.get(g.skill,('Seis Ojos','Rompe el Infinito' if g.shield else '¡Usa Púrpura ahora!'))
                    if g.shield:
                        text = f'Infinito   {g.shield}/{INFINITY_HP}'
                        fraction,color = g.shield/INFINITY_HP,CYAN
                    else:
                        left = max(0,(g.restore_at or a.tick)-a.tick)
                        text = f'Vulnerable   {left/FPS:.1f} s'
                        fraction,color = left/VULNERABLE,GOLD
                    self.label(text,x+6,81,color)
                    rect(c,(58,55,86),(x+140,84,106,7))
                    rect(c,color,(x+140,84,round(106*fraction),7))
                    if g.skill and g.release>a.tick:
                        title += f'   {(g.release-a.tick)/FPS:.1f} s'
                    if g.stun[0]>a.tick:
                        hint = 'Inmovilizado por el dominio'
                    self.label(title,x+6,51,GOJO_COLORS.get(g.skill,CYAN))
                self.label(hint,x+6,65,WHITE)
            message = f'Monstruos: {a.pending+len(a.monsters)}   /   M: inicio'
            if a.rest:
                message = f'Siguiente oleada en {(a.rest+FPS-1)//FPS} s'
                if a.phase:
                    message = f'Jefe vencido   /   Mejora de equipo: {a.last_bonus}   /   '+message
            if not a.hp[0]:
                message = 'Tu aliada va a rescatarte.' if a.rescue_allowed else 'Tu aliada está despejando la zona.'
            elif not a.hp[1]:
                message = 'Acércate a la cruz durante 2 s para rescatar a tu aliada.'
            text = self.font.render(message,False,GOLD,INK)
            c.blit(text,((WIDTH-text.get_width())//2,HEIGHT-16))
        if finished:
            result = 'Victoria' if a.hp[0]>a.hp[1] else 'Derrota' if a.hp[0]<a.hp[1] else 'Empate'
            if a.cooperative:
                result = f'Oleada {a.wave}   /   {a.kills} bajas   /   Equipo caído'
                if a.boss_only:
                    name = 'Sukuna' if a.sukuna else 'Satoru Gojo' if a.gojo else 'Mahoraga'
                    result = f'¡{name} derrotado!' if a.boss is None else 'Equipo caído'
            panel = pg.Rect(0,0,280,60)
            panel.center = c.get_rect().center
            if a.cooperative and a.gojo:
                self.gojo_art.finish(c,a)
            if a.cooperative and a.sukuna:
                if a.boss:
                    self.sukuna_art.put(c,('duel',0),(WIDTH//2,151),scale=.72)
                else:
                    self.sukuna_art.put(c,('hurt',6),(WIDTH//2,180),scale=1.6)
                self.sukuna_art.label(c,'SPRITES   /   ARISRAD',(WIDTH//2,300),GOLD)
            rect(c,INK,panel)
            rect(c,CYAN,panel,2)
            self.label(result,panel.x+32,panel.y+12)
            home = 'M o Back' if 'Back' not in self.binds.values() else 'M'
            self.label(restart+' para repetir   /   '+home+' para inicio',panel.x+32,panel.y+34)
        if a.cooperative and a.interlude is not None:
            self.shadows_art.ritual(c,a)
        if menu:
            menu.draw(self)
        pg.transform.scale(c,screen.get_size(),screen)
        pg.display.flip()
