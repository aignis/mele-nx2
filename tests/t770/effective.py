"""One bounded T751 capture; unchanged SPIR-V, dump selected effective module before creation."""
from pathlib import Path
import json,subprocess,fcntl,os
r=Path(__file__).resolve().parents[2];o=r/'out/t770-effective';o.mkdir(exist_ok=True)
j=next(x for x in json.loads(Path('/home/icasula/e2-t721-pc-runtime/out/t721/rebuild-results.json').read_text()) if x['source'].endswith('/vk_pipeline_cache.cpp'))
s=Path(j['source']).read_text();needle='    DumpShader(spv, info.pgm_hash, info.stage, perm_idx, "spv");'
assert s.count(needle)==2
insert=needle+'''
    if (info.pgm_hash == 0x931fd64aULL) {
        auto f = std::fopen("t770-effective.spv", "wb");
        if (!f || std::fwrite(spv.data(), sizeof(u32), spv.size(), f) != spv.size()) std::abort();
        std::fclose(f);
    }
'''
s=s.replace(needle,insert);(o/'pipeline.cpp').write_text(s)
cmd=[str(o/'pipeline.cpp') if x==j['source'] else str(o/'pipeline.o') if x==j['object'] else str(o/'pipeline.d') if x==str(Path(j['object']).with_suffix('.d')) else x for x in j['command']]
with (o/'build.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=f,check=True)
link=json.loads(Path('/home/icasula/e3-t751-bink-multiframe/out/t751/candidate/link.json').read_text());link=[str(o/'pipeline.o') if x==j['object'] else str(o/'lift-host') if x.endswith('/candidate/lift-host') else '-Wl,-Map='+str(o/'lift-host.map') if x.startswith('-Wl,-Map=') else x for x in link]
with (o/'link.log').open('w') as f:subprocess.run(link,stdout=f,stderr=f,check=True)
(o/'commands.json').write_text(json.dumps([cmd,link],indent=2))
with Path('/home/icasula/qemu-bank.lock').open('a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);lock.seek(0);s=lock.read();state=json.loads(s) if s.strip() else {}
 if state.get('exclusive'):raise SystemExit('Bank reserved; capture NOT started')
 lock.seek(0);lock.truncate();json.dump(dict(owner='E3-T770-effective',exclusive=True,pid=os.getpid()),lock);lock.flush()
 try:subprocess.run(['python3','/home/icasula/e3-t751-bink-multiframe/tests/t751/capture_run.py',str(o/'run'),'--binary',str(o/'lift-host'),'--last-file','present-2.json'],check=True)
 finally:
  lock.seek(0);lock.truncate();json.dump(dict(owner=None,exclusive=False,status='released',previous_owner='E3-T770-effective'),lock);lock.flush()
