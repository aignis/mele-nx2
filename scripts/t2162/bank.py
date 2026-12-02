"""Differential execution of literal pre/post #5796 with real Boost ICL."""
import json,pathlib,subprocess,sys
R=pathlib.Path(sys.argv[1]);O=pathlib.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
recipe=json.loads((R.parent/'recipe.json').read_text());gp='renderer/base133/base/video_core/renderer_vulkan/vk_rasterizer.h'
old=subprocess.check_output(['git','-C',recipe['source_repo'],'show',recipe['base_commit']+':'+gp],text=True)
new=(R/gp).read_text()
def method(s):
    a=s.index('    template <typename Func>\n    void ForEachMappedRangeInRange');b=s.index('\nprivate:',a)
    return s[a:b]
cpp=r'''
#include <boost/icl/interval_set.hpp>
#include <cassert>
#include <random>
#include <vector>
#include <iostream>
using u64=uint64_t;using VAddr=u64;
namespace Common {int held=0;struct RecursiveSharedLock {RecursiveSharedLock(int&){++held;}~RecursiveSharedLock(){--held;}};}
'''
for name,text in [('Reference',old),('Candidate',new)]:
    cpp+='struct '+name+'{boost::icl::interval_set<VAddr> mapped_ranges;int mapped_ranges_mutex;'+method(text)+'};\n'
cpp+=r'''
int main(){using Set=boost::icl::interval_set<VAddr>;using I=Set::interval_type;std::mt19937_64 rng(5796);size_t queries=0;
for(int trial=0;trial<120;++trial){Reference r;Candidate c;
 for(int j=0;j<40;++j){u64 a=rng()%512,n=rng()%80;r.mapped_ranges.add(I::right_open(a,a+n));}
 if(trial==0)r.mapped_ranges.clear();
 if(trial==1){r.mapped_ranges.clear();for(u64 a:{0ULL,40ULL,100ULL,1ULL<<36})r.mapped_ranges.add(I::right_open(a,a+10));}
 c.mapped_ranges=r.mapped_ranges;auto before=c.mapped_ranges;
 for(int q=0;q<160;++q){u64 a=q<100?u64(q*5):rng()%600,n=q<5?u64(q):rng()%180;
  if(q==159){a=(1ULL<<36)+2;n=4;}
  std::vector<I> x,y;r.ForEachMappedRangeInRange(a,n,[&](auto v){assert(Common::held==1);x.push_back(v);});
  c.ForEachMappedRangeInRange(a,n,[&](auto v){assert(Common::held==1);y.push_back(v);});
  assert(x==y);assert(Common::held==0);assert(before==c.mapped_ranges);++queries;
 }
}
std::cout<<queries<<" mapped-range differential queries PASS\n";
}
'''
if '--nonempty-only' in sys.argv:
    cpp=cpp.replace('std::vector<I> x,y;', 'if(n==0)n=1;std::vector<I> x,y;')
(O/'bank.cpp').write_text(cpp)
boost_includes=[a for a in recipe['units'][0]['command'] if a.startswith('-I') and 'ext-boost' in a]
subprocess.run(['g++',*boost_includes,'-std=c++23','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(O/'bank.cpp'),'-o',str(O/'bank')],check=True)
p=subprocess.run([str(O/'bank')],text=True,capture_output=True);(O/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(O/'bank.json').write_text(json.dumps(dict(status='PASS_NONEMPTY_ONLY' if '--nonempty-only' in sys.argv else 'PASS',queries=int(p.stdout.split()[0]),literal_methods=True,boost_icl=True,sanitizers=['ASan','UBSan'],cases=['empty set','gaps','boundaries','clipped intervals','merged intervals','high addresses','callback order','lock lifetime','unchanged set'],zero_size_excluded='--nonempty-only' in sys.argv),indent=2));print(p.stdout)
