from pathlib import Path
import re,subprocess,hashlib
root=Path(__file__).resolve().parents[1]
bank=Path('V:/masseffect/me1-sw2/out/wt-e3-vcore/out/e3-compute-cache-original-metadata-v6')
out=root/'out/e2-f952-p0';out.mkdir(parents=True,exist_ok=True)
src=root/'renderer/offscreen/e2_f952_p0.cpp'
rsp=(bank/'f952_compute_cache_probe.cpp.rsp').read_text(); rsp=rsp[:rsp.rfind(' /c ')]
rsp+=' /I"V:/masseffect/me1-sw2/out/wt-e3-f952-images/renderer/offscreen" /I"C:/src/shadPS4/externals/libpng" /I"C:/src/shadPS4/build/externals/libpng" /c "'+str(src)+'" /Fo"'+str(out/'p0.obj')+'"'
(out/'compile.rsp').write_text(rsp)
def call(cmd,log,cwd=None):
 p=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True);(out/log).write_text(p.stdout+p.stderr,encoding='utf8');print(log,p.returncode,flush=True);print((p.stdout+p.stderr)[-4000:]);p.check_returncode()
call(['C:/Program Files/LLVM/bin/clang-cl.exe','@'+str(out/'compile.rsp')],'compile.log')
rsp=(bank/'link.rsp').read_text();rsp=re.sub(r'/OUT:"[^"]+"',lambda m:'/OUT:"'+str(out/'p0.exe')+'"',rsp);rsp=re.sub(r'/MAP:"[^"]+"',lambda m:'/MAP:"'+str(out/'p0.map')+'"',rsp);rsp=rsp.replace('"'+str(bank/'f952_compute_cache_probe.cpp.obj')+'"','"'+str(out/'p0.obj')+'"');rsp+=' "C:/src/shadPS4/build/externals/libpng/libpng16_static.lib"';(out/'link.rsp').write_text(rsp)
call(['C:/Program Files/LLVM/bin/lld-link.exe','@'+str(out/'link.rsp')],'link.log','C:/src/shadPS4/build')
print('sha256',hashlib.sha256((out/'p0.exe').read_bytes()).hexdigest())
