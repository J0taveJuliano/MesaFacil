"""MesaFácil: MVP acadêmico local, sem dependências externas."""
import os, sqlite3, secrets, html, urllib.parse, time, hashlib, hmac, threading, webbrowser
from datetime import datetime, timedelta
from pathlib import Path
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie

BASE=Path(__file__).resolve().parent
DB=Path(os.environ.get('MESAFACIL_DB',str(BASE/'mesafacil.db')))
PORT=int(os.environ.get('MESAFACIL_PORT','8000'))
DURATION=timedelta(hours=2)
SESSIONS={}
LOCK=threading.Lock()
LOGIN='atendente@mesafacil.local'
PASSWORD='MesaFacil123!'
ACCOUNTS={LOGIN:'Recepção','salao@mesafacil.local':'Salão','gestor@mesafacil.local':'Gestor'}
PAGES={'Recepção': [('reservas','Reservas'),('fila','Fila de espera'),('mesas','Mesas'),('painel','Painel')], 'Salão':[('mesas','Mesas')], 'Gestor':[('painel','Painel')]}
ACTIONS={'Recepção': {'/reserva/nova','/reserva/editar','/reserva/cancelar','/reserva/chegada','/reserva/fila','/fila/nova','/fila/retirar','/mesa/alocar','/mesa/liberar'}, 'Salão':{'/mesa/liberar'},'Gestor':set()}
def home(role): return '/'+PAGES[role][0][0]
def esc(s): return html.escape(str(s),quote=True)
def now(): return datetime.now().replace(second=0,microsecond=0)
def stamp(d): return d.isoformat(timespec='minutes')
@contextmanager
def conn():
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON')
    try:
        with c: yield c
    finally: c.close()

