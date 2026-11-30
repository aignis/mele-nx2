#include "capture.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned char output[2*1024*1024];static size_t used,fail_after=(size_t)-1;
static int sink(const void*p,size_t n,void*unused){(void)unused;if(used+n>fail_after)return 0;assert(used+n<=sizeof output);memcpy(output+used,p,n);used+=n;return 1;}
int main(int argc,char**argv){
 int mode=argc>1?atoi(argv[1]):0;PfCapture c={0};
 assert(pc_configure(&c,1,0,29*PF_SECOND)==-1);
 assert(pc_configure(&c,1,3601*PF_SECOND,30*PF_SECOND)==-1);
 assert(pc_configure(&c,mode!=0,30*PF_SECOND,30*PF_SECOND)==0);
 assert(pc_configure(&c,1,0,30*PF_SECOND)==-1);
 assert(pc_bind(&c,0,100)==-1);assert(pc_bind(&c,123,100)==0);assert(pc_bind(&c,456,100)==-1);
 PcMeta initial=c.meta;
 int a,b;pf_activate(&a,123);pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,0x100,0x10000);
 pf_activate(&b,456);pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,0x200,0x10000);
 pc_tick(&c,30*PF_SECOND+99);const PfSample*s;assert(pf_records(&s)==0);
 uint64_t start=30*PF_SECOND+100;
 pc_tick(&c,start);pc_tick(&c,start);pc_tick(&c,start+3*PF_NS);
 if(!mode){assert(!pf_records(&s));assert(c.meta.state==PC_OFF);puts("PASS OFF frozen");return 0;}
 assert(pf_records(&s)==2&&c.meta.ticks==2&&c.meta.missed==2);
 assert(s[0].thread==123&&s[0].coverage==PF_INACTIVE&&s[0].function==0);
 pf_activate(&a,123);
 pc_tick(&c,start+4*PF_NS);assert(pf_records(&s)==3&&s[2].coverage==PF_VALID&&s[2].function==0x100);
 if(mode==2){for(unsigned i=0;i<PF_RECORDS;i++)pf_sample_thread(start+i,123);assert(pf_lost()==3);pc_finish(&c,start+5*PF_NS,0);assert(c.meta.state==PC_PARTIAL&&c.meta.reason==PC_LIMIT);}
 else if(mode==3){pc_finish(&c,start+5*PF_NS,PC_FATAL);assert(c.meta.state==PC_PARTIAL);}
 else pc_tick(&c,start+30*PF_SECOND);
 assert(c.finished);size_t n=pf_records(&s);pc_tick(&c,start+31*PF_SECOND);assert(pf_records(&s)==n);
 if(mode==4){fail_after=40;assert(!pc_seal(&c,sink,0));assert(c.meta.state==PC_FAILED&&c.meta.reason==PC_IO&&c.persisted==0);puts("PASS partial write failure");return 0;}
 assert(pc_seal(&c,sink,0));assert(c.persisted==n);
 size_t pos=0,rows=0;while(pos<used-sizeof(PcMeta)){
  uint64_t h[4],end;memcpy(h,output+pos,32);pos+=32;assert(h[0]==0x424b4650&&h[1]==rows&&h[2]<=64&&h[3]==72);
  assert(!memcmp(output+pos,s+rows,h[2]*72));pos+=h[2]*72;rows+=h[2];memcpy(&end,output+pos,8);pos+=8;assert(end==0x454e4650);
 }
 assert(rows==n&&used-pos==sizeof(PcMeta));PcMeta m;memcpy(&m,output+pos,sizeof m);assert(!memcmp(&m,&c.meta,sizeof m));
 assert(m.hz==100&&m.depth==512&&m.capacity==8192&&m.owner==123&&m.start_ns==start&&m.duration_ns==30*PF_SECOND);
 if(mode==1)assert(m.state==PC_COMPLETE);
 if(argc>2){FILE*f=fopen(argv[2],"wb");assert(f);assert(fwrite(&initial,sizeof initial,1,f)==1);assert(fwrite(output,used,1,f)==1);assert(!fclose(f));}
 puts("PASS owner, deferred window, limits, durable blocks and terminal status");return 0;
}
