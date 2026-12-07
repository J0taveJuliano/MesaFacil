"""Testes de integração HTTP em banco temporário (sem alterar o banco real)."""
import os, tempfile, unittest, threading, urllib.request, urllib.parse, http.cookiejar, re, time
from datetime import timedelta
from pathlib import Path
import app

class MVPTest(unittest.TestCase):
    def test_fluxos(self):
        with tempfile.TemporaryDirectory() as tmp:
            app.DB=Path(tmp)/'test.db'; app.init()
            server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base='http://127.0.0.1:'+str(server.server_port)
            client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            def get(p): return client.open(base+p).read().decode()
            def post(p,values): return client.open(base+p,urllib.parse.urlencode(values).encode()).read().decode()
            try:
                self.assertIn('Entrar no sistema',get('/reservas'))
                self.assertIn('E-mail ou senha inválidos',post('/login',{'email':app.LOGIN,'password':'errada'}))
                page=post('/login',{'email':app.LOGIN,'password':app.PASSWORD}); csrf=re.search(r'name="csrf" value="([^"]+)"',page)[1]
                def action(p,**v): return post(p,dict(v,csrf=csrf))
                start=app.now(); payload=dict(name='Ana Silva',date=start.date().isoformat(),hour=start.strftime('%H:%M'),people=4,table_id=2)
                self.assertIn('Reserva cadastrada com sucesso',action('/reserva/nova',**payload))
                self.assertIn('Mesa indisponível',action('/reserva/nova',**payload))
                self.assertIn('não comporta',action('/reserva/nova',**dict(payload,table_id=1)))
                self.assertIn('Chegada registrada',action('/reserva/chegada',id=1))
                self.assertIn('Reservada',get('/mesas'))
                self.assertIn('Cliente adicionado',action('/fila/nova',name='Diego Santos',people=2))
                self.assertIn('Diego Santos',get('/fila'))
                self.assertIn('Mesa reservada',action('/mesa/alocar',table_id=2,group='q:1'))
                self.assertIn('Cliente alocado',action('/mesa/alocar',table_id=1,group='q:1'))
                self.assertNotIn('Diego Santos',get('/fila'))
                self.assertIn('Mesa ocupada',action('/mesa/alocar',table_id=1,group='r:1'))
                self.assertIn('Cliente alocado',action('/mesa/alocar',table_id=2,group='r:1'))
                self.assertIn('Atendida',get('/reservas'))
                self.assertIn('Mesa liberada',action('/mesa/liberar',table_id=1))
                self.assertIn('Mesa liberada',action('/mesa/liberar',table_id=2))
                with app.conn() as c:
                    self.assertEqual(c.execute('SELECT status FROM queue').fetchone()[0],'Atendido')
                    self.assertEqual(c.execute('SELECT status FROM reservations').fetchone()[0],'Atendida')
                    self.assertEqual(c.execute('SELECT count(*) FROM tables WHERE client IS NOT NULL').fetchone()[0],0)
                    for i in range(29):
                        d=start+timedelta(days=i+1)
                        c.execute('INSERT INTO reservations(name,start,finish,people,table_id) VALUES(?,?,?,?,?)',(f'Teste {i}',app.stamp(d),app.stamp(d+app.DURATION),2,1))
                    for i in range(19): c.execute('INSERT INTO queue(name,people,arrival) VALUES(?,?,?)',(f'Fila {i}',2,app.stamp(start)))
                times=[]
                for p in ['/reservas','/fila','/mesas']:
                    vals=[]
                    for _ in range(5):
                        a=time.perf_counter();get(p);vals.append(time.perf_counter()-a)
                    self.assertLess(max(vals),3);times.append((p,round(max(vals),4)))
                print('Maior tempo de 5 consultas (30 reservas, 20 registros de fila, 10 mesas):',times)
                self.assertIn('Entrar no sistema',action('/sair'))
                self.assertIn('Entrar no sistema',get('/mesas'))
                app.init()
                with app.conn() as c: self.assertEqual(c.execute('SELECT count(*) FROM reservations').fetchone()[0],30)
            finally: server.shutdown();server.server_close();thread.join()
if __name__=='__main__':unittest.main(verbosity=2)
