"""Short-horizon action values shared across runs, independent of model promotion."""
from collections import defaultdict
from contextlib import closing

from ai.memory import encounters


class Feedback:
    def __init__(self):
        # Recupera los valores aprendidos por rol, contexto y acción y prepara los cambios pendientes.
        self.values = defaultdict(float)
        self.dirty = {}
        self.active = {}
        with closing(encounters.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS feedback(
                role TEXT, context TEXT, action INTEGER, value REAL,
                visits INTEGER, mistakes INTEGER,
                PRIMARY KEY(role,context,action))""")
            for role,state,action,value in db.execute(
                    'SELECT role,context,action,value FROM feedback'):
                self.values[role,state,action] = value

    def choose(self,role,state,preferred,count=5):
        # Compara las alternativas y recuerda cuál recibirá la próxima recompensa del rol.
        def score(action):
            # Añade 0,04 a la propuesta de la política para que diferencias pequeñas no la desplacen.
            return self.values[role,state,action] + .04*(action==preferred)
        choice = max(range(count),key=score)
        self.active[role] = (role,state,choice)
        return choice

    def reward(self,role,delta):
        # Aplica un cuarto del cambio observado a la acción activa y cuenta los resultados negativos.
        key = self.active.get(role)
        if key is None:
            return
        # Una sola decisión puede recibir varias recompensas antes de la siguiente visita.
        visits,errors = self.dirty.get(key,(0,0))
        self.values[key] += .25*float(delta)
        self.dirty[key] = visits,errors+int(delta<0)

    def start(self,role,state,preferred,count=5):
        # Conserva el 75 % del valor previo al iniciar una decisión y registra una visita.
        choice = self.choose(role,state,preferred,count)
        key = self.active[role]
        self.values[key] *= .75
        visits,errors = self.dirty.get(key,(0,0))
        self.dirty[key] = visits+1,errors
        return choice

    def save(self):
        # Actualiza solo las acciones modificadas y acumula sus visitas y errores en SQLite.
        if not self.dirty:
            return
        with closing(encounters.connect()) as db, db:
            db.executemany("""INSERT INTO feedback VALUES(?,?,?,?,?,?)
                ON CONFLICT(role,context,action) DO UPDATE SET
                value=excluded.value, visits=visits+excluded.visits,
                mistakes=mistakes+excluded.mistakes""",
                [(*key,self.values[key],*counts) for key,counts in self.dirty.items()])
        self.dirty.clear()
