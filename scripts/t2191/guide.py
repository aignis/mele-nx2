"""Update the existing physical test guide, without duplicating it."""
from pathlib import Path
import hashlib,json
R=Path('V:/masseffect/me1-sw2');p=R/'out/night-20261201/TARDE.md'
heading='## F2 y control F2a (T2191, decision 807)'
addition='\n\nPrimero probar F2-sinBucket-ME1.nro. Solo si falla, se cierra o se ve mal, probar F2a-21-22-ME1.nro en la misma sesion. F2a contiene unicamente 2.1/2.2 sobre el F1 fisico; no incluye 2.3. Ambos requieren QEMU, check_nro, ISA y revision unica antes de subir. Esta guia no acredita aun esas puertas ni autoriza declarar mejora.\n\nUsar el mismo guardado y SHA256, escena, posicion, camara, encuadre y opciones. Reiniciar cada candidato y reproducir los mismos pasos hasta el punto de fallo. Registrar el primer punto de divergencia: NRO/hash, build/run, paso o lugar exacto, tiempo desde carga, mensaje/error, captura completa y si F2a llega mas lejos o presenta el mismo defecto. Si cambia guardado/camara/configuracion, marcar comparacion invalida. Conservar tambien el resultado F2 aunque F2a funcione; CPU/memoria y rendimiento fisico requieren referencia comparable.\n\nPara F2 acreditar #5572 efectivamente OFF mediante cfg0 y registro T5572 frozen game=CUSA19500 submit_draw_interval=0. F2a no contiene #5572 y no usa ese control. Conservar cualquier cfg previa segun el handoff T2188, sin borrar. F2 completo sigue su entrega independientemente de F2a.\n'
s=p.read_text(encoding='utf-8-sig')
if heading not in s:p.write_text(s+'\n\n'+heading+addition,encoding='utf-8')
else:assert s.split(heading,1)[1]==addition,'Guide changed; preserve newer instructions'
(R/'out/t2191-f2a/guide.json').write_text(json.dumps(dict(path='out/night-20261201/TARDE.md',sha256=hashlib.sha256(p.read_bytes()).hexdigest(),order=['F2','F2a only on failure or bad graphics'],same_save_camera=True,divergence_point_required=True),indent=2)+'\n')
print('GUIDE_READY')
