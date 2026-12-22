"""Tests the library and the local server with a temporary library:  python tools/test_app.py"""
import io,json,os,sys,threading,urllib.request,urllib.error,urllib.parse,tempfile,shutil
from pathlib import Path
T=Path(tempfile.mkdtemp()); os.environ['EYELOOM_CONFIG']=str(T/'cfg/config.json')
sys.path.insert(0,str(Path(__file__).resolve().parent.parent)); import eyeloom as E
from PIL import Image
app=E.App(T/'lib'); s=E.ThreadingHTTPServer(('127.0.0.1',0),E.handler(app)); threading.Thread(target=s.serve_forever,daemon=True).start(); U=f'http://127.0.0.1:{s.server_port}'
def req(p,body=None,h={}):
    try:
        r=urllib.request.urlopen(urllib.request.Request(U+p,data=body,headers=h)); return r.status,r.read()
    except urllib.error.HTTPError as e: return e.code,e.read()
tok={'X-Eyeloom':app.token}
def post(n,b,m=None,h=None): c,r=req('/api/'+n,b if isinstance(b,bytes) else json.dumps(b).encode(),{**(tok if h is None else h),**({'X-Meta':urllib.parse.quote(json.dumps(m))} if m else {})}); return c,json.loads(r)
def ok(n,c): print('ok  ' if c else 'FAIL',n); globals().__setitem__('bad',globals().get('bad',0)+(not c))
def img(mode='RGB',size=(3000,1000),f='PNG'):
    b=io.BytesIO(); Image.new(mode,size,0).save(b,f); return b.getvalue()
M={'title':'My Shop','set':'own','project':'P','read':'why','tech':['glow','lone']}
ok('first run has samples',len(app.lib.entries())==33)
ok('page has token',app.token.encode() in req('/')[1]); ok('data.js has no token',app.token.encode() not in req('/data.js')[1])
ok('no token refused',post('add',img(),M,{})[0]==403); ok('foreign host refused',req('/',h={'Host':'evil.com'})[0]==403)
ok('path escape refused',all(req(p)[0]==404 for p in('/../eyeloom.py','/%2e%2e/eyeloom.py','/..%5ceyeloom.py','/media/..%2flibrary.webp')))
c,r=post('add',img(),M); ok('add',c==200 and r['id']=='my-shop'); e=[x for x in app.lib.entries() if x['id']=='my-shop'][0]; ok('resized',(e['w'],e['h'])==(1600,533))
ok('same title gets new id',post('add',img('RGBA'),M)[1]['id']=='my-shop-2'); ok('Bangla title',post('add',img('P'),{**M,'title':'সুন্দর দোকান'})[1]['id']=='image'); 
ok('media served',req('/media/my-shop.webp')[0]==200 and req('/media/image.s.webp')[0]==200)
ok('bad image refused',post('add',b'hello',M)[0]==400); 
for n,m in (('no tech',{**M,'tech':[]}),('5 tech',{**M,'tech':['glow','lone','pop','scale','crop']}),('unknown tech',{**M,'tech':['zzz']}),('nested tech',{**M,'tech':[['glow']]}),('no title',{**M,'title':' '}),('bad set',{**M,'set':'x'})): ok(n+' refused',post('add',img(),m)[0]==400)
ok('bad json',post('edit',b'{{')[0]==400); ok('json list body',post('edit',b'[]')[0]==400)
ok('edit',post('edit',{'id':'my-shop',**M,'title':'New'})[0]==200 and any(x['title']=='New' for x in app.lib.entries())); ok('edit missing',post('edit',{'id':'nope',**M})[0]==400)
ok('remove goes to removed/',post('remove',{'id':'my-shop'})[0]==200 and len(list((T/'lib/removed').rglob('my-shop*.webp')))==2)
ok('remove samples',post('remove-samples',{})[1]['removed']==33 and len(app.lib.entries())==2)
ok('rules saved',post('rules',{'rules':'No faces'})[0]==200 and E.read_config()['rules']=='No faces')
ok('unknown action',post('zzz',{})[0]==400)
# many saves at once must not lose any
ts=[threading.Thread(target=post,args=('add',img(size=(50,50)),{**M,'title':'par'})) for _ in range(12)]; [t.start() for t in ts]; [t.join() for t in ts]; ok('12 saves at once',sum(x['title']=='par' for x in app.lib.entries())==12)
(T/'lib/library.json').write_text('oops'); ok('damaged library explained',b'damaged' in req('/data.js')[1])
s.shutdown(); shutil.rmtree(T); print('failures:',globals().get('bad',0)); sys.exit(bool(globals().get('bad',0)))
