"""T1223 (ABI compartida de imports): generator + real strict LTO consumer.
High addresses prevent the historical swapped-width declaration from passing.
"""
from pathlib import Path
import json,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[1]
def main():
 with tempfile.TemporaryDirectory(prefix='t1223-import-slots-') as td:
  p=Path(td);(p/'manifest.json').write_text(json.dumps({'imports':[{'vaddr':0x123456789abc,'type':7,'nid':'testA'},{'vaddr':0x2200048,'type':1,'nid':'testB'}]}));(p/'names.csv').write_text('testA TestA\ntestB TestB\n')
  subprocess.run([sys.executable,str(R/'tools/gen_imports.py'),str(p/'manifest.json'),str(p/'names.csv'),str(p)],check=True)
  (p/'consumer.c').write_text('''#include "imports_gen.h"
#include <stddef.h>
_Static_assert(sizeof(import_slot)==32,"stride");
_Static_assert(offsetof(import_slot,vaddr)==0,"vaddr offset");
_Static_assert(offsetof(import_slot,type)==8,"type offset");
_Static_assert(offsetof(import_slot,fn)==16,"fn offset");
_Static_assert(offsetof(import_slot,name)==24,"name offset");
int main(void) {
 if(import_slots_len!=2) return 1;
 if(import_slots[0].vaddr!=0x123456789abcULL || import_slots[0].type!=7) return 2;
 if(import_slots[1].vaddr!=0x2200048 || import_slots[1].type!=1) return 3;
 if(!import_slots[0].fn || !import_slots[0].name) return 4;
 import_slots[0].fn(); return 0;
}
''')
  for lto in [False,True]:
   args=['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Werror=lto-type-mismatch']+(['-flto'] if lto else [])+[str(p/'imports_gen.c'),str(p/'consumer.c'),'-o',str(p/'gate')]
   subprocess.run(args,check=True);subprocess.run([str(p/'gate')],check=True)
  print('PASS generated shared ABI: 64-bit addresses, field offsets, stride, values, normal and strict LTO')
if __name__=='__main__':main()
