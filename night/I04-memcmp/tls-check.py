from pathlib import Path
import json,struct
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I04-memcmp';v=json.loads((O/'verification.json').read_text());z={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],z)
a,sa,ya,_=z['read'](R/v['parent']['elf_final']['path']);b,sb,yb,_=z['read'](R/v['artifacts']['elf_final']['path']);x=sa['.tdata'];y=sb['.tdata'];print(x,y)
for i in range(0,x[5]-7,8):
 if a[x[4]+i:x[4]+i+8]!=b[y[4]+i:y[4]+i+8]:
  old=struct.unpack_from('<Q',a,x[4]+i)[0];new=struct.unpack_from('<Q',b,y[4]+i)[0];names=[n for n,t in ya.items() if t[4] and t[3]<=old<t[3]+t[4] and n in yb and old-t[3]==new-yb[n][3]];print(i,hex(old),hex(new),names)
