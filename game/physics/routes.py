"""Shortest detour around solid corners, shared by allies and monsters."""
import math
import heapq
import numpy as np


class Routes:
    def __init__(self):
        self.layout = None
        self.cache = {}

    def waypoint(self,a,p,target,key):
        if a.open_path(p,target,9.9):
            self.cache.pop(key,None)
            return target
        layout = tuple((x,y,20,20) for x,y in a.walls) + tuple(
            (b.x,b.y,b.w,b.h) for b in a.panels)
        if layout != self.layout:
            self.layout = layout
            self.cache.clear()
            self.nodes = [np.array([x+sx*(w+11),y+sy*(h+11)],float)
                          for x,y,w,h in layout for sx in (-1,1) for sy in (-1,1)
                          if a.walkable([x+sx*(w+11),y+sy*(h+11)])]
            self.edges = {}
        if key in self.cache:
            point,expiry = self.cache[key]
            if a.tick<expiry and math.dist(p,point)>2 and a.open_path(p,point,9.9):
                return point
        queue = [(math.dist(p,q)+math.dist(q,target),i,i,math.dist(p,q))
                 for i,q in enumerate(self.nodes) if a.open_path(p,q,9.9)]
        heapq.heapify(queue)
        seen = set()
        while queue:
            _,i,first,cost = heapq.heappop(queue)
            if i in seen:
                continue
            seen.add(i)
            q = self.nodes[i]
            if a.open_path(q,target,9.9):
                point = self.nodes[first]
                self.cache[key] = point,a.tick+30
                return point
            if i not in self.edges:
                self.edges[i] = [(j,math.dist(q,r)) for j,r in enumerate(self.nodes)
                                 if i!=j and a.open_path(q,r,9.9)]
            for j,d in self.edges[i]:
                if j not in seen:
                    heapq.heappush(queue,(cost+d+math.dist(self.nodes[j],target),j,first,cost+d))
        return target
