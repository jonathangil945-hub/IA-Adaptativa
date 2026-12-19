"""Online selection and bounded mutation of tactical parameters."""
import json
import math
import random

TEAM = ((60,48,20),(180,70,30),(100,105,40))
DUEL = ((0,45,10),(-25,30,15),(35,65,20))


def setup(db):
    # Prepara la tabla que relaciona cada conjunto de parámetros con su contexto y resultado.
    db.execute("""CREATE TABLE IF NOT EXISTS strategies(
        id INTEGER PRIMARY KEY, context TEXT, params TEXT, reward REAL,
        outcome INTEGER, played TEXT DEFAULT CURRENT_TIMESTAMP)""")


def record(db,context,params,reward,outcome):
    # Guarda la recompensa y el desenlace para comparar estrategias en futuras partidas.
    setup(db)
    db.execute('INSERT INTO strategies(context,params,reward,outcome) VALUES(?,?,?,?)',
               (context,json.dumps(params),float(reward),int(outcome)))


def select(db,context):
    # Prueba primero las opciones iniciales y luego alterna variaciones limitadas con selección por UCB.
    setup(db)
    team = context.startswith('team')
    seeds = TEAM if team else DUEL
    bounds = ((40,200),(35,130),(10,55)) if team else ((-45,60),(20,90),(5,35))
    stats = {tuple(json.loads(p)):(n,r) for p,n,r in db.execute(
        'SELECT params,count(*),avg(reward) FROM strategies WHERE context=? GROUP BY params',
        (context,))}
    for params in seeds:
        if params not in stats:
            return params
    total = sum(n for n,_ in stats.values())
    ranked = sorted(stats,key=lambda p: stats[p][1],reverse=True)
    if total%4==3:
        # A stable seed gives the same choice if the round is cancelled.
        rng = random.Random(context+str(total))
        for _ in range(24):
            child = []
            for i,(lo,hi) in enumerate(bounds):
                base = rng.choice(ranked[:2])[i]
                change = rng.choice((-1,0,1))*max(1,(hi-lo)//8)
                child.append(min(hi,max(lo,base+change)))
            if tuple(child) not in stats:
                return tuple(child)
    def value(p):
        # Suma a la recompensa media un incentivo mayor para las estrategias menos probadas.
        n,mean = stats[p]
        return mean+math.sqrt(1.5*math.log(total+1)/n)
    return max(ranked,key=value)
