"""Extract real guest reader/consumer/override instructions. Does not execute a guest frame."""
from pathlib import Path
import hashlib,json,subprocess,sys
image=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
data=image.read_bytes()
sha=hashlib.sha256(data).hexdigest()
assert sha=="f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a",sha
for at,name in [(0x1dd9172,"UseFixedScale"),(0x1dd9146,"FixedScreenPercentage")]:
 assert data[at:at+len(name)*2]==name.encode("utf-16le")
sections=[("config-reader",0x1490c7d,0x1490e79),
 ("scale-consumer",0xe47c15,0xe47d20),
 ("settings-enabled-override",0x179aa10,0x179aaa6),
 ("runtime-profile-override",0x16c6500,0x16c6677)]
for name,start,end in sections:
 raw=out/(name+".bin");raw.write_bytes(data[start:end])
 asm=subprocess.check_output(["objdump","-D","-b","binary","-m","i386:x86-64","--adjust-vma="+hex(start),str(raw)],text=True)
 (out/(name+".asm")).write_text(asm)
result={"image_sha256":sha,"reader":"0x1490a50: UseFixedScale -> object+0x584; FixedScreenPercentage -> object+0x588",
 "consumer":"0xe47c28 gates on global Enabled 0x2770330, view flag object+0x20 bit0x40, r15d==0; then UseFixedScale 0x2770324 and percentage 0x2770328",
 "override":"0x179aa10: ebx=(object+0x264 == 1); writes DynamicResolution.Enabled through 0x6c8f70 then stores ebx in global 0x2770330 at 0x179aa92",
 "other_writer":"0x16c659a unconditionally enables global; initialization writes vector spanning global at 0x149ddf7",
 "limits":"Static paths only. No run65 state of Enabled, view flags or option+0x264 available. Does not prove which gate bypassed fixed scale, nor sustained fixed720/Original frame behavior."}
(out/"result.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
