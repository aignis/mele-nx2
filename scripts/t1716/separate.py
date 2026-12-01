import json,hashlib
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');p=R/'out/136-profile-owner-upload/delivery-receipt.json';original=p.read_bytes();j=json.loads(original);dest=R/'out/136-profile-owner-upload/instructions.txt';dest.write_text('\n'.join(j['off_on_steps'])+'\n',encoding='utf-8');j['instructions_path']=str(dest.relative_to(R)).replace('\\','/');j['instructions_sha256']=hashlib.sha256(dest.read_bytes()).hexdigest();p.with_name('delivery-receipt-before-t1716.json').write_bytes(original);p.write_text(json.dumps(j,indent=2)+'\n');print(j['instructions_sha256'])
