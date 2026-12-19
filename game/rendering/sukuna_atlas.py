"""Frame atlas for Arisrad's Heian sprite sheet. Coordinates in the original JPG."""
from functools import lru_cache
from pathlib import Path
import numpy as np
import pygame as pg


def row(top,bottom,*edges):
    return [(left,top,right,bottom) for left,right in zip(edges,edges[1:])]


FRAMES = {
    'banner': [(443,15,878,83)],
    'seal': [(446,21,487,76)],
    'ice': row(136,288,58,171,288,402,518,635,755),
    'vessel': row(395,462,80,170,286,400,515,626,753,845,923,1000),
    'relic': [(330,269,354,301),(438,326,477,354),(560,355,592,393)],
    'charge': [(774,233,831,396),(941,181,990,398)],
    'incarnation': [(1021,128,1227,463)]+row(525,860,45,255,480,663,817,929,1021,1105,1173,1238),
    'idle': [(1107,786,1166,856),(1176,790,1236,857),(55,962,113,1034)],
    'move': row(961,1035,126,190,264,334),
    'leap': row(896,1006,337,383,432,479),
    'dash': row(969,1035,479,534,596,653,704,751),
    'rush': row(1073,1154,47,103,162,225,291,358,430)+row(1073,1154,482,535,602,651,697),
    'cross': row(1083,1143,699,740,809),
    'grab': row(1071,1154,822,889,965),
    'palm': row(1073,1154,992,1059,1121,1184),
    'split': row(1191,1268,44,109,170,233),
    'diagonal': [(238,1226,266,1256),(269,1180,345,1257),(322,1182,397,1258),
                 (378,1180,454,1257),(431,1172,517,1258)],
    'triple': row(1191,1268,523,582,643),
    'lines': [(645,1208,767,1258)],
    'swing': row(1191,1268,780,838,902,960),
    'down': [(963,1170,1023,1255)],
    'kick': row(1191,1268,1038,1097,1166,1239),
    'rise': row(1313,1399,52,105,164,214),
    'air': row(1293,1376,258,313,377,450,515,580,644),
    'aircut': [(645,1286,721,1373)],
    'drop': row(1293,1377,722,770,826,892,952,1018),
    'dart': [(1021,1316,1098,1352)],
    'land': row(1293,1377,1098,1158,1234),
    'flash': row(1440,1529,56,115,169,239),
    'black': row(1410,1562,252,423,601,730,875,1032),
    'sparks': [(1049,y,1229,b) for y,b in ((1419,1459),(1460,1503),(1504,1541),(1542,1572))],
    'hurt': row(1592,1690,60,114,167,230,294,355,420,499),
    'bolt': row(1758,1865,48,111,166,230,297,361,464,598),
    'lightning': row(1642,1867,602,746,900,1073,1165,1257),
    'quake': row(1940,2029,46,117,185),
    'spikes': row(1924,2032,188,249,317,388,452,526,608),
    'eruption': [(680,1917,888,2034)],
    'cleave': row(2096,2180,49,99,147,202),
    'cut': row(2103,2178,211,274,326,375,424,470),
    'cuts': [(517,2102,614,2182),(645,2100,742,2183)],
    'web': row(2096,2181,828,889,944,999),
    'mesh': row(2060,2196,1009,1098,1190),
    'chant': row(2268,2349,52,111,172,232,293,355),
    'glyph': row(2212,2345,379,425,475,546),
    'world': row(2264,2349,558,619,675,740),
    'wave': [(741,2286,803,2329),(808,2242,903,2353),(929,2206,1047,2353)],
    'wake': row(2360,2422,782,905,1033,1162),
    'shrine': row(2555,2633,49,108,166),
    'domain': [(178,2500,272,2583),(278,2506,502,2582)],
    'swirl': row(2590,2644,172,227,287,357,409,470,529),
    'temple': [(565,2431,775,2657)],
    'stars': row(2502,2643,800,929,1009,1085,1150,1198),
    'aberration': row(2673,2874,208,335,557,819,1028,1249),
    'smoke': row(2881,3119,70,168,299,455,577,672,758,833,905,955,1006),
    'furnace': row(3130,3242,79,141,212,289,375,458,541,622,689,754),
    'embers': row(3151,3222,755,808,855,888,931),
    'arrow': row(3172,3216,935,988,1039,1092),
    'bow': row(3249,3327,143,193,249,305,367),
    'blast': row(3351,3530,86,340,642,894,1213)+row(3533,3728,46,345,629,923,1250),
    'duel': [(500,3768,809,3944)],
    'signature': [(1100,3786,1261,3923)]
}


class Atlas:
    frames = FRAMES
    matte_threshold = 15
    matte_gain = 10

    def __init__(self):
        folder = Path(__file__).resolve().parents[2]/'posibles diseños'
        self.sheet = pg.image.load(str(folder/'sukuna_heian_era_swl_sprite_sheet_by_arisrad_by_arisrad_dilsw76-fullview.jpg')).convert()
        self.key = np.array(self.sheet.get_at((60,110))[:3],dtype=np.int16)

    @lru_cache(maxsize=700)
    def sprite(self,name,n=0,flip=False):
        frames = self.frames[name]
        x,y,right,bottom = frames[n%len(frames)]
        crop = self.sheet.subsurface((x,y,right-x,bottom-y))
        if name in ('banner','duel','seal','signature'):
            return crop
        # JPEG compression produces a range of colors around the matte.
        frame = crop.convert_alpha()
        colors = pg.surfarray.array3d(crop).astype(np.int16)
        delta = np.max(np.abs(colors-self.key),axis=2)
        alpha = pg.surfarray.pixels_alpha(frame)
        alpha[:] = np.clip((delta-self.matte_threshold)*self.matte_gain,0,255)
        del alpha
        bounds = frame.get_bounding_rect(min_alpha=100)
        if bounds.width and bounds.height:
            frame = frame.subsurface(bounds).copy()
        return pg.transform.flip(frame,True,False) if flip else frame
