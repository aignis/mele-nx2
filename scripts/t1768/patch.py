"""Sealed 133 transformation. Bodies, provider order and activation frame retained."""
from pathlib import Path
import sys
NAMES=[('wcslen',1),('strcasecmp',2),('strncpy',3),('wcsncpy',4),('wcscpy',5),('scePthreadMutexLock',6),('pthread_mutex_lock',7),('scePthreadMutexUnlock',8),('pthread_mutex_unlock',9),('scePthreadGetthreadid',10),('pthread_getthreadid_np',10),('strlen',11),('strcpy',12)]
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def patch_shim(s):
 original=s
 s=once(s,'HleServiceActivation*);','HleServiceActivation*,unsigned);')
 s=once(s,'HleServiceActivation *activation) {\n    uint64_t rdi','HleServiceActivation *activation,unsigned index) {\n    uint64_t rdi')
 for name,num in NAMES:
  if name in ['wcslen','strcasecmp']:
   pat='cached_import_name(name,&p_'+('wlen' if num==1 else 'scase')+',"'+name+'")'
   s=once(s,pat,f'(index=={num} || (!index && {pat}))')
  elif name not in ['scePthreadMutexLock','pthread_mutex_lock','scePthreadMutexUnlock','pthread_mutex_unlock']:
   # Limit replacement to provider body, not lock/can_block selectors.
   a=s.index('static uint64_t hle_dispatch_body(const char *name');b=s.index('\nstatic int has_printf',a)
   body=s[a:b];pat='str_eq(name, "'+name+'")';assert pat in body,name
   body=body.replace(pat,f'(index=={num} || (!index && {pat}))')
   s=s[:a]+body+s[b:]
 s=once(s,'uint64_t hle_dispatch_frame(const char *name,const uint64_t *args,LiftHleResult *result) {','uint64_t hle_dispatch_index133(const char *name,const uint64_t *args,LiftHleResult *result,unsigned index) {')
 s=once(s,'hle_dispatch_body(name,args,result,&activation);','hle_dispatch_body(name,args,result,&activation,index);')
 s=once(s,'hle_dispatch_body(name,args,&result,activation);','hle_dispatch_body(name,args,&result,activation,0);')
 table='\nunsigned hle_resolve133(const char *name) {\n static const struct {const char *name;unsigned index;} table[]={\n'+''.join('{"'+n+'",'+str(i)+'},\n' for n,i in NAMES)+' };\n if(name)for(unsigned i=0;i<sizeof(table)/sizeof(table[0]);i++)if(str_eq(name,table[i].name))return table[i].index;\n return 0;\n}\nuint64_t hle_dispatch_frame(const char *name,const uint64_t *args,LiftHleResult *result) {return hle_dispatch_index133(name,args,result,hle_resolve133(name));}\n'
 # Prototype already supplied by effective hle_call.h for original frame.
 pos=s.index('static uint64_t hle_dispatch_same(HleServiceActivation *activation')
 s=s[:pos]+table+s[pos:]
 # Mutex bodies and all their inner name tests deliberately unchanged; indexed IDs
 # 6..9 must use fallback body name resolution until a separate certified port.
 return '#if !defined(LIFT_HLE_INDEX133) || !LIFT_HLE_INDEX133\n'+original+'\n#else\n'+s+'\n#endif\n'
def patch_dispatch(s):
 original=s
 decl='\nextern unsigned hle_resolve133(const char *);\nextern uint64_t hle_dispatch_index133(const char *,const uint64_t *,LiftHleResult *,unsigned);\n'
 s=once(s,'static void host_shim_hit_inner(const void *shim, uint64_t site, LiftHleCall *call) {',decl+'static void host_shim_hit_inner(const void *shim, uint64_t site, LiftHleCall *call) {')
 s=once(s,'nc_flags[h] = (unsigned short)fl;','nc_flags[h] = (unsigned short)(fl |= hle_resolve133(name)<<12);')
 s=once(s,'hle_dispatch_frame(name, A, &call->result);','hle_dispatch_index133(name, A, &call->result,fl>>12);')
 return '#if !defined(LIFT_HLE_INDEX133) || !LIFT_HLE_INDEX133\n'+original+'\n#else\n'+s+'\n#endif\n'
if __name__=='__main__':
 kind,src,dst=sys.argv[1:];Path(dst).write_text((patch_shim if kind=='shim' else patch_dispatch)(Path(src).read_text()))
