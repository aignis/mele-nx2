import pathlib,subprocess,json,hashlib,statistics,os
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2173-bucket-measure';O.mkdir(exist_ok=True)
a=(R/'out/t2149-5219-walk/bank/bank.cpp').read_text();b=(R/'out/t2154-bucket-entry/bank/bank.cpp').read_text()
# Both generated banks contain literal committed methods and the identical T2040 corpus.
start=a.index('int main()'); end=a.index(' // Verify callback order',start)
body=a[start:end]
# Retain the original 800 trials, registration/reused IDs and 153600 query comparisons.
body=body.replace('int main(){','int once(){').replace('std::cout','std::cout')
body+='}return 0;}\n'
common=a[:start].replace('#include <cassert>','#include <cassert>\n#include <chrono>\n#include <ctime>')
# Preserve original correctness checks; time all literal variants separately through replacement.
result=dict(task='T2173',seed=5240,warmup=5,repetitions=21,limits=['PC fake images, std::map and vector substitute for small_vector','CPU includes identical fixture construction, registration and correctness checks; not isolated iterator CPU','No Switch2 inference; bucket footprint is payload only'])
for name,source in [('before',a),('walk',a),('bucket',b)]:
 prefix=source[:source.index('int main()')]
 # Select the literal Reference for before; literal Candidate for each phase.
 which='Reference' if name=='before' else 'Candidate'
 selected=prefix+body.replace('Reference r;Candidate c;',which+' r;'+which+' c;')
 # Remove assertion specific to the first-page candidate? all three share #5240.
 selected+='int main(){for(int i=0;i<5;++i)once();for(int i=0;i<21;++i){auto t=std::clock();once();std::cout<<uint64_t(double(std::clock()-t)*1e9/CLOCKS_PER_SEC)<<std::endl;}}'
 selected=selected.replace('#include <cassert>','#include <cassert>\n#include <chrono>\n#include <ctime>')
 p=O/(name+'.cpp');p.write_text(selected);exe=pathlib.Path('/tmp/me1-build/t2173')/name;exe.parent.mkdir(exist_ok=True,parents=True)
 cc=['g++','-std=c++23','-O3',str(p),'-o',str(exe)]
 q=subprocess.run(cc,capture_output=True,text=True);(O/(name+'-compile.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr
 q=subprocess.run(['taskset','-c',str(min(os.sched_getaffinity(0))),str(exe)],capture_output=True,text=True);(O/(name+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr
 values=list(map(int,q.stdout.split()));result[name]=dict(median_ns=statistics.median(values),mean_ns=statistics.mean(values),stdev_ns=statistics.stdev(values),min_ns=min(values),max_ns=max(values),sha256=hashlib.sha256(selected.encode()).hexdigest())
 countsrc=selected[:selected.rindex('int main()')]
 countsrc=countsrc.replace('struct Image {','struct Counter {static inline size_t reads=0,appends=0,flags=0,payload=0,entries=0;}; struct Image {')
 pos=countsrc.index('struct Reference')
 countsrc=countsrc[:pos]+'struct Slots:std::vector<Image>{Image& operator[](size_t i){++Counter::reads;return std::vector<Image>::operator[](i);}};\n'+countsrc[pos:]
 countsrc=countsrc.replace('std::vector<Image> slot_images','Slots slot_images')
 countsrc=countsrc.replace('images.push_back(image_id);','++Counter::appends;images.push_back(image_id);')
 countsrc=countsrc.replace('image.flags |= ImageFlagBits::Picked;','++Counter::flags;image.flags |= ImageFlagBits::Picked;').replace('slot_images[image_id].flags &= ~ImageFlagBits::Picked;','++Counter::flags;slot_images[image_id].flags &= ~ImageFlagBits::Picked;')
 countsrc=countsrc.replace('for(int mode:', 'for(auto& [p,v]:c.page_table.pages){Counter::entries+=v.size();Counter::payload+=v.size()*sizeof(v[0]);} for(int mode:')
 countsrc+='int main(){once();std::cout<<Counter::reads<<" "<<Counter::flags<<" "<<Counter::appends<<" "<<Counter::entries<<" "<<Counter::payload<<std::endl;}'
 cp=O/(name+'-count.cpp');cp.write_text(countsrc)
 q=subprocess.run(['g++','-std=c++23','-O3',str(cp),'-o',str(exe)+'-count'],capture_output=True,text=True);assert q.returncode==0,q.stderr
 q=subprocess.run([str(exe)+'-count'],capture_output=True,text=True);assert q.returncode==0,q.stderr
 (O/(name+'-count.log')).write_text(q.stdout)
 result[name]['counts_two_caches_with_registration']=list(map(int,q.stdout.split()))
(O/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
