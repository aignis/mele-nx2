"""Bind completed FTP and exact-hash review; never repeats upload."""
from pathlib import Path
import json
W=Path(__file__).resolve().parents[2];M=W/'metadata/tasks/T2539';f=json.loads((M/'ftp.json').read_text());assert f['verification'] and f['bytes']==f['remote_size']==122675256; assert f['sha256']=='7effa570e0e82180179ea493a25b2bf25aa7449b02ceab5faae27f67c9fa966d'; print('SIZE_VERIFIED',f['remote_size'])
p=json.loads((M/'package.json').read_text());p['status']='DELIVERED_SIZE_PASS';p['review']=dict(task='T2540',status='PASS',form='Exact-hash favorable verdict relayed by orchestrator in T2542');p['ftp_opened']=True;p['ftp_receipt']='metadata/tasks/T2539/ftp.json';p['delivery_order']='T2542';p['sd_profiles_changed']=False
(M/'package.json').write_text(json.dumps(p,indent=2)+'\n')
