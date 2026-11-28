from pathlib import Path
import ctypes,hashlib,json,shutil,subprocess,sys,tempfile
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
real=Path(sys.argv[2]);data=real.read_bytes();assert hashlib.sha256(data).hexdigest()=="5c79bde2e405ba73381ad286b63f167f9ab8b75f5c38c2b5647c8c4282aa361a"
# Only this temporary copy receives the shared-file patch. Production remains untouched.
with tempfile.TemporaryDirectory(prefix="t672-config-") as tmp:
 t=Path(tmp)
 for d in ["runtime/bare","runtime/switch/source","tests/t626"]:shutil.copytree(r/d,t/d)
 subprocess.run(["patch","-p1","-i",str(r/"tests/t672/pending-libc-shims.patch")],cwd=t,check=True)
 wrapper=t/"parser.c";wrapper.write_text('#include "'+str(t/'runtime/bare/lift_resolution_config.h')+'"\nint transform(const unsigned char*s,size_t n,unsigned char*d,size_t c,size_t*o){return resolution_rewrite(s,n,d,c,o,0);}')
 subprocess.run(["cc","-shared","-fPIC",str(wrapper),"-o",str(t/"parser.so")],check=True)
 lib=ctypes.CDLL(str(t/"parser.so"));lib.transform.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)]
 dst=ctypes.create_string_buffer(1048576);n=ctypes.c_size_t();assert lib.transform(data,len(data),dst,len(dst),ctypes.byref(n))
 expected=bytearray(dst.raw[:n.value]);assert expected[0x77440:0x77444]==b"1\0"+b"5\0";expected[0x77440:0x77444]=b"0\0"+b"1\0"
 (t/"source").write_bytes(data);(t/"expected").write_bytes(expected);(t/"bad").write_bytes(data[:-1])
 f=t/"tests/t626/fios.c";s=f.read_text();s=s.replace('#include <assert.h>','#include <assert.h>\n#include "../../runtime/switch/source/lift_session.h"\nint lift_diag_enabled(void){return 0;}')
 s=s.replace('assert(argc==5);','assert(argc==6);assert(!lift_diag_enabled());\n assert(lift_session_reserve(argv[5],"00000000000000000000000000000672",1,2));\n char logpath[512];snprintf(logpath,sizeof logpath,"%s/t8-telemetry.log",lift_session_directory());assert(lift_session_attach_path(logpath));\n assert(freopen("/dev/null","w",stdout));');f.write_text(s)
 cmd=["cc","-DLIFT_GFX=1","-D_GNU_SOURCE","-std=c11","-O2","-pthread",str(f),str(t/"runtime/switch/source/lift_overlay.c"),str(t/"runtime/switch/source/lift_session.c"),"-Wno-stringop-overflow","-o",str(t/"fios")]
 subprocess.run(cmd,check=True);rows=[]
 for name,source,mode,reject in [("applied","source",1,0),("error","bad",1,1)]:
  dest=out/name;subprocess.run([str(t/"fios"),str(t/source),str(t/"expected"),str(mode),str(reject),str(dest)],check=True)
  logs=list(dest.rglob("t8-telemetry.log"));assert len(logs)==1;text=logs[0].read_text()
  if name=="applied":
   for tag in ["stage=candidate","stage=source_open","stage=source_read","stage=transformed","RESOLUTION CONFIG","applied: Enabled=TRUE","stage=guest_delivery"]:assert tag in text,tag
   assert text.count("stage=guest_delivery")==1
  if name=="error":assert "RESOLUTION ERROR" in text and "stage=guest_delivery" not in text
  rows.append({"mode":name,"log":str(logs[0]),"sha256":hashlib.sha256(logs[0].read_bytes()).hexdigest()})
 (out/"result.json").write_text(json.dumps({"scope":"Pending patch on disposable source; real archive through production FIOS HLE size/stat/open/read/pread/seek, LIFT_GFX=1 stdout discarded diag=0; not final NRO or physical measurement","runs":rows,"compile":cmd},indent=2))
 print("PASS real Coalesced FIOS transformed/delivered + rejected ERROR; LIFT_GFX=1 diag=0 stdout discarded")
