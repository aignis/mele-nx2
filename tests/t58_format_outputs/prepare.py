from pathlib import Path
import subprocess,importlib.util
root=Path(__file__).resolve().parents[2]
def generate(raw,patch,notes=False,helpers=True):
 raw=raw.replace('extern uint8_t guest[];','extern uint8_t *guest;');a=raw.index('static int64_t sh_call(uint64_t op, uint64_t *block) {');depth=0
 for i in range(raw.index('{',a),len(raw)):
  if raw[i]=='{':depth+=1
  elif raw[i]=='}':
   depth-=1
   if not depth:z=i+1;break
 raw=raw[:a]+'extern int64_t host_sh_call(uint64_t,uint64_t*);\nstatic int64_t sh_call(uint64_t op,uint64_t *b){return host_sh_call(op,b);}\n'+raw[z:]
 raw=subprocess.run(['sed','-f',str(patch)],input=raw,capture_output=True,text=True,check=True).stdout.replace('cntpct_el0','cntvct_el0')
 raw=raw.replace('#define LIBC_TABLES_OFF 0x05F00000u','#define LIBC_TABLES_OFF 0x0C000000u')
 if notes:
  raw=raw.replace('typedef struct {\n    int is_va;','void t58_model_note(uint64_t,uint64_t);\ntypedef struct {\n    int is_va;',1)
  for old,new in [
   ('((uint16_t *)(void *)b->out)[b->len] = (uint16_t)c;','{ ((uint16_t *)(void *)b->out)[b->len] = (uint16_t)c; t58_model_note((uint64_t)(b->out-guest)+b->len*2,2); }'),
   ("b->out[b->len] = (uint8_t)(c > 0xff ? '?' : c);","{ b->out[b->len] = (uint8_t)(c > 0xff ? '?' : c); t58_model_note((uint64_t)(b->out-guest)+b->len,1); }"),
   ('*gpo += 8;','*gpo += 8; t58_model_note(ap->va,4);'),('*fpo += 16;','*fpo += 16; t58_model_note(ap->va+4,4);'),('*ovf += 8;','*ovf += 8; t58_model_note(ap->va+8,8);'),
   ('b.out[0] = 0;','b.out[0] = 0; t58_model_note(dst,1);'),('b.out[1] = 0;','{ b.out[1] = 0; t58_model_note(dst+1,1); }'),
   ('((uint16_t *)(void *)b.out)[z] = 0;','{ ((uint16_t *)(void *)b.out)[z] = 0; t58_model_note(dst+z*2,2); }'),('b.out[z] = 0;','{ b.out[z] = 0; t58_model_note(dst+z,1); }')]:
   assert old in raw,old;raw=raw.replace(old,new)
 if helpers:raw+='\nint t58_try_format_lock(void){int ok=lift_mutex_try_lock(&format_lock);if(ok)lift_mutex_unlock(&format_lock);return ok;}\n'
 if helpers and 'while (format_busy)' in raw:
  raw=raw.replace('while (format_busy) if (lift_cond_wait_ns(changed, &format_lock, UINT64_MAX)) abort();','extern void t58_format_waiting(void); while (format_busy) {t58_format_waiting(); if (lift_cond_wait_ns(changed, &format_lock, UINT64_MAX)) abort();}')
 return raw
spec=importlib.util.spec_from_file_location('t54_prepare',root/'tests/t54_heap_writes/prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
def model_flags():
 names={a:b.replace('t54_','t58_') for a,b in p.model_names.items()};names.update(t58_try_format_lock='t58_model_try_format_lock')
 return ['-D'+a+'='+b for a,b in names.items()]
def fast_source(raw):return raw.replace('__asm__ volatile("mrs %0, cntvct_el0" : "=r"(value));','value=0;')

def math_source(raw):return raw.replace('extern uint8_t guest[];','extern uint8_t *guest;')
