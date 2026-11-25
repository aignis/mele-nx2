"""T95: direct guest ring addressing for real GNM ASC imports atop T93."""
from pathlib import Path
import sys,shutil
source=Path(sys.argv[1]);out=Path(sys.argv[2]);shutil.copytree(source,out)
f=out/'src/core/libraries/gnmdriver/gnmdriver.cpp';s=f.read_text()
s='#include "t8_guest_memory.h"\n'+s
needle='namespace Libraries::GnmDriver {';assert needle in s
s=s.replace(needle,needle+'''
static const u32* AscGuestRing(VAddr address){
#ifdef __SWITCH__
 return T8::GuestCast<const u32*>(address);
#else
 return reinterpret_cast<const u32*>(address);
#endif
}
''',1)
needle='reinterpret_cast<const u32*>(asc_queue.map_addr)';assert s.count(needle)==2;s=s.replace(needle,'AscGuestRing(asc_queue.map_addr)');f.write_text(s)
