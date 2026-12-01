int main(int argc,char**argv){assert(argc==3||argc==4);setbuf(stdout,NULL);struct sigaction act={0};act.sa_sigaction=crash;act.sa_flags=SA_SIGINFO;sigaction(SIGSEGV,&act,0);sigaction(SIGILL,&act,0);sigaction(SIGBUS,&act,0);sigaction(SIGALRM,&act,0);alarm(45);
 assert(!lift_savedata_set_root(argv[2]));assert(!call("sceSaveDataInitialize3",0,0,0));
 FILE*f=fopen(argv[1],"rb");assert(f&&!fseek(f,0,SEEK_END));size_t size=ftell(f);assert(!fseek(f,65536,SEEK_SET));void*image=mmap((void*)65536,0x3000000-65536,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);assert(image==(void*)65536);assert(fread(image,1,size-65536,f)==size-65536);fclose(f);
 /* Standard ABI bindings only. Guest code and serialized bytes are unmodified. */
 uint8_t*thunks=mmap(NULL,65536,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(thunks!=MAP_FAILED);
 for(size_t i=0;i<sizeof(imports)/sizeof(imports[0]);i++){
  const char*n=imports[i].name;void*fn=NULL;
  if(!strcmp(n,"malloc")||!strcmp(n,"free")||!strcmp(n,"realloc")||!strcmp(n,"calloc")||!strcmp(n,"memcpy")||!strcmp(n,"memmove")||!strcmp(n,"memset")||!strcmp(n,"memcmp")||!strcmp(n,"strlen")||!strcmp(n,"strcmp")||!strcmp(n,"strncmp")||!strcmp(n,"strcpy")||!strcmp(n,"strncpy")||!strcmp(n,"strcat")||!strcmp(n,"strchr")||!strcmp(n,"strrchr"))fn=dlsym(RTLD_DEFAULT,n);
  if(!strcmp(n,"malloc"))fn=gmalloc;if(!strcmp(n,"calloc"))fn=gcalloc;if(!strcmp(n,"realloc"))fn=grelalloc;if(!strcmp(n,"free"))fn=gfree;
  if(!strcmp(n,"wcslen"))fn=wlen16;if(!strcmp(n,"wcsstr"))fn=wstr16;if(!strcmp(n,"wcschr"))fn=wch16;if(!strcmp(n,"wcscmp"))fn=wcmp16;if(!strcmp(n,"_Towctrans"))fn=tow16;
  if(!strcmp(n,"sceUserServiceGetInitialUser"))fn=user_initial;
  if(!strcmp(n,"scePthreadGetthreadid"))fn=thread_id;
  if(!strcmp(n,"scePthreadMutexLock"))fn=mutex_lock;
  if(!strcmp(n,"scePthreadMutexUnlock"))fn=mutex_unlock;
  if(!strcmp(n,"vsnwprintf_s"))fn=fmt16;
  if(!strcmp(n,"wcsncpy"))fn=wncpy16;if(!strcmp(n,"wcscpy"))fn=wcpy16;if(!strcmp(n,"wcsncmp"))fn=wncmp16;if(!strcmp(n,"wcsrchr"))fn=wrch16;
  if(!strcmp(n,"sceSaveDataMount2"))fn=kmount;if(!strcmp(n,"sceSaveDataUmount"))fn=kumount;
  if(!strcmp(n,"sceKernelStat"))fn=kstat;
  if(!strcmp(n,"sceKernelOpen"))fn=kopen;
  if(!strcmp(n,"sceKernelRead"))fn=kread;
  if(!strcmp(n,"sceKernelClose"))fn=kclose;
  if(!strcmp(n,"sceSaveDataDirNameSearch"))fn=ksearch;
  if(!strcmp(n,"strncpy_s"))fn=ncpy_s;
  if(!strcmp(n,"strlcpy"))fn=strlcopy;
  if(!fn){uint8_t*t=thunks+32*i;t[0]=0x49;t[1]=0xba;uint64_t name=(uintptr_t)n;memcpy(t+2,&name,8);t[10]=0x49;t[11]=0xbb;uint64_t dest=(uintptr_t)unsupported;memcpy(t+12,&dest,8);t[20]=0x41;t[21]=0xff;t[22]=0xe3;fn=t;}
  memcpy((void*)imports[i].slot,&fn,8);
 }
 *(uint64_t*)0x259ab00=(uintptr_t)&guard;
 *(void**)0x2777c00=file_vtable; file_vtable[15]=(void*)0x161f1e0;
 assert(!mprotect((void*)65536,0x1d00000-65536,PROT_READ|PROT_EXEC));
