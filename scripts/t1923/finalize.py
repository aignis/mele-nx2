from pathlib import Path
import hashlib,json,subprocess,zipfile
r=Path('/mnt/v/masseffect/me1-sw2');o=r/'out/t1923-profiler133'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads((r/p).read_text())
def item(p):return dict(path=p,sha256=sha(r/p),bytes=(r/p).stat().st_size)
d=load('out/t1917-profiler133/compose-recipe.json');base=load('out/133-savedata-names-prepared/receipt.json');on=load('out/128b-on133-driver-profile-prepared/receipt.json')['delta']['runtime_objects_replaced']
d.update(task='T1923',supersedes='out/t1917-profiler133/compose-recipe.json',source_commit=load('out/t1923-profiler133/switch_capture-compile-receipt.json')['sources'][0]['commit'],profiler_archive=item('out/t1923-profiler133/libguest_profiler_switch.a'))
for name,v in on.items():
 assert base['runtime'][name]==v['from_133_off_sha256'];obj=item(v['to_128_on_path']);assert obj['sha256']==v['to_128_on_sha256'];d['runtime_replace'][name]=obj
assert len(on)==4 and len(d['runtime_replace'])==6
preserve={k:v for k,v in base['runtime'].items() if k not in d['runtime_replace']};d['preserve_runtime']=preserve
assert set(preserve).isdisjoint(d['runtime_replace']) and set(preserve)|set(d['runtime_replace'])==set(base['runtime'])
heap='/mnt/v/masseffect/build/t128b-on133/build-128b-driver-profile-on133-ME1/'
for name in ['lift_heap.o','lift_heap_core.o']:assert sha(Path(heap)/name)==base['runtime'][name]==preserve[name]
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm';symbols=subprocess.check_output([nm,'-g',heap+'lift_heap.o'],text=True);assert ' T lift_heap_dispatch' in symbols
(o/'heap-symbols.txt').write_text(symbols)
d['heap_checks']=dict(preserved=['lift_heap.o','lift_heap_core.o'],strong_definition_object=heap+'lift_heap.o',lift_heap_dispatch='T in133 heap object; final ELF resolution required from E2')
d['config'].update(PF_DELAY_SECONDS=0,PF_DURATION_SECONDS=45,mark_policy='Manual one-shot; existing128b ON overlay; no B status/mark fixes')
d['deltas']+=['Four exact128b ON objects explicitly replace133 OFF: threads,dispatch,overlay,perf','switch_capture explicit PF_DELAY_SECONDS=0 PF_DURATION_SECONDS=45; no automatic sampling']
d['operator_steps']=[
 'Arrancar y cargar desde el menu el guardado manual en Normandy. Mantener Energia Normal y relojes de fabrica; no cambiar opciones de energia.',
 'No mover Shepard ni la camara. Esperar10s tras cargar. Mantener ZL+ZR+Minus durante al menos1s y soltar: abre Menu rapido.',
 'Con la cruceta Arriba/Abajo seleccionar la fila ARMED Marcar Normandy 45 s [A]. Desde Monitor inicial son tres pulsaciones Abajo, soltando entre ellas. Si esta en Avanzado, B vuelve al menu principal.',
 'Comprobar ARMED y pulsar A una sola vez; soltar. La fila debe pasar a RUN. B cierra el menu sin mover la camara. No volver a marcar: una captura aceptada por arranque.',
 'Esperar al menos45s desde la marca, sin mover Shepard/camara ni cambiar configuracion. Reabrir con ZL+ZR+Minus1s: la fila debe mostrar DONE (estado wire COMPLETE). FAIL o PART invalidan la captura.',
 'Recoger guest-functions.bin y overlay.log del run. Exigir footer COMPLETE reason0 owner no nulo count>0 ticks>0 actual_start_ns>=start_ns y end_ns>=start_ns+45s; comprobar perdidas/missed. El objetivo100Hz no garantiza4500ticks.',
 'PF_CONFIG/OVERLAY MARK son intentos de UI y no certifican aceptacion por si solos; RUN y el fichero sellado son necesarios. No confundir .partial ni DONE antes del cierre durable con entrega completa.'
]
d['observable_states']=dict(ARMED='Inicializado; sin muestras hasta una marca aceptada y owner listo',RUN='Ventana activa despues de marca; PF_FRAME solo durante RUN',DONE='PC_COMPLETE visible; aun verificar archivo durable y footer',PART='Parcial; rechazo',FAIL='Fallo; rechazo',OFF='No activado; rechazo')
d['activation_input']=item('out/128b-on133-driver-profile-prepared/receipt.json');d['ui_source']=item('out/128-normandy-profile-runtime/source/lift_overlay.c')
d['bank']=load('out/t1923-profiler133/bank-results.json');assert d['bank']['status']=='PASS_AARCH64_QEMU' and d['bank']['armed_after_120s_without_mark']=='PASS'
with zipfile.ZipFile(o/'bank.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(o.glob('mode-*/*')):
  if p.is_file():z.write(p,p.relative_to(o))
 for p in sorted(o.glob('build-*.log')):z.write(p,p.name)
d['evidence']=[v for v in d['evidence'] if '/t1917-profiler133/' not in v['path']]+[item('out/t1923-profiler133/'+n) for n in ['bank-results.json','bank.zip','profiler-compile-receipt.json','switch_capture-compile-receipt.json']]
d['required_link_checks']=['Use exact133 template only; never128c/136','Full runtime inventory: '+str(len(base['runtime']))+' objects partitioned without overlaps or omissions','Preserve lift_heap.o and lift_heap_core.o hashes; lift_heap_dispatch strong T and resolved in final ELF, not zero/weak fallback','554 LOAD; complete corpus/archive/config inventory and every required startup check from133','Selected fourON objects and updated profiler archive must match declared hashes; no individual duplicate archive members','Verify retained sink, explicit mark and sampler/writer symbols; dictionary from final ELF','One review and ISA after final link; no NRO or FTP from T1923']
d['limitations']=['PARTIAL_DIAGNOSTIC inherited source-to-object coverage; no global PASS','QEMU user-mode AArch64 bank uses mocked Horizon/GPU and accelerated clock; no physical timing claim','QEMU executes corrected C producer/capture, exact ON overlay source, T351 existing mock, session-end body; assembly bridge/corpus only validated by inherited evidence and final link checks','Installed Clang19 AArch64 target plus GCC13 C++ config headers and AArch64 Linux libstdc++ used for GPU mock fixture','No physical activation, durable SD capture or final ELF resolution verified here; E2 and physical test pending','Base overlay increments marker/logs even if mark rejected; no B acceptance/status fixes ported']
d['preserve_configs']=base['configs'];d['preserve_test_preset_sha256']=base['test_preset_sha256']
d['archive_inventory']=[dict(base_path=k,base_sha256=v,selection='REPLACE_PROFILER' if 'libguest_profiler_switch' in k else 'REPLACE_T351_INFORMATIONAL' if 'libshadps4_videocore' in k else 'PRESERVE') for k,v in sorted(base['effective_archives'].items())]
assert len(d['archive_inventory'])==len(d['preserve_other_archives'])+2
d['runtime_inventory']=[dict(name=k,base_sha256=v,selection='REPLACE' if k in d['runtime_replace'] else 'PRESERVE',selected_sha256=d['runtime_replace'][k]['sha256'] if k in d['runtime_replace'] else v) for k,v in sorted(base['runtime'].items())]
(o/'compose-recipe.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n');print('READY_E2',sha(o/'compose-recipe.json'), 'runtime=',len(base['runtime']),'replace=',len(d['runtime_replace']),'preserve=',len(preserve))
