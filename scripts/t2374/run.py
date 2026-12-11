"""Regenerate isolated synthetic publish guest; build and run native runtime under QEMU."""
import hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ART=Path(os.environ.get("MINI_ARTIFACT_ROOT", "V:/masseffect/me1-sw2"))
OUT=ART/"out/t2374"
OUT.mkdir(parents=True,exist_ok=True)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,log,timeout=120):
    start=time.monotonic()
    with log.open("w") as f:
        try:
            proc=subprocess.run(cmd,cwd=ROOT,capture_output=True,timeout=timeout)
            rc=proc.returncode
            f.write(proc.stdout.decode(errors="replace")+"\nSTDERR:\n"+proc.stderr.decode(errors="replace"))
        except subprocess.TimeoutExpired: rc=124
    return dict(command=cmd,returncode=rc,seconds=time.monotonic()-start,log=str(log),sha256=sha(log))
case=sys.argv[1] if len(sys.argv)>1 else "publish"
assert case in ("publish","publish-relaxed")
if case=="publish-relaxed":
    assert json.loads((OUT/"publish-receipt.json").read_text())["status"]=="PASS_NATIVE_PUBLISH"
# Effective pinned preparer is saved, never modifies E4's prepare_mini.py.
source=subprocess.check_output(["git","show","1a8a17a6:scripts/prepare_mini.py"],cwd=ROOT).decode()
source=source.replace('ROOT = Path(__file__).resolve().parent.parent',f'ROOT = Path({str(ROOT)!r})')
source=source.replace('ROOT / "out" / "minilift" / name',f'Path({str(OUT)!r}) / name')
source=source.replace('"-compile=false",','"-compile=false", "-tso='+('false' if case=="publish-relaxed" else 'true')+'",')
prep=OUT/(case+"-prepare-effective.py");prep.write_text(source)
evidence={"case":case,"ME1_NATIVE_THREADS":"1","tso":case=="publish","timeout_seconds":60,"preparer_commit":"1a8a17a6776c6c6d004d6193f3a34ef39762c1a3","preparer_sha256":sha(prep)}
evidence["generation"]=run([sys.executable,str(prep),case],OUT/(case+"-generation.log"))
(OUT/(case+"-receipt.json")).write_text(json.dumps(evidence,indent=2)+"\n")
assert evidence["generation"]["returncode"]==0,evidence
print("generated",case)

def linux(p):
    s=str(p).replace("\\","/")
    return "/mnt/"+s[0].lower()+s[2:] if len(s)>1 and s[1]==":" else s
caseout=OUT/case
sources=["tests/minilift/mini_publish.c","tests/minilift/native_linux.c","tests/minilift/guest_sync_stubs.c","tests/minilift/mini_adapter.c","tests/minilift/mini_native_support.c","tests/minilift/mini_sync_support.c","tests/minilift/Makefile","scripts/t2374/run.py","runtime/switch/source/lift_threads.c","runtime/switch/source/lift_sync.c","runtime/bare/guest_context.c"]
evidence["project_commit"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
evidence["sources"]={p:sha(ROOT/p) for p in sources}
evidence["generator_executable"]={"path":r"C:/src/PS4Recomp/ps4-recomp.exe","sha256":sha(Path("C:/src/PS4Recomp/ps4-recomp.exe")),"limit":"Existing executable used by pinned preparer; source-to-binary origin not accredited here"}
evidence["artifacts"]={str(p.relative_to(OUT)):sha(p) for p in [caseout/"guest.elf",caseout/"config.mk",caseout/"code_000.s",caseout/"dispatch_gen.c",caseout/"lift/guest_image.bin"]}
evidence["build"]=run(["wsl","-d","Ubuntu","--","make","-B","-C",linux(ROOT/"tests/minilift"),"CASE="+case,"OUT="+linux(caseout),"host"],OUT/(case+"-build.log"))
assert evidence["build"]["returncode"]==0,evidence["build"]
binary=caseout/("mini-"+case+"-host")
evidence["binary_sha256"]=sha(binary)
evidence["map_sha256"]=sha(Path(str(binary)+".map"))
linkmap=Path(str(binary)+".map").read_text()
assert "lift_wait_clock_ns" in linkmap and "pthread_create" in linkmap and "me1_thread_launch" in linkmap
cmd=["wsl","-d","Ubuntu","--","env","ME1_NATIVE_THREADS=1","timeout","60s","qemu-aarch64-static",linux(binary),linux(caseout/"lift/guest_image.bin")]
evidence["execution"]=run(cmd,OUT/(case+"-run.log"),timeout=70)
log=(OUT/(case+"-run.log")).read_text()
main=re.search(r"MINI_NATIVE_MAIN tid=(\d+) enabled=1",log)
tids=sorted(set(re.findall(r"MINI_NATIVE_MARK tid=(\d+)",log)))
evidence["main_tid"]=main.group(1) if main else None
evidence["mark_tids"]=tids
evidence["status"]="PASS_NATIVE_PUBLISH" if evidence["execution"]["returncode"]==0 and "PASS iterations=200000 failures=0 slot_reused=200000" in log and "WORKER native begin" in log and main and len(tids)==2 and "LIFT_NATIVE_START" in log else "FAIL_CONTROL_CHAIN"
evidence["limits"]=["Synthetic publication only, no whole-game/stress/performance claim", "Profiler disabled via explicit adapter; terminal diagnostic forwarded to stderr", "Relaxed variant uses guest relaxed atomics and explicit -tso=false; not accreditation of the full T2354 corpus"]
(OUT/(case+"-receipt.json")).write_text(json.dumps(evidence,indent=2)+"\n")
print(evidence["status"],case,"tids",tids)
assert evidence["status"]=="PASS_NATIVE_PUBLISH"
