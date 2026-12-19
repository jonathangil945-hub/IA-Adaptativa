"""Directional playback of the supplied GIF atlas, loaded only by the view."""
import math
from pathlib import Path
import pygame as pg
from game.combat.hazards import LEAP_TIME, WHEEL_FLASH
from game.physics.map import WIDTH, HEIGHT
from game.rendering.world_cut import charge
from PIL import Image

SOURCE = Path(__file__).resolve().parents[2]/'assets'/'sprites'/'guardian.gif'


class Guardian:
    def __init__(self):
        self.poses = []
        self.halos = []
        self.echoes = []
        self.tint = pg.Surface((WIDTH,HEIGHT),pg.SRCALPHA)
        self.tint.fill((33,29,7,82))
        center = pg.Vector2(WIDTH//2,HEIGHT//2)
        for radius in (146,151,199,210):
            pg.draw.circle(self.tint,(189,153,73,87),center,radius,1)
        for i in range(8):
            v = pg.Vector2(1,0).rotate(i*45)
            pg.draw.line(self.tint,(168,128,61,76),center+v*52,center+v*191,4)
            pg.draw.circle(self.tint,(219,175,68,97),center+v*173,18,3)
        with Image.open(SOURCE) as atlas:
            for index in range(10):
                atlas.seek(index)
                rgba = atlas.convert('RGBA')
                sheet = pg.image.frombytes(rgba.tobytes(),rgba.size,'RGBA')
                # The large figure occupies the first 196 columns. Align its torso
                # rather than centering the long ribbons in the bounding box.
                pivot = (115,111,110,111,111,112,111,111,111,111)[index]
                body = sheet.subsurface((pivot-81,40,162,216))
                self.poses.append(pg.transform.scale(body,(54,72)))
                if index==0:
                    for top,lefts in ((42,(197,247,311,390,457,530)),
                                      (164,(196,257,310,382,452,525))):
                        for left,right in zip(lefts,lefts[1:]):
                            tile = sheet.subsurface((left,top,right-left,115))
                            body = tile.subsurface(tile.get_bounding_rect()).copy()
                            body = pg.transform.scale_by(body,.55)
                            body.fill((255,219,142,190),special_flags=pg.BLEND_RGBA_MULT)
                            self.echoes.append(body)
                    for x in (211,252,294,336,377,419,461,503):
                        halo = sheet.subsurface((x,12,30,16))
                        self.halos.append(pg.transform.scale(halo,(42,22)))

    def field(self,c,a):
        c.blit(self.tint,(0,0))
        for i in range(45):
            x = (i*79+int(16*math.sin(a.tick*.026+i)))%WIDTH
            y = HEIGHT-(i*193+a.tick*(1+i%3)//3)%HEIGHT
            pg.draw.line(c,(176,144,62) if a.phase==1 else (135,180,93),(x,y),(x+1,y-3))

    @staticmethod
    def direction(delta):
        angle = math.degrees(math.atan2(delta[1],delta[0]))%360
        for limit,index in ((12,6),(38,5),(68,4),(112,3),(142,2),(168,1),
                            (202,0),(248,9),(292,8),(338,7),(360,6)):
            if angle<limit:
                return index

    def draw(self,c,a,m):
        x,y = map(int,m.pos)
        targets = [p for i,p in enumerate(a.pos) if a.hp[i]>0]
        facing = min(targets,key=lambda p:math.dist(p,m.pos))-m.pos if targets else (0,1)
        bob = round(2*math.sin(a.tick*.09))
        pg.draw.ellipse(c,(20,15,35),(x-21,y+17,42,11))
        accent = (251,209,94) if a.phase==1 else (175,250,61)
        pg.draw.ellipse(c,accent,(x-24,y+15,48,14),1)
        if a.leap:
            y -= int(74*math.sin(math.pi*(a.leap[2]-a.tick)/LEAP_TIME))
            for j in range(1,4):
                q = pg.Vector2(x,y).lerp(pg.Vector2(a.leap[0]),j*.13)
                body = self.echoes[self.direction(facing)]
                c.blit(body,body.get_rect(center=q))
        if a.cut_warning:
            facing = a.cut_warning[0]
            charge(c,m.pos,facing,a.cut_warning[1]-a.tick)
        if a.cut_warning or a.tick<=a.slam_at:
            side = 1 if facing[0]>=0 else -1
            pg.draw.polygon(c,(255,248,205),[(x+side*13,y),(x+side*42,y-29),(x+side*19,y+4)])
        c.blit(self.poses[self.direction(facing)],(x-27,y-47+bob))
        if a.tick<a.wheel_flash:
            pg.draw.circle(c,(255,227,110),(x,y-53+bob),19,2)
        frame = ((WHEEL_FLASH+a.tick-a.wheel_flash)//4)%8 if a.tick<a.wheel_flash else (a.tick//12)%8
        c.blit(self.halos[frame],(x-21,y-64+bob))
