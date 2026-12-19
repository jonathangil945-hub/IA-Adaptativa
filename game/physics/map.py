from random import Random

WIDTH, HEIGHT = 882, 496
SIZE = 40
# Each block fits an isolated 80x80 cell. Even inflated by the
# actor radius, blocks leave a connected network of open corridors.
CELLS = [(x, y) for x in range(160, WIDTH-100, 80) for y in range(50, HEIGHT-40, 80)]


def layout(rng: Random):
    return rng.sample(CELLS, 7)


def free(x, y, walls, radius=10):
    return (12 <= x <= WIDTH-12 and 28 <= y <= HEIGHT-12 and
            all(abs(x-u) >= 20+radius or abs(y-v) >= 20+radius for u, v in walls))


def intersects(a, b, u, v, half_w, half_h, radius=3):
    """Sweep a segment against an expanded rectangle."""
    x, y = a
    dx, dy = b-a
    lo, hi = 0., 1.
    for offset,speed,r in ((u-x,dx,half_w+radius),(v-y,dy,half_h+radius)):
        if speed == 0:
            if abs(offset) > r:
                return False
        else:
            t,s = (offset-r)/speed,(offset+r)/speed
            lo,hi = max(lo,min(t,s)),min(hi,max(t,s))
            if lo > hi:
                return False
    return True


def clear(a, b, walls, radius=3):
    return not any(intersects(a,b,u,v,20,20,radius) for u,v in walls)
