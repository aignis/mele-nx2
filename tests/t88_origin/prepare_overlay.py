import re,sys
from pathlib import Path
src=Path(sys.argv[1]).read_text()
for pc in [0x604f60,0x605045,0x60504a,0x605073,0x605077]:
 marker=re.compile(r"(?m)^(    // 0x"+format(pc,"x")+r":.*)$")
 assert len(marker.findall(src))==1, hex(pc)
 name="t88_origin_"+format(pc,"x")
 src=marker.sub(".global "+name+"\n"+name+":\n"+r"\1",src)
Path(sys.argv[2]).write_text(src)