def password_hash(p,salt): return hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(salt),310000).hex()
def init():
    with conn() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS users(email TEXT PRIMARY KEY, salt TEXT NOT NULL, password TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tables(id INTEGER PRIMARY KEY,capacity INTEGER NOT NULL,client TEXT, occupied_at TEXT);
        CREATE TABLE IF NOT EXISTS reservations(id INTEGER PRIMARY KEY,name TEXT NOT NULL,start TEXT NOT NULL,finish TEXT NOT NULL,people INTEGER NOT NULL,table_id INTEGER NOT NULL REFERENCES tables(id),status TEXT NOT NULL DEFAULT 'Confirmada');
        CREATE TABLE IF NOT EXISTS queue(id INTEGER PRIMARY KEY,name TEXT NOT NULL,people INTEGER NOT NULL,arrival TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Aguardando');''')
        if 'role' not in [r['name'] for r in c.execute('PRAGMA table_info(users)')]: c.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'Recepção'")
        if 'reservation_id' not in [r['name'] for r in c.execute('PRAGMA table_info(queue)')]: c.execute('ALTER TABLE queue ADD COLUMN reservation_id INTEGER REFERENCES reservations(id)')
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_wait_per_reservation ON queue(reservation_id) WHERE status='Aguardando' AND reservation_id IS NOT NULL")
        for email,role in ACCOUNTS.items():
            if not c.execute('SELECT 1 FROM users WHERE email=?',(email,)).fetchone():
                salt=secrets.token_hex(16); c.execute('INSERT INTO users(email,salt,password,role) VALUES(?,?,?,?)',(email,salt,password_hash(PASSWORD,salt),role))
        c.executemany('INSERT OR IGNORE INTO tables(id,capacity) VALUES(?,?)',[(1,2),(2,4),(3,6),(4,4),(5,2),(6,6),(7,4),(8,2),(9,6),(10,4)])

def active_res(c,tid,start,end,ignore=0):
    return c.execute("SELECT * FROM reservations WHERE table_id=? AND id<>? AND status IN ('Confirmada','Chegou') AND start<? AND finish>? ORDER BY start",(tid,ignore,stamp(end),stamp(start))).fetchall()
def table_state(c,t):
    if t['client']: return 'Ocupada',t['client']
    active=c.execute("SELECT * FROM reservations WHERE table_id=? AND (status='Chegou' OR (status='Confirmada' AND start<=? AND finish>?)) ORDER BY start LIMIT 1",(t['id'],stamp(now()),stamp(now()))).fetchone()
    return ('Reservada',active['name']) if active else ('Livre','—')
def intv(v,label):
    try: n=int(v)
    except (ValueError,TypeError): raise ValueError(f'Informe {label} válido.')
    if n<1: raise ValueError(f'Informe {label} válido.')
    return n

def namev(v):
    v=v.strip()
    if not v or len(v)>100: raise ValueError('Informe um nome de até 100 caracteres.')
    return v

def opt(v,l): return f'<option value="{esc(v)}">{esc(l)}</option>'
def badge(s): return f'<span class="badge {"occupied" if s=="Ocupada" else "reserved" if s in ("Reservada","Aguardando","Chegou") else "inactive" if s in ("Cancelada","Desistiu") else ""}">{esc(s)}</span>'
def button(label,cls=''): return f'<button class="{cls}" type="submit">{esc(label)}</button>'
def field(label,fieldname,typ='text',value='',extra=''):
    return f'<label>{esc(label)}<input name="{fieldname}" type="{typ}" value="{esc(value)}" required {extra}></label>'
def table(headers,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join(f'<th scope="col">{esc(x)}</th>' for x in headers)+'</tr></thead><tbody>'+(''.join('<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows) if rows else f'<tr><td colspan="{len(headers)}" class="empty">Nenhum registro.</td></tr>')+'</tbody></table></div>'
CSS='''*{box-sizing:border-box}body{margin:0;font-family:Arial,sans-serif;background:#f5f7f5;color:#21332a;font-size:16px}header{background:white;border-bottom:1px solid #dce4dd;padding:16px 24px;display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}.brand{font-size:25px;color:#205d43;font-weight:bold}.brand small{font-size:14px;color:#52645a;font-weight:normal;margin-left:10px}nav{display:flex;gap:8px;flex-wrap:wrap;align-items:center}nav a,button{font:inherit;font-size:14px;font-weight:bold;text-decoration:none;border:1px solid #205d43;border-radius:7px;padding:11px 16px;cursor:pointer;background:#205d43;color:white;display:inline-block}nav a,button.secondary{background:white;color:#205d43}nav a.active{background:#205d43;color:white}main{max-width:1120px;margin:auto;padding:24px}h1{font-size:30px;margin:6px 0 8px}h2{font-size:19px;margin:0 0 20px}.subtitle{color:#52645a;margin:0 0 24px}.panel{background:white;border:1px solid #dce4dd;border-radius:10px;padding:20px;margin-bottom:18px}.fields{display:flex;gap:14px;align-items:flex-end;flex-wrap:wrap}.fields label{flex:1;min-width:135px}label{display:block;font-size:14px;font-weight:bold}input,select{width:100%;padding:11px 10px;border:1px solid #aab9af;border-radius:6px;background:white;color:#21332a;font:inherit;margin-top:7px;min-height:43px}button:disabled{opacity:.5;cursor:not-allowed}:focus-visible{outline:3px solid #b36a00;outline-offset:3px}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;text-align:left}th,td{padding:14px 9px;border-bottom:1px solid #dce4dd;vertical-align:middle}th{font-size:13px;color:#52645a}td{font-size:15px}tr:last-child td{border:0}.badge{display:inline-block;background:#e3f1e8;color:#205d43;border-radius:6px;padding:6px 9px;font-size:13px;font-weight:bold;white-space:nowrap}.badge.occupied{background:#fdece9;color:#9c312f}.badge.reserved{background:#fff1d6;color:#855513}.notice{padding:14px 17px;background:#e3f1e8;color:#205d43;border-radius:8px;margin-bottom:18px;font-weight:bold}.notice.error{background:#fdece9;color:#9c312f}.login{max-width:470px;margin:50px auto}.login label{margin:18px 0}.login button{width:100%;margin:8px 0 12px}.muted,.empty{color:#52645a;font-size:14px}.actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.actions form,nav form{margin:0}.actions select{min-width:145px;margin:0}.actions button{white-space:nowrap}footer{text-align:center;font-size:12px;color:#52645a;padding:15px}@media(max-width:650px){main{padding:14px}header{padding:14px}nav{gap:5px}nav a,button{padding:10px}.fields label{min-width:100%}.fields button{width:100%}.panel{padding:14px}h1{font-size:25px}}'''

CSS += '''header:has(+ main .login){background:#205d43}header:has(+ main .login) .brand,header:has(+ main .login) .brand small{color:white}.profile{font-size:12px;color:#52645a;background:#edf3ee;padding:8px 10px;border-radius:6px}.badge.inactive{background:#ecefed;color:#48534c}.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px;margin-bottom:18px}.metric{background:#fff;border:1px solid #dce4dd;border-radius:9px;padding:18px}.metric strong{display:block;font-size:29px;color:#205d43;margin-top:8px}.actions a,.linkbtn{font-size:14px;color:#205d43;font-weight:bold;text-decoration:underline}.danger{color:#9c312f!important;border-color:#d6a19d!important;background:white!important}a:focus-visible{outline:3px solid #b36a00}.panel .actions{margin-top:6px}.panel h2{margin-bottom:16px}td .actions{min-width:150px}.panel h2+ .muted{margin-top:-6px}.login{margin-top:45px}'''

class Handler(BaseHTTPRequestHandler):
    def token(self):
        try:
            c=SimpleCookie(self.headers.get('Cookie','')); return c['mf'].value if 'mf' in c else ''
        except Exception: return ''
    def session(self):
        with LOCK:
            s=SESSIONS.get(self.token()); return s if s and s['expires']>time.time() else None
    def form(self,action,body):
        s=self.session(); csrf=s['csrf'] if s else ''
        return f'<form method="post" action="{action}"><input type="hidden" name="csrf" value="{csrf}">{body}</form>'
    def send_html(self,s,status=200):
        b=s.encode(); self.send_response(status); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('X-Frame-Options','DENY'); self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(b)
    def redirect(self,path,msg='',error=False,cookie=None):
        if msg: path+='?'+urllib.parse.urlencode({'msg':msg,'error':'1' if error else '0'})
        self.send_response(303); self.send_header('Location',path); self.send_header('Cache-Control','no-store')
        if cookie is not None: self.send_header('Set-Cookie',f'mf={cookie}; Path=/; HttpOnly; SameSite=Strict'+('; Max-Age=0' if not cookie else ''))
        self.end_headers()
    def layout(self,active,title,sub,body,query):
        nav=''
        if active!='login':
            nav='<nav aria-label="Menu principal">'+''.join(f'<a class="{"active" if active==p else ""}" href="/{p}" {"aria-current=page" if active==p else ""}>{l}</a>' for p,l in PAGES[self.session()['role']])+f'<span class="profile">{esc(self.session()["role"])}</span>'+self.form('/sair',button('Sair','secondary'))+'</nav>'
        msg=query.get('msg',[''])[0]; alert=f'<div role="alert" class="notice {"error" if query.get("error",["0"])[0]=="1" else ""}">{esc(msg)}</div>' if msg else ''
        return f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} | MesaFácil</title><link rel="stylesheet" href="/style.css"></head><body><header><div class="brand">MesaFácil <small>Sagrado Sal</small></div>{nav}</header><main>{"" if active=="login" else f"<h1>{esc(title)}</h1><p class=subtitle>{esc(sub)}</p>"}{alert}{body}</main><footer>Tech2 · Projeto acadêmico · Utilize apenas dados fictícios na demonstração.</footer></body></html>'
    def do_GET(self):
        u=urllib.parse.urlsplit(self.path); path=u.path; q=urllib.parse.parse_qs(u.query)
        if path=='/style.css':
            b=CSS.encode(); self.send_response(200); self.send_header('Content-Type','text/css; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b); return
        if path=='/': return self.redirect(home(self.session()['role']) if self.session() else '/login')
        if path=='/login':
            if self.session(): return self.redirect(home(self.session()['role']))
            body='<section class="panel login"><h1>Entrar no sistema</h1><p class="subtitle">Acesso interno do restaurante</p><form action="/login" method="post">'+field('E-mail','email','email')+field('Senha','password','password')+button('Entrar')+'</form><p class="muted">Conta de demonstração informada no README.</p></section>'
            return self.send_html(self.layout('login','Login','',body,q))
        if not self.session(): return self.redirect('/login','Entre para acessar o sistema.',True)
        role=self.session()['role']
        if path not in {'/'+p for p,l in PAGES[role]} and not (path=='/reservas/editar' and role=='Recepção'):
            return self.send_html(self.layout('restricted','Acesso negado','Seu perfil não possui permissão para esta página.','<a href="'+home(role)+'">Voltar</a>',{}),403)
        with conn() as c:
            if path=='/painel':
                today=now().date().isoformat()
                reservations=c.execute("SELECT count(*) FROM reservations WHERE substr(start,1,10)=? AND status<>'Cancelada'",(today,)).fetchone()[0]
                waiting=c.execute("SELECT count(*) FROM queue WHERE status='Aguardando'").fetchone()[0]
                states={k:0 for k in ('Livre','Reservada','Ocupada')}
                for t in c.execute('SELECT * FROM tables'): states[table_state(c,t)[0]]+=1
                metrics=[('Reservas de hoje',reservations),('Grupos em espera',waiting)]+[(k,v) for k,v in states.items()]
                body='<div class="metrics">'+''.join(f'<div class="metric">{esc(k)}<strong>{v}</strong></div>' for k,v in metrics)+'</div><section class="panel"><h2>Visão consolidada</h2><p>Reservas não canceladas de hoje, fila atual e situação das mesas neste momento.</p><a class="linkbtn" href="/painel">Atualizar painel</a></section>'
                return self.send_html(self.layout('painel','Painel','Acompanhe a operação do restaurante.',body,q))
            if path=='/reservas/editar':
                try: rid=intv(q.get('id',[''])[0],'reserva')
                except ValueError: return self.redirect('/reservas','Reserva inválida.',True)
                a=c.execute("SELECT * FROM reservations WHERE id=? AND status IN ('Confirmada','Chegou')",(rid,)).fetchone()
                if not a: return self.redirect('/reservas','Reserva não disponível para edição.',True)
                start=datetime.fromisoformat(a['start']); opts=''.join(f'<option value="{t["id"]}" '+('selected' if t['id']==a['table_id'] else '')+f'>Mesa {t["id"]:02} — {t["capacity"]} lugares</option>' for t in c.execute('SELECT * FROM tables ORDER BY id'))
                fields=f'<input type="hidden" name="id" value="{rid}">'+field('Nome *','name',value=a['name'],extra='maxlength="100"')+field('Data *','date','date',start.date().isoformat())+field('Horário *','hour','time',start.strftime('%H:%M'))+field('Pessoas *','people','number',a['people'],'min="1" max="6"')+f'<label>Mesa *<select name="table_id" required>{opts}</select></label>'+button('Salvar alterações')
                body='<section class="panel"><h2>Dados da reserva</h2>'+self.form('/reserva/editar','<div class="fields">'+fields+'</div>')+'<p><a href="/reservas">Voltar sem salvar</a></p></section>'
                return self.send_html(self.layout('reservas','Editar reserva','Altere os dados respeitando a disponibilidade.',body,q))
            if path=='/reservas':
                ts=c.execute('SELECT * FROM tables ORDER BY id').fetchall(); opts=''.join(opt(t['id'],f"Mesa {t['id']:02} — {t['capacity']} lugares") for t in ts)
                fields=field('Nome *','name',extra='maxlength="100"')+field('Data *','date','date',(now()+timedelta(minutes=5)).date().isoformat())+field('Horário *','hour','time',(now()+timedelta(minutes=5)).strftime('%H:%M'))+field('Pessoas *','people','number','2','min="1" max="6"')+f'<label>Mesa *<select name="table_id" required>{opts}</select></label>'+button('Salvar reserva')
                body='<section class="panel"><h2>Nova reserva</h2>'+self.form('/reserva/nova','<div class="fields">'+fields+'</div>')+'<p class="muted">Cada reserva bloqueia a mesa por 2 horas. A disponibilidade é verificada ao salvar.</p></section>'
                rows=[]
                for a in c.execute('SELECT * FROM reservations ORDER BY start,id'):
                    hidden=f'<input type="hidden" name="id" value="{a["id"]}">'
                    action='—'
                    if a['status'] in ('Confirmada','Chegou'):
                        primary=self.form('/reserva/chegada',hidden+button('Registrar chegada','secondary')) if a['status']=='Confirmada' else f'<a href="/mesas?group=r:{a["id"]}">Alocar mesa</a>'
                        if a['status']=='Chegou' and not c.execute("SELECT 1 FROM queue WHERE reservation_id=? AND status='Aguardando'",(a['id'],)).fetchone(): primary+=self.form('/reserva/fila',hidden+button('Enviar à fila','secondary'))
                        action='<div class="actions">'+primary+f'<a href="/reservas/editar?id={a["id"]}">Editar</a>'+self.form('/reserva/cancelar',hidden+button('Cancelar','danger'))+'</div>'
                    rows.append([esc(a['name']),esc(datetime.fromisoformat(a['start']).strftime('%d/%m/%Y %H:%M')),str(a['people']),f'Mesa {a["table_id"]:02}',badge(a['status']),action])
                body+='<section class="panel"><h2>Reservas registradas</h2>'+table(['Cliente','Data e horário','Pessoas','Mesa','Situação','Ação'],rows)+'</section>'
                return self.send_html(self.layout('reservas','Reservas','Cadastre reservas e registre a chegada dos clientes.',body,q))
            if path=='/fila':
                body='<section class="panel"><h2>Adicionar cliente</h2>'+self.form('/fila/nova','<div class="fields">'+field('Nome *','name',extra='maxlength="100"')+field('Pessoas *','people','number','2','min="1" max="6"')+button('Adicionar à fila')+'</div>')+'</section>'
                rows=[]
                for i,a in enumerate(c.execute("SELECT * FROM queue WHERE status='Aguardando' ORDER BY arrival,id"),1): rows.append([str(i),esc(a['name']),str(a['people']),esc(datetime.fromisoformat(a['arrival']).strftime('%H:%M')),badge('Aguardando'),'<a href="/mesas?'+urllib.parse.urlencode({'group':f'q:{a["id"]}'})+'">Alocar mesa</a>'+self.form('/fila/retirar',f'<input type="hidden" name="id" value="{a["id"]}">'+button('Retirar','danger'))])
                body+='<section class="panel"><h2>Clientes aguardando</h2>'+table(['Ordem','Cliente','Pessoas','Chegada','Situação','Ação'],rows)+'</section>'
                return self.send_html(self.layout('fila','Fila de espera','Registre os grupos e acompanhe a ordem de chegada.',body,q))
            if path=='/mesas':
                group=q.get('group',[''])[0]; groups=[]
                for a in c.execute("SELECT * FROM queue WHERE status='Aguardando' ORDER BY arrival,id"): groups.append((f'q:{a["id"]}',f'{a["name"]} — {a["people"]} pessoas (fila)'))
                for a in c.execute("SELECT * FROM reservations WHERE status='Chegou' AND (id NOT IN (SELECT reservation_id FROM queue WHERE reservation_id IS NOT NULL AND status='Aguardando') OR id=?) ORDER BY start,id",(int(group[2:]) if group.startswith('r:') and group[2:].isdigit() else 0,)): groups.append((f'r:{a["id"]}',f'{a["name"]} — {a["people"]} pessoas (reserva)'))
                rows=[]
                for t in c.execute('SELECT * FROM tables ORDER BY id'):
                    status,client=table_state(c,t)
                    hidden=f'<input type="hidden" name="table_id" value="{t["id"]}">'
                    if status=='Ocupada': action=self.form('/mesa/liberar',hidden+button('Liberar','secondary'))
                    elif groups and role=='Recepção':
                        options='<option value="">Selecione um grupo</option>'+''.join(f'<option value="{esc(k)}" {"selected" if k==group else ""}>{esc(l)}</option>' for k,l in groups)
                        action=self.form('/mesa/alocar',hidden+f'<div class="actions"><select aria-label="Grupo para Mesa {t["id"]}" name="group" required>{options}</select>'+button('Alocar')+'</div>')
                    else: action='Sem grupo aguardando' if role=='Recepção' else '—'
                    rows.append([f'Mesa {t["id"]:02}',f'{t["capacity"]} lugares',badge(status),esc(client),action])
                next_group=c.execute("SELECT * FROM queue WHERE status='Aguardando' ORDER BY arrival,id LIMIT 1").fetchone()
                intro=f'<section class="panel"><h2>Próximo da fila: {esc(next_group["name"])} · {next_group["people"]} pessoas</h2><p class="muted">Selecione uma mesa livre com capacidade suficiente.</p></section>' if next_group and role=='Recepção' else ''
                body=intro+'<section class="panel"><h2>Disponibilidade das mesas</h2><p class="muted">Selecione um grupo da fila ou uma reserva com chegada registrada. A capacidade e os conflitos são verificados automaticamente.</p>'+table(['Mesa','Capacidade','Situação','Cliente','Ação'],rows)+'</section>'
                return self.send_html(self.layout('mesas','Mesas','Consulte, aloque clientes e libere mesas.',body,q))
        self.send_html('Página não encontrada.',404)
    def do_POST(self):
        path=urllib.parse.urlsplit(self.path).path
        try:
            length=int(self.headers.get('Content-Length','0'))
            if length>16000: return self.send_html('Requisição muito grande.',413)
            data={k:v[0] for k,v in urllib.parse.parse_qs(self.rfile.read(length).decode(),keep_blank_values=True).items()}
        except Exception: return self.send_html('Requisição inválida.',400)
        if path=='/login':
            with conn() as c: user=c.execute('SELECT * FROM users WHERE email=?',(data.get('email','').strip().lower(),)).fetchone()
            if not user or not hmac.compare_digest(user['password'],password_hash(data.get('password',''),user['salt'])): return self.redirect('/login','E-mail ou senha inválidos.',True)
            token=secrets.token_urlsafe(32)
            with LOCK: SESSIONS[token]={'csrf':secrets.token_urlsafe(24),'expires':time.time()+8*3600,'role':user['role']}
            return self.redirect(home(user['role']),cookie=token)
        session=self.session()
        if not session: return self.redirect('/login','Entre para acessar o sistema.',True)
        if not hmac.compare_digest(data.get('csrf',''),session['csrf']): return self.send_html('Solicitação inválida. Atualize a página.',403)
        if path=='/sair':
            with LOCK: SESSIONS.pop(self.token(),None)
            return self.redirect('/login',cookie='')
        if path not in ACTIONS[session['role']]: return self.send_html(self.layout('restricted','Acesso negado','Seu perfil não possui permissão para esta ação.','<a href="'+home(session['role'])+'">Voltar</a>',{}),403)
        back='/reservas' if path.startswith('/reserva/') else '/fila' if path.startswith('/fila/') else '/mesas'
        try:
            with conn() as c:
                c.execute('BEGIN IMMEDIATE')
                if path in ('/reserva/nova','/reserva/editar'):
                    rid=intv(data.get('id'),'reserva') if path.endswith('editar') else 0
                    old=c.execute("SELECT * FROM reservations WHERE id=? AND status IN ('Confirmada','Chegou')",(rid,)).fetchone() if rid else None
                    if rid and not old: raise ValueError('Reserva não disponível para edição.')
                    name=namev(data.get('name','')); people=intv(data.get('people'),'número de pessoas'); tid=intv(data.get('table_id'),'mesa')
                    try: start=datetime.fromisoformat(data.get('date','')+'T'+data.get('hour',''))
                    except ValueError: raise ValueError('Informe data e horário válidos.')
                    if start.tzinfo is not None: raise ValueError('Informe data e horário locais.')
                    if start<now() and (not old or stamp(start)!=old['start']): raise ValueError('A reserva deve ser para um horário atual ou futuro.')
                    if old and old['status']=='Chegou' and start.date()!=now().date(): raise ValueError('Uma reserva com chegada registrada deve permanecer no dia atual.')
                    end=start+DURATION; t=c.execute('SELECT * FROM tables WHERE id=?',(tid,)).fetchone()
                    if not t or people>t['capacity']: raise ValueError('A mesa não comporta o grupo.')
                    if active_res(c,tid,start,end,rid) or (t['client'] and start<now()+DURATION): raise ValueError('Mesa indisponível nesse período. Escolha outra mesa ou horário.')
                    if rid:
                        c.execute('UPDATE reservations SET name=?,start=?,finish=?,people=?,table_id=? WHERE id=?',(name,stamp(start),stamp(end),people,tid,rid))
                        c.execute("UPDATE queue SET name=?,people=? WHERE reservation_id=? AND status='Aguardando'",(name,people,rid)); msg='Reserva alterada com sucesso.'
                    else:
                        c.execute('INSERT INTO reservations(name,start,finish,people,table_id) VALUES(?,?,?,?,?)',(name,stamp(start),stamp(end),people,tid)); msg='Reserva cadastrada com sucesso.'
                elif path=='/reserva/cancelar':
                    rid=intv(data.get('id'),'reserva')
                    if not c.execute("UPDATE reservations SET status='Cancelada' WHERE id=? AND status IN ('Confirmada','Chegou')",(rid,)).rowcount: raise ValueError('Reserva não disponível para cancelamento.')
                    c.execute("UPDATE queue SET status='Desistiu' WHERE reservation_id=? AND status='Aguardando'",(rid,)); msg='Reserva cancelada com sucesso.'
                elif path=='/reserva/fila':
                    rid=intv(data.get('id'),'reserva'); a=c.execute("SELECT * FROM reservations WHERE id=? AND status='Chegou'",(rid,)).fetchone()
                    if not a: raise ValueError('Registre a chegada primeiro.')
                    if c.execute("SELECT 1 FROM queue WHERE reservation_id=? AND status='Aguardando'",(rid,)).fetchone(): raise ValueError('Cliente já está na fila.')
                    c.execute('INSERT INTO queue(name,people,arrival,reservation_id) VALUES(?,?,?,?)',(a['name'],a['people'],stamp(now()),rid)); msg='Cliente com reserva adicionado à fila.'
                elif path=='/fila/retirar':
                    gid=intv(data.get('id'),'grupo')
                    a=c.execute("SELECT * FROM queue WHERE id=? AND status='Aguardando'",(gid,)).fetchone()
                    if not a: raise ValueError('Cliente não está aguardando.')
                    c.execute("UPDATE queue SET status='Desistiu' WHERE id=?",(gid,))
                    if a['reservation_id']: c.execute("UPDATE reservations SET status='Cancelada' WHERE id=? AND status='Chegou'",(a['reservation_id'],))
                    msg='Cliente retirado da fila.'
                elif path=='/reserva/chegada':
                    rid=intv(data.get('id'),'reserva'); a=c.execute('SELECT * FROM reservations WHERE id=?',(rid,)).fetchone()
                    if not a or a['status']!='Confirmada': raise ValueError('Reserva não disponível para chegada.')
                    if datetime.fromisoformat(a['start']).date()!=now().date(): raise ValueError('Registre a chegada no dia da reserva.')
                    c.execute("UPDATE reservations SET status='Chegou' WHERE id=?",(rid,)); msg='Chegada registrada com sucesso.'
                elif path=='/fila/nova':
                    name=namev(data.get('name','')); people=intv(data.get('people'),'número de pessoas')
                    if people>6: raise ValueError('O grupo excede a capacidade máxima das mesas.')
                    c.execute('INSERT INTO queue(name,people,arrival) VALUES(?,?,?)',(name,people,stamp(now()))); msg='Cliente adicionado à fila.'
                elif path=='/mesa/alocar':
                    tid=intv(data.get('table_id'),'mesa'); t=c.execute('SELECT * FROM tables WHERE id=?',(tid,)).fetchone()
                    if not t or t['client']: raise ValueError('Mesa ocupada ou inexistente.')
                    kind,sep,gid=data.get('group','').partition(':'); gid=intv(gid,'grupo')
                    if kind=='q':
                        a=c.execute("SELECT * FROM queue WHERE id=? AND status='Aguardando'",(gid,)).fetchone(); ignore=(a['reservation_id'] or 0) if a else 0
                    elif kind=='r':
                        a=c.execute("SELECT * FROM reservations WHERE id=? AND status='Chegou'",(gid,)).fetchone(); ignore=gid
                    else: raise ValueError('Selecione um grupo válido.')
                    if not a: raise ValueError('Grupo já atendido ou inexistente.')
                    if ignore and not c.execute("SELECT 1 FROM reservations WHERE id=? AND status='Chegou'",(ignore,)).fetchone(): raise ValueError('Reserva vinculada não está aguardando atendimento.')
                    if a['people']>t['capacity']: raise ValueError('A mesa não comporta o grupo.')
                    arrived=c.execute("SELECT id FROM reservations WHERE table_id=? AND status='Chegou' AND id<>?",(tid,ignore)).fetchone()
                    if arrived or active_res(c,tid,now(),now()+DURATION,ignore): raise ValueError('Mesa reservada para outro cliente nesse período.')
                    c.execute('UPDATE tables SET client=?,occupied_at=? WHERE id=?',(a['name'],stamp(now()),tid))
                    if kind=='q': c.execute("UPDATE queue SET status='Atendido' WHERE id=?",(gid,))
                    if ignore:
                        c.execute("UPDATE reservations SET status='Atendida',table_id=? WHERE id=?",(tid,ignore))
                        c.execute("UPDATE queue SET status='Atendido' WHERE reservation_id=? AND status='Aguardando'",(ignore,))
                    msg='Cliente alocado com sucesso.'
                elif path=='/mesa/liberar':
                    tid=intv(data.get('table_id'),'mesa'); changed=c.execute('UPDATE tables SET client=NULL,occupied_at=NULL WHERE id=? AND client IS NOT NULL',(tid,)).rowcount
                    if not changed: raise ValueError('Esta mesa não está ocupada.')
                    msg='Mesa liberada com sucesso.'
                else: return self.send_html('Ação não encontrada.',404)
            return self.redirect(back,msg)
        except ValueError as e: return self.redirect(back,str(e),True)
        except sqlite3.IntegrityError: return self.redirect(back,'Não foi possível concluir a operação. Os dados anteriores foram preservados.',True)
        except sqlite3.Error: return self.redirect(back,'Não foi possível gravar os dados. Tente novamente.',True)

if __name__=='__main__':
    init(); print(f'MesaFácil: http://127.0.0.1:{PORT} | {LOGIN} / {PASSWORD}',flush=True)
    if os.environ.get('MESAFACIL_NO_BROWSER')!='1': threading.Timer(1,lambda:webbrowser.open(f'http://127.0.0.1:{PORT}')).start()
    ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
