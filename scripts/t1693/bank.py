from pathlib import Path
import zipfile,json,subprocess,time
r=Path('/mnt/v/masseffect/me1-sw2');o=r/'out/profile-owner-fix';t=Path('/tmp/me1-build/t1693/bank');t.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(r/'out/profile-lifecycle-functional-bank/bank-capture.zip') as z:z.extractall(t)
p=t/'adapter.c';s=p.read_text().replace('if(mode!=5)assert(pf_activate(NULL,0)==PF_BIND_OK);','if(mode!=5){lift_guest_context_activate(NULL);assert(!lift_host_active_context_v2);}')
s=s.replace('pf_switch_principal();\n if(mode!=5)', 'lift_guest_context_activate(&shared); /* native-main second reactivation */\n pf_switch_principal();\n if(mode!=5)')
s=s.replace('pthread_join(worker,0);','pthread_join(worker,0);\n assert(!lift_host_active_context_v2 || mode==5);')
p.write_text(s)
cmds=json.loads((t/'commands.json').read_text());logs=[]
for i,c in enumerate(cmds[:9]):
 c=[x.replace('/tmp/me1-build/t1669',str(t)) for x in c];a=subprocess.run(c,capture_output=True,text=True);(o/('bank-build-'+str(i)+'.log')).write_text(a.stdout+a.stderr);assert a.returncode==0,a.stderr
for mode in [1,2,6,5,4]:
 d=o/('mode-'+str(mode)+'-'+str(time.time_ns()));d.mkdir()
 a=subprocess.run([str(t/'bank'),str(mode)],cwd=d,capture_output=True,text=True,timeout=30);(o/('bank-mode-'+str(mode)+'.log')).write_text(a.stdout+a.stderr);assert a.returncode==0,(mode,a.stdout[-2000:],a.stderr)
 logs.append({'mode':mode,'returncode':a.returncode})
(o/'bank-results.json').write_text(json.dumps({'status':'PASS','results':logs,'limits':'host mocked Horizon/GPU; accelerated clock; no physical crash resolution claim'},indent=2));print('bank PASS',logs)
