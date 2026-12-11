from pathlib import Path
import json,subprocess,sys
repo=Path(__file__).resolve().parents[2];bank=Path(sys.argv[1]);base=Path('/home/icasula/e3-t62-bank-20261125c');s=Path('/home/icasula/e3-t8b-nodrain-native-20261123/src/main.cpp').read_text()
s=s.replace('check(argc==3,"usage native-replay manifest.json target-address");std::ifstream file(argv[1]);nlohmann::json m;file>>m;Me1::Capture cap(m.at("capture"));','check(argc==2,"usage stateful-replay manifest-list.json");std::ifstream file(argv[1]);nlohmann::json paths;file>>paths;std::vector<nlohmann::json> manifests;std::vector<std::unique_ptr<Me1::Capture>> caps;for(auto path:paths){std::ifstream mf(path.get<std::string>());nlohmann::json m;mf>>m;manifests.push_back(m);caps.push_back(std::make_unique<Me1::Capture>(m.at("capture")));}')
s=s.replace('for(auto r:cap.ranges)if(', 'for(const auto& item:caps)for(auto r:item->ranges)if(')
a=s.index('  for(auto r:cap.ranges)for(');b=s.index('  const auto& info=m.at("presentation");',a)
s=s[:a]+"""  for(size_t frame=0;frame<caps.size();frame++){
   auto& cap=*caps[frame];const auto& m=manifests[frame];size_t changed=0,runs=0;
   for(auto r:cap.ranges)for(u64 a=std::max(minimum,r.guest);a<r.guest+r.size;){
    auto n=std::min<u64>(8<<20,r.guest+r.size-a);auto data=cap.read(a,n);
    if(frame==0)memcpy(reinterpret_cast<void*>(a),data.data(),n);
    else{
     std::vector<uint8_t> old;
     if(caps[frame-1]->contains(a,n))old=caps[frame-1]->read(a,n);
     check(memory->TryWriteBacking(reinterpret_cast<void*>(a),data.data(),n),"snapshot backing write");
     if(old.empty()){lift_vc_invalidate_memory(a,n);changed+=n;runs++;}
     else for(size_t i=0;i<n;){
      const auto width=std::min<size_t>(4,n-i);
      if(memcmp(old.data()+i,data.data()+i,width)==0){i+=width;continue;}
      auto start=i;i+=width;
      while(i<n && memcmp(old.data()+i,data.data()+i,std::min<size_t>(4,n-i))!=0)i+=std::min<size_t>(4,n-i);
      lift_vc_invalidate_memory(a+start,i-start);changed+=i-start;runs++;
     }
    }
    a+=n;
   }
   std::fprintf(stderr,"T106_STATEFUL frame=%zu changed_cpu_bytes=%zu invalidate_runs=%zu\\n",frame+2,changed,runs);
"""+s[b:]
s=s.replace('uint64_t target=std::stoull(argv[2],nullptr,0);','uint64_t target=info.at("address");')
a=s.index('  // Alter real backing');b=s.index('  lift_vc_shutdown();',a);s=s[:a]+'  }\n'+s[b:];(bank/'stateful_main.cpp').write_text(s)
d=json.loads((base/'commands.json').read_text());c=next(x['command'].copy() for x in d if '-c' in x.get('command',[]) and x['command'][x['command'].index('-o')+1].endswith('main.o'));c[c.index('-c')+1]=str(bank/'stateful_main.cpp');c[c.index('-o')+1]=str(bank/'stateful_main.o');c.insert(1,'-I/home/icasula/e3-t8b-nodrain-native-20261123/src');link=json.loads((bank/'commands.json').read_text())[-1].copy();link=[str(bank/'stateful_main.o') if x==str(base/'native/main.o') else x for x in link];link[link.index('-o')+1]=str(bank/'stateful-replay')
for label,cmd in [('stateful-compile',c),('stateful-link',link)]:
 with (bank/(label+'.log')).open('w') as f:subprocess.run(cmd,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f,check=True)
(bank/'stateful-commands.json').write_text(json.dumps([c,link],indent=2))
