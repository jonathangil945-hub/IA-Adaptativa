"""Tactical demonstrations and transitions, isolated from PPO and score tables."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

DB = Path('data/matches/encounters.sqlite3')


def connect():
    # Abre el almacén de experiencias tácticas y prepara la tabla de encuentros.
    DB.parent.mkdir(parents=True,exist_ok=True)
    db = sqlite3.connect(DB,timeout=10)
    db.execute("""CREATE TABLE IF NOT EXISTS encounters(
        id INTEGER PRIMARY KEY, played TEXT DEFAULT CURRENT_TIMESTAMP,
        mode TEXT, outcome INTEGER, wave INTEGER, record TEXT, processed INTEGER DEFAULT 0)""")
    return db


def store(record,*,boss=False):
    # Registra la experiencia y separa los jefes de los combates que admite el simulador de oleadas.
    # Boss feedback is applied live. The wave simulator has no boss encounters.
    mode = 'boss' if boss else 'team' if record['wave'] else 'duel'
    with closing(connect()) as db,db:
        db.execute('INSERT INTO encounters(mode,outcome,wave,record,processed) VALUES(?,?,?,?,?)',
                   (mode,record['outcome'],record['wave'],json.dumps(record),int(boss)))


def pending():
    # Comprueba si queda algún encuentro por procesar sin cargar su contenido.
    with closing(connect()) as db:
        return db.execute('SELECT 1 FROM encounters WHERE processed=0 LIMIT 1').fetchone() is not None


def take():
    # Reúne un lote pendiente del mismo modo y conserva los identificadores para confirmar su procesamiento.
    with closing(connect()) as db:
        rows = db.execute("""SELECT id,mode,record FROM encounters WHERE processed=0
                             ORDER BY id LIMIT 32""").fetchall()
    if not rows:
        return None
    mode = rows[0][1]
    ids,records = zip(*[(i,json.loads(s)) for i,m,s in rows if m==mode])
    return mode,ids,records


def complete(ids):
    # Marca los encuentros procesados para evitar entrenar otra vez con el mismo lote.
    with closing(connect()) as db,db:
        db.executemany('UPDATE encounters SET processed=1 WHERE id=?',[(i,) for i in ids])
