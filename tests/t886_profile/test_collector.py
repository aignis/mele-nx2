#!/usr/bin/env python3
import subprocess,tempfile,struct,fcntl
from pathlib import Path
r=Path(__file__).resolve().parents[2]
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp);src=d/'smoke.c'
 src.write_text('''#define _GNU_SOURCE
#include <signal.h>
#include <ucontext.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int me1_current_slot(void){return -1;}
#include "'''+str(r/'tests/t886_profile/collector.h')+'''"
int main(void){host_enable_samples();for(int i=0;i<100;i++){errno=EDOM;raise(SIGALRM);if(errno!=EDOM)return 2;}return 0;}
''')
 subprocess.run(['aarch64-linux-gnu-gcc','-O2','-static',str(src),'-o',str(d/'smoke')],check=True)
 subprocess.run(['qemu-aarch64-static','-E','ME1_SAMPLE_FILE='+str(d/'raw'),str(d/'smoke')],check=True)
 raw=(d/'raw').read_bytes();assert len(raw)==6400
 rows=list(struct.iter_unpack('<QQqQQQQQ',raw));assert [x[0] for x in rows]==list(range(1,101));assert len({x[1] for x in rows})==1;assert all(x[2]==-1 and x[3]%4==0 and x[3]>0 for x in rows)
 print('PASS 100 AArch64 signal records, TID/slot/PC/sequence and errno preservation')
