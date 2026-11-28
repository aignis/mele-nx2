from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
tree=out/"pending";shutil.copytree(r/"runtime/bare",tree/"runtime/bare")
subprocess.run(["patch","-p1","-i",str(r/"tests/t672/pending-libc-shims.patch")],cwd=tree,check=True)
b=out/"build-runtime-lift-gfx";b.mkdir()
env=os.environ.copy();env.update(DEVKITPRO="/opt/devkitpro",DEVKITA64="/opt/devkitpro/devkitA64",PATH="/opt/devkitpro/devkitA64/bin:"+env["PATH"])
cmd=["make","-B","-C",str(b),"-f",str(r/"runtime/switch/Makefile.runtime-lift-gfx"),"TOPDIR="+str(r/"runtime/switch"),"ROOT="+str(r),"BARE_ROOT="+str(tree),"VPATH="+str(r/"runtime/switch/source"),"DEPSDIR="+str(b),"GFX_BACKEND=videocore","IO_HLE=1","ME1_NATIVE_2CORE=1","DEFINES=-MD","sw_libc_shims.o"]
(out/"command.json").write_text(json.dumps(cmd,indent=2))
with (out/"build.log").open("w") as log:p=subprocess.run(cmd,env=env,stdout=log,stderr=log)
p.check_returncode();obj=b/"sw_libc_shims.o";assert obj.stat().st_size>0
assert "lift_resolution_log.h" in (b/"sw_libc_shims.d").read_text()
nm=subprocess.check_output(["nm",str(obj)],text=True);assert "lift_session_log_line" in nm
(out/"result.json").write_text(json.dumps({"scope":"Pending patch disposable Switch production FIOS object; no NRO or link","sha256":hashlib.sha256(obj.read_bytes()).hexdigest()},indent=2))
print("PASS pending Switch FIOS object; LIFT_GFX production make path")
