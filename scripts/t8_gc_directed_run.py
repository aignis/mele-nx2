"""Run the same GC ELF with protected/old ordering and unique GPU patterns."""
from pathlib import Path
import os, subprocess, sys, json, re, hashlib
base=Path(sys.argv[1]).resolve()
layer=Path.home()/"e3-bink-diag-20261124/bankfix-20261124-0556/validation-layer/usr"
rows=[]
for label, negative in [("positive",False),("negative",True)]:
    root=base/("directed-"+label)
    root.mkdir()
    (root/"user-data").mkdir()
    env=dict(os.environ,T8_FORCE_BUFFER_GC="1",T8_GC_PATTERN_TEST="1",T8_GC_PREWARM="1",
             T8_GC_PRIORITY_TEST="1",T8_GC_NONCOHERENT="1",T8B_SUBMIT_PROBE="0",
             XDG_DATA_HOME=str(root/"user-data"),SDL_AUDIO_DRIVER="dummy",SDL_VIDEODRIVER="x11",LP_NUM_THREADS="1")
    if negative: env["T8_GC_NEGATIVE"]="1"
    else:
        env.update(VK_INSTANCE_LAYERS="VK_LAYER_KHRONOS_validation",VK_LAYER_PATH=str(layer/"share/vulkan/explicit_layer.d"),LD_LIBRARY_PATH=str(layer/"lib/x86_64-linux-gnu")+":"+env.get("LD_LIBRARY_PATH",""))
    command=["xvfb-run","-a","-e",str(root/"xvfb.log"),"-s","-screen 0 1280x720x24 -extension GLX",str(base/"native/native-replay"),str(Path.home()/"e3-t5-f952-20261123/capture/manifest-ext4.json"),"0x56420000"]
    (root/"recipe.json").write_text(json.dumps({"command":command,"environment":{k:v for k,v in env.items() if k.startswith(("T8","VK_","SDL_","LP_","XDG_","LD_LIBRARY"))}},indent=2))
    proc=subprocess.run(command,cwd=root,env=env,text=True,capture_output=True,timeout=180)
    log=proc.stdout+proc.stderr
    (root/"run.log").write_text(log)
    row = {
        "label": label,
        "rc": proc.returncode,
        "log_sha256": hashlib.sha256(log.encode()).hexdigest(),
        "pattern_error": "GC pattern mismatch" in log,
        "readback_error": "GC readback differs from the real GPU staging bytes" in log,
        "priority_error": "priority ring corruption" in log,
        "equal_false": log.count("equal=false"),
        "priority_pass": log.count("T8_GC_PRIORITY_BYTES_PASS"),
        "invalidations": log.count("T8_GC_INVALIDATE_AFTER_GPU"),
        "wraps": log.count("T8_GC_WRAP"),
        "finishes": log.count("T8_GC_DRAIN_FINISH"),
        "vuid": sorted(set(re.findall(r"VUID-[A-Za-z0-9-]+", log))),
    }
    rows.append(row)
    print(json.dumps(row),flush=True)
(base/"directed-results.json").write_text(json.dumps(rows,indent=2))
assert rows[0]["rc"] == 0 and rows[0]["priority_pass"] > 0 and rows[0]["invalidations"] > 0
# The negative control must crash on a deferred-readback integrity check that the
# old ordering (no pre-wrap drain, normal callbacks held to batch end) reintroduces.
# Which marker fires depends on where the wrapped allocation lands relative to the
# pending readbacks: "GC pattern mismatch" (staging source overwritten), "priority
# ring corruption" (priority probe overwritten), or the byte-for-byte "GC readback
# differs" assert (guest copy no longer matches the staging bytes).
corruption_detected = (rows[1]["pattern_error"] or rows[1]["readback_error"]
                       or rows[1]["priority_error"])
assert rows[1]["rc"] != 0 and corruption_detected
