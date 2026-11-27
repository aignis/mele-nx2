#include "lift_overlay.h"
#include "lift_resolution_config.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
int __real_rename(const char*,const char*);
int __wrap_rename(const char*a,const char*b) {
 if(getenv("FAIL_WRITE")){errno=EIO;return -1;}
 if(access(b,F_OK)==0){errno=EEXIST;return -1;}
 return __real_rename(a,b);
}
size_t __real_fwrite(const void*,size_t,size_t,FILE*);
size_t __wrap_fwrite(const void*p,size_t size,size_t count,FILE*f) {
 if(getenv("FAIL_DATA") && size==1 && count<128){errno=ENOSPC;return 0;}
 return __real_fwrite(p,size,count,f);
}
int main(int argc,char**argv) {
 if(argc!=4)return 2;
 LiftOverlay s;lift_overlay_init(&s);int loaded=lift_overlay_load(&s.config,argv[1]);lift_overlay_boot_resolution(&s);
 char text[256];lift_overlay_resolution_line(text,sizeof text,s.config.resolution,s.resolution_applied);
 printf("loaded=%d pending=%u applied=%u\n%s\n",loaded,s.config.resolution,s.resolution_applied,text);
 unsigned char src[16384],dst[16384];FILE*f=fopen(argv[3],"rb");if(!f)return 3;size_t n=fread(src,1,sizeof src,f);fclose(f);size_t out=0;
 if(s.resolution_applied){if(!resolution_rewrite(src,n,dst,sizeof dst,&out,0))return 4;}else{memcpy(dst,src,n);out=n;}
 f=fopen("served.bin","wb");if(!f)return 5;fwrite(dst,1,out,f);fclose(f);
 if(atoi(argv[2])) {
 s.open=1;s.submenu=1;s.selected=8;lift_overlay_input(&s,OVERLAY_RIGHT,1);
 int ok=lift_overlay_save(&s.config,argv[1]);
 lift_overlay_input(&s,0,2);lift_overlay_input(&s,OVERLAY_B,3);lift_overlay_input(&s,0,4);s.open=1;s.submenu=1;
 printf("save=%d pending=%u applied=%u\n",ok,s.config.resolution,s.resolution_applied);
 if(!ok)return 10;
 }
 return 0;
}
