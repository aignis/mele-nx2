from pathlib import Path
import subprocess,json,hashlib,time
r=Path(__file__).resolve().parents[2];o=Path('/mnt/v/masseffect/me1-sw2/out/t3173')/str(time.time_ns());o.mkdir(parents=True);src=r/'runtime/switch/source';results=[]
cmd=['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-DLIFT_CAPTURE_EXIT_TEST','-Wall','-Wextra','-Werror','-I'+str(src),'-c',str(src/'lift_capture_exit.c'),'-o',str(o/'exit.o')];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
cmd=['c++','-std=c++23','-O1','-pthread','-I'+str(src),'-I'+str(r/'renderer/base133/layers/01'),str(r/'tests/t3173/fixture.cpp'),str(src/'t2736/profile.cpp'),str(src/'t2736/cpu_sample.cpp'),str(o/'exit.o'),'-o',str(o/'fixture')];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
for case in ['success','failure','empty']:
 p=subprocess.run([str(o/'fixture'),str(o/case),case],capture_output=True,text=True);(o/(case+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;results.append({'case':case,'stdout':p.stdout})
receipt={'status':'REAL_WRITERS_BANK_PASS','results':results,'writer_sources':{name:hashlib.sha256((src/'t2736'/name).read_bytes()).hexdigest() for name in ['profile.cpp','cpu_sample.cpp','segments.inc']},'integration':'Production writer wrappers + admission begin(3) + runtime weak poll connected. E3 HUD calls presented only after final draw.','limits':['Production writer sources compiled directly; E3 must port wrapper calls to any additional joint writers and update expected count','HUD confirmation simulated; final NRO legibility and launcher return pending']};(o/'receipt.json').write_text(json.dumps(receipt,indent=2));(o.parent/'latest.json').write_text(json.dumps({'receipt':str(o/'receipt.json')}));print(receipt)

# Compile the production shutdown functions themselves without Switch HID glue.
def function(text,name):
 start=text.index('void '+name+'(');brace=text.index('{',start);depth=1;i=brace+1
 while depth:
  depth+=(text[i]=='{')-(text[i]=='}');i+=1
 return text[start:i]
session=(src/'lift_session.c').read_text();overlay=(src/'lift_overlay.c').read_text();nro=(src/'lift_nro_io.c').read_text()
(o/'shutdown.inc').write_text('\n'.join([function(session,'lift_session_detach_log'),function(session,'lift_session_close_files'),function(overlay,'lift_overlay_shutdown'),function(nro,'lift_log_close')]))
cmd=['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-I'+str(src),'-I'+str(o),str(r/'tests/t3173/shutdown.c'),str(o/'exit.o'),'-o',str(o/'shutdown')];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
shutdown_results=[]
for scenario in ['0','1','2']:
 p=subprocess.run([str(o/'shutdown'),scenario],capture_output=True,text=True);(o/('shutdown-'+scenario+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;shutdown_results.append({'scenario':scenario,'stdout':p.stdout})
receipt['shutdown_bank']=shutdown_results;receipt['shutdown_source_hashes']={name:hashlib.sha256((src/name).read_bytes()).hexdigest() for name in ['lift_session.c','lift_overlay.c','lift_nro_io.c']};(o/'receipt.json').write_text(json.dumps(receipt,indent=2));print(p.stdout)
