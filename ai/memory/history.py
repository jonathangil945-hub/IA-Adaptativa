import json
import sqlite3
import zlib
from ai.memory import strategy
from contextlib import closing
from pathlib import Path

DB = Path('data/matches/duels.sqlite3')


def connect():
    # Abre el historial de duelos y prepara las tablas de partidas y trabajos de entrenamiento.
    DB.parent.mkdir(parents=True,exist_ok=True)
    db = sqlite3.connect(DB,timeout=10)
    db.execute("""CREATE TABLE IF NOT EXISTS matches(
        id INTEGER PRIMARY KEY, played TEXT DEFAULT CURRENT_TIMESTAMP,
        model TEXT, ticks INTEGER, human_hp REAL, ai_hp REAL,
        shooting REAL, moving REAL, experience BLOB)""")
    db.execute('CREATE TABLE IF NOT EXISTS training_queue(match_id INTEGER PRIMARY KEY)')
    return db


def save_match(frames, hp, model='rules', params=None):
    # Guarda la experiencia comprimida y las estadísticas del duelo para reutilizarlas al entrenar.
    actions = [frame['actions'][0] for frame in frames]
    n = len(actions)
    blob = zlib.compress(json.dumps(frames,separators=(',',':')).encode(),1)
    with closing(connect()) as db, db:
        match = db.execute("""INSERT INTO matches(model,ticks,human_hp,ai_hp,shooting,moving,experience)
                      VALUES(?,?,?,?,?,?,?)""",
                   (model,n,float(hp[0]),float(hp[1]),sum(a%18>=9 for a in actions)/n,
                    sum(a%9!=0 for a in actions)/n,blob))
        db.execute('INSERT INTO training_queue VALUES(?)',(match.lastrowid,))
        if params is not None:
            margin = float(hp[1]-hp[0])
            outcome = (margin>0)-(margin<0)
            strategy.record(db,'duel',params,outcome+margin/200,outcome)


def duel_plan():
    # Selecciona los parámetros del rival a partir de las recompensas de duelos anteriores.
    with closing(connect()) as db, db:
        return strategy.select(db,'duel')


def profile():
    # Calcula la frecuencia de disparo y movimiento en hasta ocho partidas recientes.
    with closing(connect()) as db:
        row = db.execute("""SELECT avg(shooting),avg(moving) FROM
                         (SELECT shooting,moving FROM matches ORDER BY id DESC LIMIT 8)""").fetchone()
    return row if row[0] is not None else (.5,.5)


def next_job():
    # Busca el identificador de partida más antiguo que sigue pendiente de entrenamiento.
    with closing(connect()) as db:
        return db.execute('SELECT min(match_id) FROM training_queue').fetchone()[0]


def complete_job(match_id):
    # Retira de la cola el trabajo terminado sin borrar la partida original.
    with closing(connect()) as db, db:
        db.execute('DELETE FROM training_queue WHERE match_id=?',(match_id,))


def recent(limit=5,weighted=False,until=None):
    # Descomprime las partidas recientes y, si se pide ponderación, repite las victorias humanas.
    with closing(connect()) as db:
        for blob,human,ai in db.execute("""SELECT experience,human_hp,ai_hp FROM matches
                WHERE id<=coalesce(?,id) ORDER BY id DESC LIMIT ?""",(until,limit)):
            frames = json.loads(zlib.decompress(blob))
            yield frames
            if weighted and human>ai:
                yield frames
