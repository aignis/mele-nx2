from pathlib import Path
import subprocess,argparse,json
R=Path(__file__).resolve().parents[2];S=R/'runtime/switch/source';p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--build',type=Path,required=True);a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
(O/'core.cpp').write_bytes((a.build/'variant.cpp').read_bytes())
(O/'lift_cpp_core_model.h').write_text("""#pragma once
#include <stdint.h>
#include <string.h>
void check_read(uint64_t,unsigned);void check_write(uint64_t,unsigned);void trace_cpp_write(uint64_t,unsigned,uint64_t);
#ifdef T1087_COVERAGE
extern uint64_t coverage[186];
#define COVER(i) (++coverage[i])
#define TRACE(a,n,v) trace_cpp_write(a,n,v)
#else
#define COVER(i) ((void)0)
#define TRACE(a,n,v) ((void)0)
#endif
static inline uint64_t rd(unsigned char*m,uint64_t a,unsigned n){check_read(a,n);uint64_t v=0;memcpy(&v,m+a,n);return v;}
static inline uint64_t rd_plain(unsigned char*m,uint64_t a,unsigned n){return rd(m,a,n);}
static inline void wr(unsigned char*m,uint64_t a,unsigned n,uint64_t v){check_write(a,n);TRACE(a,n,v);memcpy(m+a,&v,n);}
static inline void wr_plain(unsigned char*m,uint64_t a,unsigned n,uint64_t v){wr(m,a,n,v);}
static inline void wr_vec(unsigned char*m,uint64_t a,const uint64_t*v){check_write(a,16);TRACE(a,8,v[0]);TRACE(a+8,8,v[1]);memcpy(m+a,v,16);}
""")
(O/'lift_cpp_ordered_access.h').write_text("""#pragma once
template<uint64_t Site>static inline uint64_t rd_site(unsigned char*m,uint64_t a,unsigned n){return rd(m,a,n);}
template<uint64_t Site>static inline void wr_site(unsigned char*m,uint64_t a,unsigned n,uint64_t v){wr(m,a,n,v);}
""")
probe=(R/'tests/t1192/probe.cpp').read_text().replace('#include <asm/hwcap.h>','').replace('(getauxval(AT_HWCAP)&HWCAP_LRCPC)!=0&&!getenv("T1190_DISABLE_RCPC")','0')
probe=probe.replace('void trace_cpp_write(uint64_t a,unsigned n,uint64_t v){record(cw,cn,a,n,v);}', 'static bool portable_reference;void trace_cpp_write(uint64_t a,unsigned n,uint64_t v){if(portable_reference)record(aw,an,a,n,v);else record(cw,cn,a,n,v);}')
probe=probe.replace('int main(int argc,char**argv){',"""extern "C" uint64_t t1190_p_cpp_decode(uint64_t*,unsigned char*,unsigned char*);
extern "C" void t1111_p_cpp_arm_core(uint64_t*s,unsigned char*c){t1190_p_cpp_decode(s,c,(unsigned char*)s[28]);}
extern "C" uint64_t t1190_f_cpp_decode(uint64_t*,unsigned char*,unsigned char*);
extern "C" uint64_t t1190_v_cpp_decode(uint64_t*,unsigned char*,unsigned char*);
extern "C" void t1111_f_arm_core(uint64_t*s,unsigned char*c){t1190_f_cpp_decode(s,c,(unsigned char*)s[28]);}
extern "C" void t1111_f_cpp_arm_core(uint64_t*s,unsigned char*c){t1111_f_arm_core(s,c);}
extern "C" void t1111_v_arm_core(uint64_t*s,unsigned char*c){portable_reference=true;t1190_v_cpp_decode(s,c,(unsigned char*)s[28]);portable_reference=false;}
extern "C" void t1111_v_cpp_arm_core(uint64_t*s,unsigned char*c){t1190_v_cpp_decode(s,c,(unsigned char*)s[28]);}
int main(int argc,char**argv){""")
(O/'probe.cpp').write_text(probe)
cc=['/usr/lib/llvm-19/bin/clang++','-O2','-g','-fno-omit-frame-pointer','-fsanitize=address,undefined','-fno-sanitize-recover=all','-Wall','-Wextra','-Werror','-Wno-unused-label','-Wno-unused-but-set-variable','-Wno-unused-variable']
cmds=[]
def run(c):
 cmds.append(c)
 with (O/'build.log').open('a')as f:subprocess.run(c,check=True,stdout=f,stderr=subprocess.STDOUT)
for v in ['f','v']:run(cc+['-Dlift_cpp_decode_604110=t1190_'+v+'_cpp_decode','-Dlift_cpp_decode_eager_604110=t1192_'+v+'_eager','-Dlift_cpp_decode_flags_604110=t1192_'+v+'_flags']+(['-DT1087_COVERAGE']if v=='v'else [])+['-c',str(O/'core.cpp'),'-o',str(O/(v+'.o'))])
(O/'prior.cpp').write_bytes((S/'lift_cpp_decode.cpp').read_bytes())
run(cc+['-Dlift_cpp_decode_604110=t1190_p_cpp_decode','-c',str(O/'prior.cpp'),'-o',str(O/'p.o')])
run(cc+[str(O/'probe.cpp'),str(O/'f.o'),str(O/'v.o'),str(O/'p.o'),'-o',str(O/'portable')])
v=subprocess.run([str(O/'portable'),'0','1'],capture_output=True,text=True,timeout=120);(O/'run.log').write_text(v.stdout+v.stderr);assert v.returncode==0,v.stdout+v.stderr
(O/'result.json').write_text(json.dumps(dict(status='PASS',commands=cmds,scope='Portable sequential memory model under x86 ASan/UBSan;compare DIGEST with original-checked ARM64 result. Does not cover ARM64 asm,ABI,ordering or concurrency.'),indent=2));print(v.stdout)
