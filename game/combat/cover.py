from dataclasses import dataclass
from game.physics.map import WIDTH, HEIGHT, intersects

DEPLOY = 108
START = 3
MAX_PACKS = 5
MAX_PANELS = 2*START + MAX_PACKS


@dataclass
class Panel:
    x: int
    y: int
    w: int  # half extents
    h: int
    hp: int = 100

    def overlaps(self, p, w, h):
        return abs(p[0]-self.x)<self.w+w and abs(p[1]-self.y)<self.h+h

    def blocks(self, p, q, radius=3):
        return intersects(p,q,self.x,self.y,self.w,self.h,radius)


def placement(p, target):
    dx,dy = target-p
    length = max(abs(dx),abs(dy))
    if length < 46:
        return None
    w,h = (4,24) if abs(dx)>=abs(dy) else (24,4)
    x,y = p+(target-p)*(30/length)
    # Leave walkable lanes around both ends, even near the arena border.
    x = min(WIDTH-25-w,max(25+w,round(x)))
    y = min(HEIGHT-25-h,max(41+h,round(y)))
    panel = Panel(x,y,w,h)
    return panel if panel.blocks(p,target) else None
