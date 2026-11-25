// Test-only transport: the real provider stays in this Vulkan process; ARM
// executes the generated store in QEMU through the same shared backing inode.
struct T40Backing {int fd;uint64_t offset,inode;};
static T40Backing backing_for(uint64_t address){
 std::ifstream maps("/proc/self/maps");std::string line;
 while(std::getline(maps,line)){
  unsigned long lo=0,hi=0,offset=0,inode=0;unsigned major_id=0,minor_id=0;char perms[8]={0};
  if(std::sscanf(line.c_str(),"%lx-%lx %7s %lx %x:%x %lu",&lo,&hi,perms,&offset,&major_id,&minor_id,&inode)!=7)continue;
  if(address<lo||address>=hi)continue;check(perms[3]=='s'&&inode,"guest resource is not a shared backing mapping");
  for(int fd=3;fd<1024;fd++){struct stat st{};if(fstat(fd,&st)||uint64_t(st.st_ino)!=inode)continue;
   int copy=fcntl(fd,F_DUPFD,3);check(copy>=0,"duplicate inherited backing fd");
   std::fprintf(stderr,"T40_BACKING guest=%llx map=%lx file_offset=%lx inode=%lu fd=%d\n",(unsigned long long)address,lo,offset+address-lo,inode,copy);return {copy,offset+address-lo,inode};
  }
  check(false,"shared inode fd not found");
 }
 check(false,"guest mapping not found");return {-1,0,0};
}
struct T40Message {uint64_t op,address,size,token;};
static void rpc_all(int fd,void*buf,size_t n,bool sending){for(size_t off=0;off<n;){ssize_t k=sending?write(fd,static_cast<char*>(buf)+off,n-off):read(fd,static_cast<char*>(buf)+off,n-off);if(k<0&&errno==EINTR)continue;check(k>0,"ARM RPC transport closed");off+=size_t(k);}}
static void execute_generated(const T40Backing& backing,bool raw,uint64_t bytes){
 int sockets[2];check(socketpair(AF_UNIX,SOCK_STREAM,0,sockets)==0,"socketpair");const char*binary=std::getenv("T40_CHILD");check(binary,"T40_CHILD not set");
 std::vector<std::string> words{"qemu-aarch64-static","-cpu","max",binary,std::to_string(sockets[1]),std::to_string(backing.fd),std::to_string(backing.offset),std::to_string(state.begin),std::to_string(state.store-state.begin),raw?"1":"0","1",std::to_string(bytes)};
 std::vector<char*> args;for(auto& s:words)args.push_back(s.data());args.push_back(nullptr);
 posix_spawn_file_actions_t actions;posix_spawn_file_actions_init(&actions);posix_spawn_file_actions_addclose(&actions,sockets[0]);pid_t pid{};
 int rc=posix_spawnp(&pid,"qemu-aarch64-static",&actions,nullptr,args.data(),environ);posix_spawn_file_actions_destroy(&actions);check(!rc,"spawn ARM guest");close(sockets[1]);
 unsigned acquires=0,releases=0;
 for(;;){T40Message m{};rpc_all(sockets[0],&m,sizeof(m),false);
  if(m.op==0){state.attempted.store(true,std::memory_order_release);m.token=1;}
  else if(m.op==1){check(m.address==state.store&&m.size==16,"generated writer normalized interval mismatch");state.attempted.store(true,std::memory_order_release);m.token=lift_vc_memory_write_acquire(m.address,m.size);check(m.token,"real provider rejected generated guest");++acquires;}
  else if(m.op==2){lift_vc_memory_write_release(m.token);++releases;}
  else if(m.op==3){state.expected_guest.assign(reinterpret_cast<const u8*>(state.store),reinterpret_cast<const u8*>(state.store)+state.width);state.finished.store(true,std::memory_order_release);rpc_all(sockets[0],&m,sizeof(m),true);break;}
  else check(false,"unknown ARM request");rpc_all(sockets[0],&m,sizeof(m),true);
 }
 close(sockets[0]);int status=0;check(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&!WEXITSTATUS(status),"ARM generated store failed");check(acquires==releases&&acquires==(raw?0u:2u),"lease count does not include both aliases");
 std::fprintf(stderr,"T40_RPC_DONE acquires=%u releases=%u aliases=2\n",acquires,releases);
}
