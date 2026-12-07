"""Valida funções complementares, papéis, rollback, concorrência e cópia."""
import tempfile, unittest, threading, urllib.request, urllib.parse, urllib.error, http.cookiejar, re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import app, backup

class ExtraTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old_db=app.DB; app.DB=Path(self.tmp.name)/'test.db'; app.init()
        self.server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler); self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start(); self.base='http://127.0.0.1:'+str(self.server.server_port)
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();app.DB=self.old_db;self.tmp.cleanup()
    def client(self,email):
        client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        def req(path,**data):
            try:
                with client.open(self.base+path,urllib.parse.urlencode(data).encode() if data else None) as r: return r.status,r.read().decode()
            except urllib.error.HTTPError as e: return e.code,e.read().decode()
        _,page=req('/login',email=email,password=app.PASSWORD); csrf=re.search(r'name="csrf" value="([^"]+)"',page)[1]
        return req,lambda path,**data:req(path,csrf=csrf,**data)
    def test_roles_and_complements(self):
        get,action=self.client(app.LOGIN); salon,salon_action=self.client('salao@mesafacil.local'); manager,manager_action=self.client('gestor@mesafacil.local')
        self.assertEqual(salon('/reservas')[0],403);self.assertEqual(salon_action('/reserva/nova')[0],403);self.assertEqual(manager('/mesas')[0],403);self.assertEqual(manager_action('/mesa/liberar',table_id=1)[0],403)
        self.assertIn('Visão consolidada',manager('/painel')[1]);self.assertEqual(get('/reserva/nova',name='X')[0],403)
        d=app.now(); payload=dict(name='Ana',date=d.date().isoformat(),hour=d.strftime('%H:%M'),people=2,table_id=1)
        self.assertIn('Reserva cadastrada',action('/reserva/nova',**payload)[1]); self.assertIn('Editar reserva',get('/reservas/editar?id=1')[1]);self.assertIn('Reserva alterada',action('/reserva/editar',id=1,**dict(payload,name='Ana Nova',table_id=2))[1]);self.assertIn('Chegada registrada',action('/reserva/chegada',id=1)[1]);self.assertIn('adicionado à fila',action('/reserva/fila',id=1)[1]);self.assertIn('já está na fila',action('/reserva/fila',id=1)[1]);
        with app.conn() as c: c.execute("CREATE TRIGGER fail_update BEFORE UPDATE ON reservations WHEN NEW.status='Atendida' BEGIN SELECT RAISE(ABORT,'simulated'); END")
        self.assertIn('preservados',action('/mesa/alocar',table_id=2,group='q:1')[1]);
        with app.conn() as c:
            self.assertIsNone(c.execute('SELECT client FROM tables WHERE id=2').fetchone()[0]);self.assertEqual(c.execute('SELECT status FROM queue WHERE id=1').fetchone()[0],'Aguardando');self.assertEqual(c.execute('SELECT status FROM reservations WHERE id=1').fetchone()[0],'Chegou');c.execute('DROP TRIGGER fail_update')
        self.assertIn('Cliente alocado',action('/mesa/alocar',table_id=2,group='q:1')[1]);self.assertIn('Mesa liberada',salon_action('/mesa/liberar',table_id=2)[1]);self.assertIn('Reserva cadastrada',action('/reserva/nova',**payload)[1]);self.assertIn('Reserva cancelada',action('/reserva/cancelar',id=2)[1]);self.assertIn('Reserva cadastrada',action('/reserva/nova',**payload)[1]);self.assertIn('Cliente adicionado',action('/fila/nova',name='Bia',people=2)[1]);self.assertIn('Cliente retirado',action('/fila/retirar',id=2)[1]);
        with app.conn() as c: self.assertEqual(c.execute('SELECT status FROM reservations WHERE id=1').fetchone()[0],'Atendida');self.assertEqual(c.execute('SELECT status FROM queue WHERE id=1').fetchone()[0],'Atendido')
        target=Path(self.tmp.name)/'copy.db';backup.copy_db(app.DB,target);import sqlite3
        with sqlite3.connect(target) as c: self.assertEqual(c.execute('SELECT count(*) FROM reservations').fetchone()[0],3)
    def test_concurrency(self):
        _,a=self.client(app.LOGIN);_,b=self.client(app.LOGIN)
        a('/fila/nova',name='Grupo A',people=2);b('/fila/nova',name='Grupo B',people=2)
        with ThreadPoolExecutor(2) as pool:
            r1=pool.submit(a,'/mesa/alocar',table_id=1,group='q:1');r2=pool.submit(b,'/mesa/alocar',table_id=1,group='q:2'); results=[r1.result()[1],r2.result()[1]]
        self.assertEqual(sum('Cliente alocado' in x for x in results),1)
        with app.conn() as c: self.assertEqual(c.execute("SELECT count(*) FROM queue WHERE status='Atendido'").fetchone()[0],1)
if __name__=='__main__':unittest.main(verbosity=2)
