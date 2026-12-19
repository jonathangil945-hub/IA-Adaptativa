import pygame as pg
from game.rendering.view import INK, WHITE, CYAN, GOLD, GREEN, WIDTH, HEIGHT
from game.rendering.guardian import Guardian
from game.rendering.gojo import IDLE


class Home:
    def __init__(self):
        self.index = 0
        self.axis = 0
        self.cards = [pg.Rect(10+174*i,140,166,155) for i in range(5)]
        self.cards.append(pg.Rect(10,309,862,85))
        self.title = pg.font.Font(None,60)
        self.heading = pg.font.Font(None,23)

    def handle(self,events,screen,pad,controls):
        x,y = controls.direction
        axis = x if abs(x)>abs(y) else y
        if axis and not self.axis:
            self.index = (self.index + (1 if axis>0 else -1)) % len(self.cards)
        self.axis = axis
        confirm = 'A' in pad.pressed
        for e in events:
            if e.type==pg.KEYDOWN:
                if e.key in (pg.K_LEFT,pg.K_RIGHT,pg.K_UP,pg.K_DOWN,pg.K_a,pg.K_d):
                    step = -1 if e.key in (pg.K_LEFT,pg.K_UP,pg.K_a) else 1
                    self.index = (self.index+step) % len(self.cards)
                if e.key in (pg.K_RETURN,pg.K_SPACE):
                    confirm = True
            if e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                point = (e.pos[0]*WIDTH/screen.get_width(),e.pos[1]*HEIGHT/screen.get_height())
                for i,box in enumerate(self.cards):
                    if box.collidepoint(point):
                        self.index = i
                        confirm = True
        if confirm:
            return ('duel','coop','boss','gojo','sukuna','shadows')[self.index]

    def draw(self,screen,v,menu):
        c = v.canvas
        c.blit(v.floor,(0,0))
        def center(text,y,color=WHITE,font=None,x=WIDTH//2):
            image = (font or v.font).render(text,False,color)
            c.blit(image,image.get_rect(center=(x,y)))
        center('SOUL AI',67,INK,self.title)
        center('SOUL AI',63,GOLD,self.title)
        center('ELIGE TU PARTIDA',107)
        for i,box in enumerate(self.cards):
            if i==5:
                pg.draw.rect(c,INK,box.move(0,5))
                pg.draw.rect(c,(62,18,46) if self.index==5 else (34,17,40),box)
                pg.draw.rect(c,GOLD if self.index==5 else (163,49,88),box,3)
                art = v.shadows_art
                art.halo(c,pg.Vector2(126,351),34,pg.time.get_ticks()*.02,GOLD)
                art.put(c,'idle',pg.time.get_ticks()//170%9,(126,352),1.2)
                art.put(c,'bird',pg.time.get_ticks()//130%4,(201,350),.67)
                art.put(c,'guard',0,(682,353),.94)
                v.sukuna_art.put(c,('idle',0),(756,351),scale=.95)
                center('D I E Z   S O M B R A S',335,GOLD,self.heading)
                center('Sukuna en Megumi    /    Mahoraga    /    Era Heian',357)
                center('Tres combates encadenados   ·   Arte de Arisrad',377,(255,147,173))
                continue
            color = (CYAN,GREEN,GOLD,(211,139,255),(255,95,103))[i]
            x = box.centerx
            pg.draw.rect(c,INK,box.move(0,5))
            pg.draw.rect(c,(46,47,75) if i==self.index else (28,26,46),box)
            pg.draw.rect(c,color if self.index==i else (83,80,113),box,3)
            if i==4:
                pg.draw.circle(c,(109,30,54),(x,177),32)
                v.sukuna_art.put(c,('temple',0),(x,176),scale=.33)
                v.sukuna_art.put(c,('idle',pg.time.get_ticks()//290%3),(x,185),scale=.86)
            elif i==3:
                pg.draw.circle(c,(85,61,150),(x,177),30,2)
                pose = v.gojo_art.sprite(IDLE[0])
                c.blit(pose,pose.get_rect(center=(x,177)))
            elif i==2:
                if v.guardian is None:
                    v.guardian = Guardian()
                c.blit(pg.transform.scale(v.guardian.poses[3],(36,48)),(x-18,160))
                c.blit(v.guardian.halos[3],(x-21,144))
            else:
                c.blit(v.heroes[0],(x-46,165))
                c.blit(v.heroes[1+i],(x+22,165))
                center('+' if i else 'VS',180,color,self.heading,x)
            center(('Duelo 1 contra 1','Mazmorra','Mahoraga','Satoru Gojo','Ryomen Sukuna')[i],218,color,self.heading,x)
            center(('Enfréntate a la IA','Equipo contra hordas','Tú y la IA contra el jefe','Tú y la IA contra el jefe','Era Heian · 3 fases')[i],246,WHITE,x=x)
            center(('90 segundos','Oleadas infinitas','Práctica sin oleadas','Práctica sin oleadas','Tú y tu aliada')[i],267,GOLD,x=x)
        center('Arsenal: F o stick libre   /   Dash: Shift o A   /   Jefe cada 10 oleadas',420,GOLD)
        center('Stick y A   /   Flechas y Enter   /   Clic para jugar',443)
        center('Esc   Ajustes del mando',466,CYAN)
        if menu.active:
            menu.draw(v)
        pg.transform.scale(c,screen.get_size(),screen)
        pg.display.flip()
