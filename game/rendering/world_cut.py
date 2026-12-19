"""Pixel-art effects for Mahoraga's world cut. No simulation state."""
from itertools import groupby

import pygame as pg

from game.combat.hazards import CUT_WIDTH

LIGHT = (255, 255, 240)
GOLD = (255, 202, 87)
LILAC = (221, 164, 255)
VIOLET = (145, 62, 255)
VOID = (10, 4, 24)


def star(canvas, point, radius):
    x, y = map(round, point)
    pg.draw.polygon(canvas, GOLD, [(x-radius,y), (x-1,y-1), (x,y-radius),
                                   (x+1,y-1), (x+radius,y), (x+1,y+1),
                                   (x,y+radius), (x-1,y+1)])
    pg.draw.circle(canvas, LIGHT, (x,y), 2)


def charge(canvas, origin, direction, remaining):
    forward = pg.Vector2(direction)
    side = forward.rotate(90)
    center = pg.Vector2(origin)
    tip = center + forward*115
    for sign in (-1, 1):
        offset = side * sign * (CUT_WIDTH/2)
        for d in range(24, 110, 12):
            p = center + offset + forward*d
            pg.draw.line(canvas, LILAC, p, p+forward*6)
        pg.draw.line(canvas, GOLD, tip+offset, tip+offset*.8, 2)
    pg.draw.line(canvas, VIOLET, center, tip, 3)
    pg.draw.line(canvas, LIGHT, center, tip)
    focus = center + forward*35
    pg.draw.circle(canvas, GOLD, focus, 5+remaining//2, 1)
    star(canvas, focus, max(4, 14-remaining//3))


def draw_cut(canvas, cut, tick):
    forward = pg.Vector2(cut.velocity).normalize()
    side = forward.rotate(90)
    middle = (len(cut.points)-1)/2
    # Draw each surviving strip separately so gaps in the blade stay visible.
    for alive, group in groupby(enumerate(cut.points), lambda pair: pair[1] is not None):
        if not alive:
            continue
        strip = [(i, pg.Vector2(p)) for i, p in group]
        if len(strip) == 1:
            star(canvas, strip[0][1], 4)
            continue
        for i, p in strip:
            age = (i*17+tick*2) % 43
            if i % 2:
                q = p-forward*(10+age) + side*((i%5)-2)
                color = (89, 42, 139) if age>24 else LILAC
                pg.draw.polygon(canvas, color, [q, q+side*2, q+forward*(12-age//4)])
        # The luminous leading edge sits on the collision front.
        for front, back, color in ((6,20,(70,32,124)), (4,16,VIOLET),
                                   (2,13,LILAC), (1,11,VOID), (1,3,LIGHT)):
            upper, lower = [], []
            for i, p in strip:
                width = 1-((i-middle)/middle)**2
                upper.append(p+forward*(front*width))
                lower.append(p-forward*(back*width))
            pg.draw.polygon(canvas, color, upper+lower[::-1])
        pg.draw.lines(canvas, LIGHT, False, [p for _,p in strip], 2)
        for i, p in strip:
            if i == middle:
                star(canvas, p, 10+(tick//2)%4)
            elif (i+tick//3)%11 == 0:
                star(canvas, p-forward*5, 5)
