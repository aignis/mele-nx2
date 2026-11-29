// The runner injects the exact production enum, SafeToDownload and ExpandImage.
using u32=unsigned; using ImageId=unsigned;
static bool True(unsigned x){return x!=0;} static bool False(unsigned x){return x==0;}
@ENUM@
#define OPS(op) static ImageFlagBits operator op(ImageFlagBits a,ImageFlagBits b){return ImageFlagBits(unsigned(a) op unsigned(b));}
OPS(|) OPS(&)
static ImageFlagBits operator~(ImageFlagBits a){return ImageFlagBits(~unsigned(a));}
static ImageFlagBits& operator|=(ImageFlagBits& a,ImageFlagBits b){return a=a|b;}
static ImageFlagBits& operator&=(ImageFlagBits& a,ImageFlagBits b){return a=a&b;}
struct ImageInfo{unsigned size;};
struct Image {
 ImageFlagBits flags=Empty; ImageInfo info{};
 struct {unsigned is_bound=0,is_target=0,needs_rebind=0;} binding;
 unsigned bytes[8]{},copies=0; bool freed=false;
 @PREDICATE@
 // Simulated GPU endpoint: copy the existing extent, keeping added upload bytes.
 void CopyImage(Image& src){++copies;flags|=GpuContentWritten;
  if(True(src.flags&GpuModified))flags|=GpuModified;
  for(unsigned i=0;i<src.info.size;++i)bytes[i]=src.bytes[i];}
};
struct Slots {Image images[3]; Image& operator[](unsigned i){return images[i];}
 unsigned insert(int,int,int,int,const ImageInfo& info){images[2]=Image{};images[2].info=info;images[2].flags=CpuDirty;return 2;}};
struct TextureCache {
 Slots slot_images;int instance=0,scheduler=0,blit_helper=0,slot_image_views=0;
 unsigned events=0,refreshes=0,registered=0,tracked=0;
 void RegisterImage(unsigned id){registered=id;events=1;}
 void RefreshImage(Image& image){if(events!=1)__builtin_trap();events=2;++refreshes;
  for(unsigned i=0;i<image.info.size;++i)image.bytes[i]=100+i;}
 void FreeImage(unsigned id){if(events!=2)__builtin_trap();events=3;slot_images[id].freed=true;}
 void TrackImage(unsigned id){if(events!=3)__builtin_trap();events=4;tracked=id;}
 ImageId ExpandImage(const ImageInfo&,ImageId);
};
@FUNCTION@
static unsigned run(){unsigned failed=0;
 for(unsigned flags=0;flags<256;++flags)for(unsigned binding=0;binding<4;++binding)for(unsigned size=1;size<=3;++size){
  TextureCache c;auto& src=c.slot_images[1];src.flags=ImageFlagBits(flags);src.info.size=size;
  src.binding.is_bound=binding&1;src.binding.is_target=binding&2;
  for(unsigned i=0;i<size;++i)src.bytes[i]=900+i;
  unsigned id=c.ExpandImage(ImageInfo{size+2},1);auto& dst=c.slot_images[id];
  // Independent contract: GPU-written AND no possible CPU/buffer dirtiness.
  const bool valid=(flags&8)&&!(flags&7);bool bad=false;
  for(unsigned i=0;i<size+2;++i)if(dst.bytes[i]!=(valid&&i<size?900+i:100+i))bad=true;
  if(dst.copies!=unsigned(valid)||bool(dst.flags&GpuModified)!=valid||bool(dst.flags&Dirty))bad=true;
  if(!src.freed||src.binding.needs_rebind!=unsigned(binding!=0)||c.refreshes!=1||c.events!=4||c.registered!=2||c.tracked!=2)bad=true;
  failed+=bad;
 }
 return failed;
}
static long sys(long n,long a,long b,long c){register long x8 asm("x8")=n;register long x0 asm("x0")=a;register long x1 asm("x1")=b;register long x2 asm("x2")=c;asm volatile("svc 0":"+r"(x0):"r"(x8),"r"(x1),"r"(x2):"memory");return x0;}
extern "C" void _start(){unsigned failures=run();const char* msg=failures?"FAIL ExpandImage contract\n":"PASS ExpandImage 3072 cases\n";unsigned n=0;while(msg[n])++n;sys(64,1,(long)msg,n);char count[16];unsigned pos=15;count[pos]=10;do{count[--pos]=char(48+failures%10);failures/=10;}while(failures);sys(64,1,(long)(count+pos),16-pos);sys(93,msg[0]=='F'?1:0,0,0);__builtin_unreachable();}
