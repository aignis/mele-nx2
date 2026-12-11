import pathlib,json,hashlib,subprocess,shutil
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2130-qemu';S=R/'out/movie-arch-compare/switch2pc';B=pathlib.Path('/tmp/me1-build/t2130-hos')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads((O/'receipt.json').read_text());assert d['returncode']==139 and '0x000000000849d338' in d['output']
d.update(status='FAIL_QEMU_CONSOLE_FRAMEBUFFER_NULL',qemu_gate='FAIL_NO_SPARSE_QUERY_COMPLETION',candidate_executed=True,scope='Exact candidate NRO loaded; 324 instruction patches (31 svc,41 counter), main thread started. Console draw crashes; no sparse result credited.',fault={'pc':'0x849d338','nro_offset':'0x49d338','symbol':'ConsoleSwRenderer_drawChar','source':'/build/libounce/src/libounce/nx/source/runtime/devices/console_sw.c:161','instruction':'strh w1, [x8, w4, uxtw #1]','x8':0,'fault_address':0},loader_source={'path':str(S.relative_to(R)),'commit':subprocess.check_output(['git','-C',str(S),'rev-parse','HEAD'],text=True).strip(),'dirty':subprocess.check_output(['git','-C',str(S),'status','--porcelain'],text=True),'files':{str(p.relative_to(S)):sha(p) for p in sorted(S.rglob('*')) if p.is_file() and p.suffix in ['.c','.h','.S','.txt','.cmake'] and '.git' not in p.parts}},loader_build={'configuration':'cmake -S '+str(S)+' -B '+str(B)+' -G Ninja -DCMAKE_TOOLCHAIN_FILE='+str(S/'cmake/aarch64-linux-gnu.cmake')+' -DS2PC_HOST_TOOL=/bin/true -DS2PC_BUILD_TESTS=OFF -DCMAKE_DISABLE_FIND_PACKAGE_X11=TRUE','build':'cmake --build '+str(B)+' --target hosrun -j4','adaptation':'Existing uncommitted shims/hos_os/applet.c preserved; headless null compositor, X11 disabled only for loader build; no candidate changes.'})
(O/'loader-applet.diff').write_bytes(subprocess.check_output(['git','-C',str(S),'diff','--','shims/hos_os/applet.c']))
files=[B/'src/hosrun',*B.glob('shims/*/*.so')];d['retained_loader']={}
for p in files:
 dst=O/'loader'/p.relative_to(B);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst);d['retained_loader'][str(dst.relative_to(R))]=sha(dst)
d['evidence']={p.name:sha(p) for p in O.glob('*.log')};d['evidence']['loader-applet.diff']=sha(O/'loader-applet.diff')
d['limits']=['No native Horizon, Vulkan/NVK or sparse capability validation. hosrun patches SVC/counter instructions and supplies service shims.','SIGSEGV in console draw does not prove a console hardware fault; no physical result.','No sparse status/result credited; no 14 host simulation cases repeated; no candidate changes or FTP.']
for p in [O/'receipt.json',W/'metadata/tasks/T2130/receipt.json']:p.write_text(json.dumps(d,indent=2)+'\n')
for p in O.glob('*.log'):shutil.copy2(p,W/'metadata/tasks/T2130'/p.name)
print(d['status'],len(d['retained_loader']))
