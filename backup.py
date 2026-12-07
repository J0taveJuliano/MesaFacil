"""Cópia/recuperação SQLite para demonstração. Encerre o servidor antes de restaurar."""
import argparse, sqlite3
from pathlib import Path
import app

def copy_db(source, target):
    source, target=Path(source).resolve(),Path(target).resolve()
    if source==target or not source.is_file() or target.exists():
        raise ValueError('Origem deve existir e destino deve ser um arquivo novo e diferente.')
    a=sqlite3.connect(source); b=sqlite3.connect(target)
    try: a.backup(b)
    finally: a.close(); b.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('destino'); p.add_argument('--origem',default=str(app.DB)); a=p.parse_args(); copy_db(a.origem,a.destino); print('Cópia criada:',a.destino)
