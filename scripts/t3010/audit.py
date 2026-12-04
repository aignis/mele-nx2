"""Read-only audit of a ru build attempt and the existing Switch 2 link closure.
Run under WSL. Generated game files are hashed, never copied into Git.
"""
from pathlib import Path
import argparse,hashlib,json,re,subprocess,shlex

def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--fork',type=Path,required=True);p.add_argument('--main-repo',type=Path,required=True);p.add_argument('--generated-receipt',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(exist_ok=True,parents=True)
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args]).decode().strip()
 assert git(a.repo,'rev-parse','HEAD')=='650e14ef109fb0d39bd68ba8d7af61fe459265b8' and not git(a.repo,'diff','--name-only')
 stage=a.repo/'out/edition-ru';generated=stage/'app/generated';prior=json.loads(a.generated_receipt.read_text());assert prior['status']=='RUSSIAN_CODEGEN_SUCCEEDED'
 rows=json.loads((a.generated_receipt.parent/'generated-files.json').read_text())
 for row in rows:
  path=generated/row['path'];assert path.stat().st_size==row['bytes'] and sha(path)==row['sha256']
 sourcecmake=(generated/'default/sources.cmake').read_text();game_sources=re.findall(r'\$\{CMAKE_CURRENT_LIST_DIR\}/([^\s)]+\.cpp)',sourcecmake);assert len(game_sources)==229
 app=(stage/'app/CMakeLists.txt').read_text();appblock=re.search(r'set\(MASSEFFECT_SOURCES(.*?)\n\)',app,re.S)[1];app_sources=re.findall(r'^\s+(src/\S+\.cpp)',appblock,re.M)
 sdk_sources=['src/graphics/register_file.cpp','src/graphics/format/ucode.cpp','src/graphics/pipeline/shader/interpreter.cpp'];entry_sources=['share/windowed_app_main_switch.cpp','share/rex_app.cpp']
 buildlog=a.output/'ru-build.log';text=buildlog.read_text();assert 'error: docker not found in PATH' in text
 reference_build=Path('/home/icasula/e4-t2968-build');cmds=subprocess.check_output(['ninja','-C',str(reference_build),'-t','commands','t2889-full']).decode();link=next(l for l in reversed(cmds.splitlines()) if '-o ' in l and 't2889-full' in l)
 (a.output/'reference-link-command.txt').write_text(link+'\n')
 archives=sorted(set(re.findall(r'(/[^\s,;"\']+\.a)',link)));archive_rows=[dict(path=n,exists=Path(n).is_file(),sha256=sha(Path(n)) if Path(n).is_file() else None) for n in archives]
 lib=Path('/opt/devkitpro/portlibs/switch2/lib/libvulkan.a');driver=lib.parent/'libouncevk.a';runtime=Path('/opt/devkitpro/libounce/lib/libnx.a');nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
 wrapper_probe=subprocess.run([nm,'--defined-only',str(lib)],capture_output=True,text=True);symbols=subprocess.run([nm,'--defined-only',str(driver)],capture_output=True,text=True,check=True).stdout
 (a.output/'upstream-nm-wrapper-error.log').write_text(wrapper_probe.stderr)
 driver_info=dict(wrapper_path=str(lib),wrapper_sha256=sha(lib),wrapper_text=lib.read_text().strip(),archive_path=str(driver),archive_sha256=sha(driver),libounce_path=str(runtime),libounce_sha256=sha(runtime),wrapper_nm_returncode=wrapper_probe.returncode,has_vkCreateInstance=bool(re.search(r' [TW] vkCreateInstance$',symbols,re.M)),has_nvk_switch_draw=bool(re.search(r' [BD] nvk_switch_draw$',symbols,re.M)))
 assert driver_info['has_vkCreateInstance'] and not driver_info['has_nvk_switch_draw']
 inventory=dict(generated_object_target='masseffect_recomp',generated_sources=game_sources,generated_units=len(game_sources),application_target='masseffect',application_sources=app_sources,additional_sdk_cpu_sources=sdk_sources,platform_entry_sources=entry_sources,startup_target='rexglue_switch_startup',whole_archives=['rexruntime','rexgpu-xenos'],regular_driver_target='rex::nvk',reference_link_archives=archive_rows,reference_named_libraries=re.findall(r'(?:^|\s)-l([A-Za-z0-9_+.-]+)',link),reference_library_paths=re.findall(r'(?:^|\s)-L([^\s]+)',link),reference_startup_is_probe='rexglue_t2957_startup' in link,reference_contains_game_objects='masseffect_recomp' in link,required_shader_generation='glslangValidator or MASSEFFECT_PREGENERATED_SHADER_DIR for native renderer .inc files',upstream_toolchain='tools/switch/cmake/switch-devkitA64.cmake: Cortex-A57/libnx',fork_toolchain=str(a.fork/'tools/switch2/switch2-gcc.cmake')+': Cortex-A78C/libounce',driver=driver_info)
 (a.output/'link-inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
 r=dict(task='T3010',status='FIRST_REPRODUCIBLE_PREBUILD_ERROR',first_error='error: docker not found in PATH',build_command='EDITION_XEX=/mnt/v/masseffect/me1-sw2/out/t3004/game_root/default.xex SDK_DIR=/home/icasula/e4-t2889-masseffect-nx/sdk MESA_SDK=/home/icasula/e3-masseffect-nx-mesa-sdk-t3010 JOBS=2 bash tools/edition.sh ru build',source_commit=git(a.repo,'rev-parse','HEAD'),fork_commit=git(a.fork,'rev-parse','HEAD'),integration_commit=git(a.main_repo,'rev-parse','integration/me1'),t3006_generation_reused=True,generated_files_verified=len(rows),generated_bytes_verified=sum(row['bytes'] for row in rows),xex_sha256=sha(stage/'assets/game_root/default.xex'),generated_units=len(game_sources),application_units=len(app_sources),cpp_compilation_started=False,new_game_objects=0,new_nro=False,thor_used=False,system_packages_installed=False,generated_and_game_binary_committed=False,compatibility_findings=['Upstream ru build hardcodes Switch 1 Cortex-A57/libnx toolchain; SDK_DIR and MESA_SDK alone do not select the fork Switch 2 toolchain.','Installed libvulkan.a is a linker script to OunceVK, not an archive; upstream nm/required nvk_switch_draw guard is incompatible with this installed driver. No guard was bypassed.','Reference t2889-full link is a runtime/probe closure; it does not contain the 229 generated game units.','integration/me1 was inspected read-only; E2 link and runtime integration were not performed.'],limits=['Static CMake source inventory and reference link closure, not a configured Russian game target link command.','No NRO, generated object compilation, functional game validation, or renderer modification.'])
 r['artifacts']={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in a.output.iterdir() if p.is_file() and p.name!='receipt.json'}
 (a.output/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
if __name__=='__main__':main()
