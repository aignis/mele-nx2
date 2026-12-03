"""Persist active T2705 guide and validate upload/inventory without further FTP."""
import json
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2705'
def main():
 identity=json.loads((O/'identity.json').read_text());receipt=json.loads((O/'receipt.json').read_text())
 assert receipt['verification'] and receipt['remote_size']==identity['bytes']==122683448 and receipt['sha256']==identity['sha256']
 keep={'F4-V1-T2592-T2698-ME1.nro','F4-V1-T2592-ME1.nro','133-savedata-names-ME1.nro'}
 active={n for n in receipt['inventory']['switch'] if n.endswith('-ME1.nro')};assert active==keep,active
 (O/'inventory.json').write_text(json.dumps(receipt['inventory'],indent=2)+'\n')
 guide=dict(task='T2705',active=True,candidate=dict(remote=receipt['remote'],**identity),controls=['/switch/F4-V1-T2592-ME1.nro','/switch/133-savedata-names-ME1.nro'],reference=dict(task='T2701',analysis=str(R/'out/t2703/receipt.json'),run='9f816313d026815d8e291e64080c164b'),diagnostic='OFF per decisions836/837',steps=['Arrancar desde cero /switch/F4-V1-T2592-T2698-ME1.nro; no pulsar L3+R3 en ningun momento.','Desde menu inicial cargar exactamente el mismo guardado de T2701, Original y relojes998/1007/3200; no mover camara/personaje.','Tras cargar abrir overlay ZL+ZR+Minus1s, Opciones > Marcar tramo, A una vez; cerrar con B antes de5s.','Sin tocar controles: esperar hasta100s desde marca y cerrar normalmente. Ventanas fijas35-55/55-75/75-95s, regla834.','Comparar principal,CP,pared y timestamp GPU con control T2701 OFF; ON solo para contadores, sin atribucion a subrutas.'],limits=['Validacion fisica del candidato pendiente; revision T2704 y puertas autorizadas por orquestador T2705.','Sin recompilacion ni re-descarga; verificacion remota por SIZE.'])
 (O/'guide.json').write_text(json.dumps(guide,indent=2)+'\n');print('PASS SIZE, SHA and active inventory',sorted(active));print('ARCHIVED',receipt['archives'])
if __name__=='__main__':main()
