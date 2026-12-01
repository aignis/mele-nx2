static size_t strlcopy(char*d,const char*s,size_t n){size_t z=strlen(s);if(n){size_t c=z<n-1?z:n-1;memcpy(d,s,c);d[c]=0;}return z;}
static void*file_vtable[32];
static int ncpy_s(char*d,size_t cap,const char*s,size_t n){assert(cap);size_t len=strnlen(s,n);if(len>=cap){d[0]=0;return 34;}memcpy(d,s,len);d[len]=0;return 0;}
static unsigned searches;
static int ksearch(const void*in,void*out){
 memcpy(g+1200,in,64);memcpy(g+1300,out,56);const char*pattern=*(char*const*)((char*)in+16);assert(pattern&&strlen(pattern)<32);strcpy((char*)g+1400,pattern);p64(1216,1400);
 unsigned cap=*(unsigned*)((char*)out+16);assert(cap<=1024);void*names=*(void**)((char*)out+8);void*params=*(void**)((char*)out+24);void*infos=*(void**)((char*)out+32);
 p64(1308,8192);p64(1324,65536);p64(1332,1500000);uint64_t r=call("sceSaveDataDirNameSearch",1200,1300,0);
 if(!r){unsigned count=*(unsigned*)(g+1300);assert(count<=cap);memcpy(names,g+8192,count*32);if(params)memcpy(params,g+65536,count*1328);if(infos)memcpy(infos,g+1500000,count*48);memcpy(out,g+1300,4);memcpy((char*)out+20,g+1320,4);}
 printf("ORIGINAL_SEARCH pattern=%s rc=%#x count=%u\n",pattern,(unsigned)r,*(unsigned*)out);assert(!strcmp(pattern,"M1.%"));searches++;return r;
}
struct Array {void*data;int count,cap;};
static void ascii(char*d,const struct Array*a){assert(a->count<256);uint16_t*w=a->data;int i=0;if(w)for(;w[i];i++){assert(w[i]<128);d[i]=w[i];}d[i]=0;}
static void utf(uint16_t*d,const char*s){do{*d++=(unsigned char)*s;}while(*s++);}
static char names[4][128];
static void construct(void){
 for(int kind=0;kind<4;kind++){
 uint8_t obj[64]={0};*(uint32_t*)(obj+32)=42;obj[40]=kind;struct Array out={0},input={0};
 int(*ctor)(void*,void*,void*)=(void*)0x1c5d310;assert(ctor(obj,&out,&input)==1);ascii(names[kind],&out);printf("CONSTRUCTOR kind=%d index=42 name=%s\n",kind,names[kind]);
 ((void(*)(void*,void*))0x164a2e0)(*(void**)0x267e520,out.data);
 }
 assert(!strcmp(names[0],"Save_0042"));assert(!strcmp(names[1],"QuickSave"));assert(!strcmp(names[2],"AutoSave"));assert(!strcmp(names[3],"ChapterSave"));
}
static uint8_t payload[257];
static void mountdir(const char*dir,int write){memset(g+128,0,64);p32(128,0x10000001);p64(136,512);p64(144,96);p32(152,write?34:1);strcpy((char*)g+512,dir);assert(!call("sceSaveDataMount2",128,256,0));}
static void write_save(const char*name,int kind){
 payload[0]=kind;char dir[64],path[256];snprintf(dir,sizeof dir,"M1.%s",name);snprintf(path,sizeof path,"/savedata0/%s.ps4sav",name);mountdir(dir,1);
 strcpy((char*)g+1000,path);uint64_t fd=call("sceKernelOpen",1000,0x602,0666);assert(fd<0x80000000);
 memcpy(g+30000,payload,sizeof payload);assert(call("sceKernelWrite",fd,30000,sizeof payload)==sizeof payload);assert(!call("sceKernelClose",fd,0,0));
 memset(g+4000,0,1328);strcpy((char*)g+4000,"T1561 synthetic");snprintf((char*)g+4128,128,"SubtitleProbe_%s",name);snprintf((char*)g+4256,1024,"SyntheticCareer_%s",name);
 uint64_t a[38]={0},r;a[5]=256;a[4]=0;a[3]=4000;a[2]=1328;assert(lift_savedata_hle("sceSaveDataSetParam",a,g,sizeof g,&r)&&!r);
 FILE*f=fopen("/mnt/v/masseffect/me1-sw2/out/126-real-profile-load/input-copy/268435457/M1.GamerProfile/sce_sys/icon0.png","rb");assert(f);size_t size=fread(g+60000,1,100000,f);assert(size==52866);fclose(f);memset(g+5000,0,56);p64(5000,60000);p64(5008,size);p64(5016,size);assert(!call("sceSaveDataSaveIcon",256,5000,0));
 assert(!call("sceSaveDataUmount",256,0,0));printf("WRITE_PERSISTED kind=%d directory=%s payload=%zu icon=%zu\n",kind,dir,sizeof payload,size);
}
static void release_array(struct Array*a){((void(*)(void*,void*))0x164a2e0)(*(void**)0x267e520,a->data);memset(a,0,sizeof *a);}
static void verify(void){
 struct Array listed={0};((void(*)(void*,void*))0x161f1e0)(NULL,&listed);assert(listed.count==5);unsigned found=0;
 for(int i=0;i<listed.count;i++){char s[256];ascii(s,&((struct Array*)listed.data)[i]);printf("ENUM_ROW %s\n",s);for(int k=0;k<4;k++){char expected[256];snprintf(expected,sizeof expected,"M1.%s:SyntheticCareer_%s",names[k],names[k]);if(!strcmp(s,expected))found|=1u<<k;}}
 assert(found==15);
 struct Array parsed={0};((void(*)(void*,void*))0x1c5c810)(&parsed,&listed);printf("PARSER records=%d\n",parsed.count);assert(parsed.count==5);
 unsigned parsed_found=0;for(int i=0;i<parsed.count;i++){char a[256],b[256],c[256];char*row=(char*)parsed.data+i*64;ascii(a,(void*)row);ascii(b,(void*)(row+16));ascii(c,(void*)(row+48));printf("PARSED name=%s subtitle=%s source=%s type=%u index=%d\n",a,b,c,*(unsigned char*)(row+40),*(int*)(row+32));for(int k=0;k<4;k++){char expected[256],description[256];snprintf(expected,sizeof expected,"M1.%s",names[k]);snprintf(description,sizeof description,"SyntheticCareer_%s",names[k]);if(!strcmp(c,expected)){assert(!strcmp(a,"SyntheticCareer")&&!strcmp(b,description));parsed_found|=1u<<k;}}}assert(parsed_found==15);
 struct Array filtered={0};((void(*)(void*,void*))0x1c590e0)(NULL,&filtered);printf("FILTER count=%d\n",filtered.count);assert(filtered.count==1);
 for(int i=0;i<filtered.count;i++){char s[256];ascii(s,&((struct Array*)filtered.data)[i]);printf("FILTER_ROW %s\n",s);assert(!strcmp(s,"SyntheticCareer"));}
 for(int k=0;k<4;k++){
 payload[0]=k;char dir[64];snprintf(dir,sizeof dir,"M1.%s",names[k]);mountdir(dir,0);
 char full[256];snprintf(full,sizeof full,"/savedata0/%s.ps4sav",names[k]);uint8_t st[120];assert(!kstat(full,st));assert(*(int64_t*)(st+72)==sizeof payload);int fd=kopen(full,0,0);uint8_t direct[257];assert(kread(fd,direct,sizeof direct)==sizeof direct&&!memcmp(direct,payload,sizeof direct));assert(!kclose(fd));assert(!call("sceSaveDataUmount",256,0,0));printf("DIRECT_STAT_READ name=%s match=1 bytes=%zu\n",names[k],sizeof payload);
 char path[256];snprintf(path,sizeof path,"%s.ps4sav",names[k]);uint16_t wide[256];utf(wide,path);struct Array bytes={0};unsigned before=stats;
 ((void(*)(void*,void*,void*))0x161fdd0)(NULL,&bytes,wide);if(k==0){assert(stats==before&&!bytes.count&&!bytes.data);puts("EXACT_BLOCKER original_reader=Save_0042 directory=M1.Save@0042 Mount2=0x809f0000 no_stat_open_read=1");continue;}
 assert(stats==before+1&&bytes.count==sizeof payload&&!memcmp(bytes.data,payload,sizeof payload));printf("FULL_READ name=%s bytes=%d match=1\n",path,bytes.count);release_array(&bytes);
 }
 for(int i=0;i<listed.count;i++)release_array(&((struct Array*)listed.data)[i]);release_array(&listed);
 ((void(*)(void*))0x1c4b520)(&parsed);
 for(int i=0;i<filtered.count;i++)release_array(&((struct Array*)filtered.data)[i]);release_array(&filtered);
 assert(locks==unlocks&&*(unsigned*)0x2777094==0);assert(live()==1);printf("BANK_PASS normal_slot_original_reader=blocked stat=%u open=%u read=%u close=%u searches=%u temporary_allocations=0\n",stats,opens,reads,closes,searches);
}
