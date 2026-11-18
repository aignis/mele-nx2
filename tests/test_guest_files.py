"""Execute guest-memory file adapter against fixtures and an optional real asset."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

HARNESS = r'''
#include "me1_guest_files.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"failed line %d\n",__LINE__); return 1; } } while(0)
int main(int argc, char **argv) {
    unsigned char memory[8192]; Me1GuestFiles fs; Me1Vfs vfs;
    uint64_t h, old, n, pos, size, ids[ME1_GUEST_FILE_LIMIT];
    uint64_t total=0, hash=UINT64_C(14695981039346656037);
    size_t i; CHECK(argc==5);
    char key[ME1_VFS_PATH_MAX];
    CHECK(me1_vfs_normalize(argv[2],key,sizeof key)==0);
    Me1VfsEntry entry={key,argv[2],strtoull(argv[3],NULL,10)};
    CHECK(me1_vfs_init(&vfs,argv[1],&entry,1)==0);
    memset(memory,0xcc,sizeof memory); strcpy((char*)memory+32,argv[2]);
    CHECK(me1_guest_files_init(&fs,&vfs,memory,sizeof memory)==0);
    CHECK(me1_guest_file_stat(&fs,32,&size)==0 && size==entry.size);
    CHECK(me1_guest_file_open(&fs,32,&h)==0 && h!=0); old=h;
    CHECK(me1_guest_file_read(&fs,h,8191,2,&n)==ME1_VFS_RANGE && n==0);
    CHECK(me1_guest_file_read(&fs,h,UINT64_MAX,2,&n)==ME1_VFS_RANGE);
    CHECK(me1_guest_file_read(&fs,h,4096,UINT64_MAX,&n)==ME1_VFS_RANGE);
    CHECK(me1_guest_file_tell(&fs,h,&pos)==0 && pos==0);
    do {
        CHECK(me1_guest_file_read(&fs,h,4096,256,&n)==0);
        for (i=0;i<n;++i) { hash^=memory[4096+i]; hash*=UINT64_C(1099511628211); }
        total+=n;
    } while(n);
    CHECK(total==entry.size && hash==strtoull(argv[4],NULL,16));
    CHECK(memory[4095]==0xcc && memory[4352]==0xcc);
    CHECK(me1_guest_file_seek(&fs,h,-1,ME1_VFS_END)==0);
    CHECK(me1_guest_file_read(&fs,h,4096,256,&n)==0 && n==1);
    CHECK(me1_guest_file_read(&fs,h,sizeof memory,0,&n)==0 && n==0);
    CHECK(me1_guest_file_seek(&fs,h,INT64_MIN,ME1_VFS_CUR)==ME1_VFS_RANGE);
    CHECK(me1_guest_file_seek(&fs,h,INT64_C(0x80000017),ME1_VFS_SET)==0);
    CHECK(me1_guest_file_tell(&fs,h,&pos)==0 && pos==UINT64_C(0x80000017));
    CHECK(me1_guest_file_close(&fs,h)==0);
    CHECK(me1_guest_file_close(&fs,h)==ME1_VFS_INVALID);
    CHECK(me1_guest_file_open(&fs,32,&h)==0 && h!=old);
    CHECK(me1_guest_file_read(&fs,old,4096,1,&n)==ME1_VFS_INVALID);
    CHECK(me1_guest_files_close_all(&fs)==0);
    CHECK(me1_guest_file_open(&fs,8191,&h)==ME1_VFS_RANGE);
    CHECK(me1_guest_file_open(&fs,UINT64_MAX,&h)==ME1_VFS_RANGE);
    memset(memory+4096,'x',4096);
    CHECK(me1_guest_file_open(&fs,4096,&h)==ME1_VFS_RANGE);
    strcpy((char*)memory+32,"/app0/../../secret");
    CHECK(me1_guest_file_open(&fs,32,&h)==ME1_VFS_INVALID);
    strcpy((char*)memory+32,argv[2]);
    for(i=0;i<ME1_GUEST_FILE_LIMIT;++i) CHECK(me1_guest_file_open(&fs,32,&ids[i])==0);
    CHECK(me1_guest_file_open(&fs,32,&h)==ME1_VFS_RANGE && h==0);
    CHECK(me1_guest_files_close_all(&fs)==0);
    CHECK(me1_guest_file_read(&fs,ids[0],4096,1,&n)==ME1_VFS_INVALID);
    fs.next_id=UINT64_MAX;
    CHECK(me1_guest_file_open(&fs,32,&h)==0 && h==UINT64_MAX);
    CHECK(me1_guest_file_close(&fs,h)==0);
    CHECK(me1_guest_file_open(&fs,32,&h)==ME1_VFS_RANGE);
    puts("PASS guest file contents, bounds, handles, seek, EOF, capacity, token exhaustion");
    return 0;
}
'''

def check(exe, root, relative):
    data = (root / relative).read_bytes()
    h = 14695981039346656037
    for b in data:
        h = ((h ^ b) * 1099511628211) & ((1 << 64) - 1)
    result = subprocess.run([str(exe), str(root), relative, str(len(data)), f'{h:x}'], capture_output=True, text=True)
    print(relative + ': ' + result.stdout.strip())
    if result.returncode:
        raise RuntimeError(result.stderr)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--real-root', type=Path)
    args = ap.parse_args()
    root = Path(__file__).resolve().parents[1]
    clang = shutil.which('clang') or 'C:/Program Files/LLVM/bin/clang.exe'
    with tempfile.TemporaryDirectory(prefix='me1-guest-files-') as tmp:
        tmp = Path(tmp)
        source = tmp / 'check.c'; source.write_text(HARNESS)
        exe = tmp / 'check.exe'
        vfs = root / 'runtime/vfs'
        subprocess.run([clang, '-std=c11', '-D_CRT_SECURE_NO_WARNINGS', '-Wall', '-Wextra', '-Werror', '-pedantic', '-I', str(vfs), str(source), str(vfs/'me1_vfs.c'), str(vfs/'me1_guest_files.c'), '-o', str(exe)], check=True)
        (tmp/'fixture.bin').write_bytes(b'0123456789abcdef')
        check(exe,tmp,'fixture.bin')
        if args.real_root:
            check(exe,args.real_root.resolve(),'BioGame/CookedOrbis/Autoload.ini')
            check(exe,args.real_root.resolve(),'BioGame/OrbisTOC.bin')
    return 0

if __name__ == '__main__': raise SystemExit(main())
