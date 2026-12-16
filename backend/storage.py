import json
import sqlite3
import unicodedata
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / 'data/civitas.sqlite'
MISSING = ('', '-', '..', '...', 'X', None)
IDEB = {str(x) for x in (78183,78184,78186,78187,78188,78189,78190,78191,
                         78192,78193,78194,78195,78196,78197,78198,78199,
                         78200,78201)}


def normalize(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.casefold())
                   if not unicodedata.combining(c))


def connect():
    conn = sqlite3.connect(DATABASE.as_uri()+'?mode=ro', uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def publish(db):
    DATABASE.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=DATABASE.parent, delete=False) as file:
        tmp = Path(file.name)
    conn = sqlite3.connect(tmp)
    try:
        conn.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE places(code TEXT PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE sources(id INTEGER PRIMARY KEY, url TEXT NOT NULL);
        CREATE TABLE collection(day TEXT NOT NULL);
        CREATE TABLE indicators(id TEXT PRIMARY KEY, name TEXT, category TEXT,
            survey TEXT, unit TEXT, meta TEXT, notes TEXT, search TEXT, quantitative INTEGER);
        CREATE TABLE periods(id TEXT REFERENCES indicators, year TEXT, metadata TEXT,
            PRIMARY KEY(id,year));
        CREATE TABLE observations(id TEXT, year TEXT, code TEXT REFERENCES places,
            value TEXT, note TEXT, source INTEGER REFERENCES sources, available INTEGER,
            PRIMARY KEY(id,year,code), FOREIGN KEY(id,year) REFERENCES periods);
        CREATE INDEX by_place ON observations(code,available,id,year DESC);
        CREATE INDEX by_category ON indicators(category);
        """)
        conn.executemany('INSERT INTO places VALUES (?,?)', db['places'].items())
        conn.executemany('INSERT INTO sources VALUES (?,?)', enumerate(db['urls']))
        conn.execute('INSERT INTO collection VALUES (?)', (db['date'],))
        for i, x in db['items'].items():
            search = normalize(' '.join([i,x['name'],x['category'],x['survey']]))
            quantitative = (bool(x['unit']) or i in ('30255','329756','30280')
                            or i in IDEB)
            conn.execute('INSERT INTO indicators VALUES (?,?,?,?,?,?,?,?,?)',
                         (i,x['name'],x['category'],x['survey'],x['unit'],x['meta'],
                          json.dumps(x['notes']),search,quantitative))
            for y, rows in x['rows'].items():
                conn.execute('INSERT INTO periods VALUES (?,?,?)',
                             (i,y,json.dumps(x['periods'].get(y,{}))))
                for code,(v,n,u) in rows.items():
                    if quantitative and v not in MISSING:
                        import math
                        if not math.isfinite(float(v)):
                            raise ValueError((i,y,code,v))
                    conn.execute('INSERT INTO observations VALUES (?,?,?,?,?,?,?)',
                                 (i,y,code,v,json.dumps(n),u,v not in MISSING))
        conn.commit()
        if conn.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
            raise ValueError('Erro de integridade')
        conn.close()
        tmp.replace(DATABASE)
    finally:
        conn.close()
        tmp.unlink(missing_ok=True)
