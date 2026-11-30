"""Explicit create/migrate/seed; never erases or resets an existing DB."""
from contextlib import closing
import argparse
from pathlib import Path
import sqlite3
from backend.migrate import upgrade_database
from data.demo.seed_demo import seed

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--database',required=True);p.add_argument('--seed-demo',action='store_true')
    a=p.parse_args();path=Path(a.database)
    if not path.is_absolute():p.error('Ruta absoluta requerida')
    path.parent.mkdir(parents=True,exist_ok=True)
    upgrade_database(path,create=not path.exists())
    with closing(sqlite3.connect(path)) as c:
        c.execute('PRAGMA foreign_keys=ON')
        count=c.execute('SELECT COUNT(*) FROM lots').fetchone()[0]
        if a.seed_demo and not count:seed(c)
        print('Migraciones aplicadas; inventario existente conservado' if count else 'DB lista')
