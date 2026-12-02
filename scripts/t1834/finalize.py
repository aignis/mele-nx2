from pathlib import Path
import json,shutil
O=Path('V:/masseffect/me1-sw2/out/night-20261201');r=json.loads((O/'upload-receipt-I04.json').read_text());assert r['verification'] and r['remote_size']==190664760 and r['sd_new_count']<=10
p=O/'MANANA.md';s=p.read_text('utf-8');s=s.replace('133 -> I01 -> I02 -> I03','133 -> I02 -> I03 -> I04').replace('detener la ruta ante un fallo','si falla133 o I02, detener sus derivados; si falla I03 pero I02 funciono, puede probarse I04')
a=s.index('2. `/switch/I01');b=s.index('\nComunicar',a)
s=s[:a]+'''2. `/switch/I02-quota-native-ME1.nro`: control comun de I03 e I04.
3. `/switch/I03-immutable-fastpath-ME1.nro`: comparar con I02.
4. `/switch/I04-memcmp-ME1.nro`: I02 mas memcmp exclusivo activo por compilacion; comparar con I02, sin acumular I03.
'''+s[b:];s=s.replace('**7/10**',f"**{r['sd_new_count']}/10**");s=s.replace('I04-memcmp está en preparación y no forma parte de las entregas verificadas.','I04 entregado con SIZE190664760 y tres dictamenes aprobados; recibo upload-receipt-I04.json. Sin promesa de FPS ni estabilidad.');p.write_text(s,'utf-8')
p=O/'STATUS.md';s=p.read_text('utf-8');s+='\nT1834: I04 entregado /switch/I04-memcmp-ME1.nro; SIZE190664760 PASS; NROc301f95e. Tres dictamenes ligados al candidato. Cupo real '+str(r['sd_new_count'])+'/10, sd-list-I04.json. Ruta vigente133 -> I02 -> I03 -> I04; I03 e I04 comparados con I02. Fallo133/I02 detiene derivados; falloI03 permite I04 si I02 funciono. Sustituye rutas anteriores. PARTIAL_DIAGNOSTIC, sin FPS ni estabilidad prometidos.\n';p.write_text(s,'utf-8')
P=Path('scripts/t1834/publication');P.mkdir(exist_ok=True)
for n in ['STATUS.md','MANANA.md','upload-receipt-I04.json','sd-list-I04.json']:shutil.copy2(O/n,P/n)
print('PUBLICATION_UPDATED',r['sd_new_count'])
