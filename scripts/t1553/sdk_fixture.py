from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parents[2];S=R/'runtime/switch/source';B=R/'out/t1553';O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu-pie');j=json.loads((O/'sdk-fixture.json').read_text());cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';ld='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ld'
(B/'fixture.S').write_text(j['source']);subprocess.run([cc,'-c',str(B/'fixture.S'),'-o',str(B/'fixture.o')],check=True)
cmd=[ld,'-pie','-z','text','--gc-sections',str(B/'fixture.o'),'-o',str(B/'fixture.elf'),'-T',str(S/'safe_dispatch_metadata.ld'),'-T',str(S/'bounded_dispatch_metadata.ld'),'-T','/opt/devkitpro/libnx/switch.ld'];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
rel=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-rW',str(B/'fixture.elf')],text=True);assert 'There are no relocations' in rel,rel
# A mixed object must fail even though all its v2 records are valid.
(B/'mixed.S').write_text(j['source']+'\n.section lift_safe_row.old,"a",%progbits\n.quad 1,1,_start\n.word 2,2\n');subprocess.run([cc,'-c',str(B/'mixed.S'),'-o',str(B/'mixed.o')],check=True)
pbad=subprocess.run([x.replace('fixture.o','mixed.o').replace('fixture.elf','mixed.elf') for x in cmd],capture_output=True,text=True);assert pbad.returncode and 'v1 metadata forbidden' in pbad.stderr
j.update(command=cmd,returncode=p.returncode,relocations=rel,mixed_v1_rejected=True,mixed_stderr=pbad.stderr);(O/'sdk-fixture.json').write_text(json.dumps(j,indent=2));print('PASS protected SDK PIE; zero dynamic relocations; v1 mix rejected')
