from pathlib import Path
import subprocess
O=Path('/home/icasula/e3-t1403-recovery');R=Path('/home/icasula/e3-t718-memory72');P=Path('/mnt/c/Users/halco/AppData/Local/RelevoHost/data/worktrees/me1-sw2-da9869/tests/candidate1403')
cmd=['g++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(P/'check.cpp'),'-o',str(O/'gc-check')];subprocess.run(cmd,check=True)
with (O/'gc-check.log').open('w') as f:subprocess.run([str(O/'gc-check')],check=True,stdout=f,stderr=f)
bank=(R/'tests/t718/image_bank.cpp').read_text()
bank=bank.replace(' T249::EvictionScope scope{', ' unsigned completed_calls=0;\n T249::EvictionScope scope{')
assert bank.count(' }};')==1
bank=bank.replace(' }};', ' }, [&]{++completed_calls; assert(T249::recovering);}};')
bank=bank.replace(' assert(attempt_count==', ' assert(completed_calls==(mode=="callback"?0u:1u));\n assert(attempt_count==')
(O/'image-bank-callback.cpp').write_text(bank)
s=(R/'tests/t718/run.py').read_text();s=s.replace("str(root/'tests/t718/image_bank.cpp')","str(Path('/home/icasula/e3-t1403-recovery/image-bank-callback.cpp'))");s=s.replace("out=root/'out/t718'","out=Path('/home/icasula/e3-t1403-recovery/bank')");s=s.replace("'-pthread',","'-pthread','-I/home/icasula/e3-t1403-recovery/source',")
exec(compile(s,str(R/'tests/t718/run.py'),'exec'),{'__file__':str(R/'tests/t718/run.py')})
