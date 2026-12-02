from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');D=R/'out/night-20261201';P=D/'I01-dispatch-control';repo='/home/icasula/e1-spin-fastpath/src'
r=json.loads((D/'upload-receipt-I01.json').read_text());assert r['verification'] and r['remote_size']==r['bytes']==190664760
ls=json.loads((D/'sd-list-I01.json').read_text());entries=ls['directories'][0]['entries'];names=[n for n in entries if n.endswith('.nro') and n.startswith(('N01-','N02-','N03-','M01-','I01-','L01-'))];assert len(names)==5,names
m=D/'MANANA.md';s=m.read_text();lines=s.splitlines()
for i,t in enumerate(lines):
 if t.startswith('Ruta corta de cuatro ejecuciones:'):lines[i]='Ruta corta maxima de cuatro ejecuciones: 133 -> I01 -> N02 -> N03. Misma configuracion, CPU de fabrica 998 MHz, mismo guardado y punto en Normandy; permanecer quieto 60 segundos tras aparecer la escena.'
 elif t.startswith('2. /switch/'):lines[i]='2. /switch/I01-dispatch-control-ME1.nro: control sobre 133 con todas las DMB conservadas y dispatcher contador1a+hash1b. No permite atribuir ganancia individual al contador o hash. Si falla, detener.'
 elif t.startswith('3. /switch/'):lines[i]='3. /switch/N02-indirect-counter-ME1.nro: N01 mas contador1a condicionado. Si falla N02, no ejecutar N03.'
 elif t.startswith('M01-140'):lines[i]='N01-139-no-stack-dmb-ME1.nro y M01-140-no-corpus-dmb-ME1.nro quedan opcionales, fuera de las cuatro ejecuciones. Ambos debilitan barreras; no sustituyen un paso fallido.'
 elif t.startswith('Cupo tras N03:'):lines[i]='Cupo tras I01: 5/10 NRO nuevos, listado SD contrastado en sd-list-I01.json. Recibo upload-receipt-I01.json: SIZE remoto 190664760; SHA256 '+r['sha256']+'. Recibos anteriores conservados. Laboratorio renderer separado.'
m.write_text('\n'.join(lines)+'\n')
with (D/'STATUS.md').open('a') as f:f.write('\n- T1801: I01 entregado en /switch/I01-dispatch-control-ME1.nro, SIZE190664760, SHA256 '+r['sha256']+'. Review/startup/ISA ligados a verification42208545 aprobados. Control sobre133 con DMB conservadas y contador1a+hash1b; ganancia individual no atribuible. Cupo real5/10 segun sd-list-I01.json. Ruta maxima4:133 -> I01 -> N02 -> N03; si fallaN02 no ejecutarN03. N01/M01 opcionales. Prueba fisica pendiente.\n')
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1789-I01/publication-t1801-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
parent=json.loads((P/'isa-evidence-t1797/publication.json').read_text())['commit'];branch='entrega/1801-upload-I01';assert not git('branch','--list',branch)
(D/'closure-I01-t1801.json').write_text(json.dumps(dict(parent=parent,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),quota=5,new_NRO_names=names,tree_status=git('status','--porcelain'),free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}),indent=2))
git('read-tree',parent)
paths=[D/n for n in ['MANANA.md','STATUS.md','upload-receipt-I01.json','gates-I01.json','sd-list-I01.json','closure-I01-t1801.json','upload-I01-t1801.py','publish-I01-t1801.py']]+[P/'review-final.txt',P/'startup-review.txt']
for p in paths:
 obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
c=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1801: deliver approved I01 and update four-run physical route\n');git('update-ref','refs/heads/'+branch,c);git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==c
(D/'publication-I01-t1801.json').write_text(json.dumps(dict(branch=branch,commit=c,remote=remote),indent=2));print(branch,c,'push verified',remote)
