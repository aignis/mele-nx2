extern const uint32_t* shader_probe_regs;
extern size_t shader_probe_reg_count;
std::pair<std::string,std::string> shader_request_resources(gcn_shader*,const gcn_compile_desc&);
void shader_probe_record(const gcn_compile_desc&, gcn_shader*, const char* override_prefix = nullptr);
// Local precompiled GCN variants. Included after Sha256, inside the replay
// namespace. Wire contract: LE u32 lengths, bounded strings/blobs, SHA-256 of
// complete payload.
struct ShaderPackageError : std::runtime_error {
  using std::runtime_error::runtime_error;
};
struct ShaderPackage {
  struct Entry {
    std::string key;
    std::vector<uint8_t> blob;
  };
  std::vector<Entry> entries;
  uint64_t compiles = 0, hits = 0, misses = 0;
  bool loaded = false, no_compile = false;
  std::string input, output, destination;
  static constexpr size_t max_bytes = 128 * 1024 * 1024;
  enum Reason : uint32_t { MissingCode, IncompatibleVariant, Contract, Blob, CompileFailure, IdentityRead, ReasonCount };
  static const char* reason_name(uint32_t reason) {
    static const char* names[ReasonCount]={"code_absent","variant_incompatible","contract","blob","compile_failure","identity_read"};
    return reason<ReasonCount?names[reason]:"invalid";
  }
  std::string initialization_error;Reason initialization_reason=Contract;
  std::array<std::string,ReasonCount> request_paths;uint64_t request_dump_errors=0;
  uint64_t reasons[ReasonCount]{}, generation=1, negative_hits=0, negative_invalidations=0, blob_rejections=0, admissions=0, admission_bypasses=0;
  struct Transcript {
    struct Read {uint64_t address;uint32_t size;bool ok;std::vector<uint8_t> bytes;};
    gcn_read_guest_fn source=nullptr;void* context=nullptr;
    std::vector<Read> reads;size_t bytes=0;bool truncated=false;
    static constexpr size_t limit=2*1024*1024;
    static bool read(void* context,uint64_t address,void* dst,uint64_t n) {
      auto& t=*static_cast<Transcript*>(context);bool ok=t.source(t.context,address,dst,n);
      if(n>1024*1024||t.reads.size()>=4096||n+sizeof(Read)>limit-t.bytes){t.truncated=true;return ok;}
      try {Read r{address,uint32_t(n),ok,{}};if(ok)r.bytes.assign(static_cast<uint8_t*>(dst),static_cast<uint8_t*>(dst)+n);t.bytes+=sizeof(Read)+r.bytes.size();t.reads.push_back(std::move(r));}catch(...){t.truncated=true;}
      return ok;
    }
    bool unchanged(gcn_read_guest_fn read,void* context) const {
      if(truncated)return false;
      for(const auto& r:reads){std::vector<uint8_t> b(r.size);bool ok=read(context,r.address,b.data(),r.size);if(ok!=r.ok||(ok&&b!=r.bytes))return false;}
      return true;
    }
  };
  struct FirstRequest {
    bool seen=false, complete=false, compile_attempted=false;
    uint32_t reason=0,hw=0,sw=0,flags=0;uint64_t address=0,flip=0,sequence=0;
    std::string key,detail,contract,reference_resources,reference_flat;
    gcn_runtime_info runtime{};gcn_profile profile{};uint32_t user_data[16]{};
    std::vector<uint32_t> regs;Transcript transcript;
    size_t footprint() const { return transcript.bytes+regs.size()*4+key.size()+detail.size()+contract.size()+reference_resources.size()+reference_flat.size(); }
  };
  std::array<FirstRequest,ReasonCount> first_requests;
  static constexpr size_t request_budget=8*1024*1024;
  uint64_t request_flip=0,request_sequence=0,request_budget_rejections=0;
  size_t request_bytes=0;
  FirstRequest* first_request() {
    FirstRequest* first=nullptr;
    for(auto& r:first_requests)if(r.seen&&(!first||(r.complete&&!first->complete)||(r.complete==first->complete&&r.sequence<first->sequence)))first=&r;
    return first;
  }
  struct Negative {std::string identity,error,contract;gcn_status status;uint64_t generation;Transcript transcript;};
  std::vector<Negative> negatives;
  size_t negative_bytes=0;std::string negative_contract;
  void invalidate_negative(){++generation;if(!negatives.empty())++negative_invalidations;negatives.clear();negative_bytes=0;}
  void remember(const gcn_compile_desc& d,uint32_t reason,const std::string& key,const std::string& detail,Transcript&& transcript,bool attempted,gcn_shader* compiled=nullptr) {
    if(reason>=ReasonCount)return;
    auto& stored=first_requests[reason];
    if(stored.complete)return;
    FirstRequest pending;pending.seen=true;pending.compile_attempted=attempted;pending.reason=reason;pending.address=d.code_addr;pending.flip=request_flip;pending.sequence=++request_sequence;
    pending.hw=d.hw_stage;pending.sw=d.sw_stage;pending.flags=d.flags;pending.key=key;pending.detail=detail.substr(0,512);pending.contract=gcn_shader_cache_id();pending.runtime=*d.runtime;pending.profile=*d.profile;std::memcpy(pending.user_data,d.user_data,64);
    if(shader_probe_regs&&shader_probe_reg_count>=0xd000&&shader_probe_reg_count<=65536)
      pending.regs.assign(shader_probe_regs,shader_probe_regs+shader_probe_reg_count);
    if(!pending.regs.empty()) {
      uint64_t address=0;uint32_t user[16]{};
      if(d.hw_stage>GCN_HW_CS||!gcn_stage_from_regs(pending.regs.data(),pending.regs.size(),static_cast<gcn_hw_stage>(d.hw_stage),&address,user)||address!=d.code_addr||std::memcmp(user,d.user_data,64))
        std::vector<uint32_t>().swap(pending.regs);
    }
    if(compiled) {
      auto tracked=d;tracked.read_guest=Transcript::read;tracked.read_ctx=&transcript;
      const auto sig=shader_request_resources(compiled,tracked);pending.reference_resources=sig.first;pending.reference_flat=sig.second;
    }
    pending.complete=attempted&&!transcript.truncated&&!pending.regs.empty();
    if(stored.seen&&!pending.complete)return;
    pending.transcript=std::move(transcript);pending.transcript.source=nullptr;pending.transcript.context=nullptr;
    const size_t previous=stored.footprint();
    if(pending.footprint()>request_budget-(request_bytes-previous)) {
      ++request_budget_rejections;std::vector<Transcript::Read>().swap(pending.transcript.reads);pending.transcript.bytes=0;pending.transcript.truncated=true;std::vector<uint32_t>().swap(pending.regs);pending.complete=false;
    }
    request_bytes=request_bytes-previous+pending.footprint();stored=std::move(pending);
  }
  void dump_request(const std::string& path,const FirstRequest& r) const {
    if(!r.seen)return;std::vector<uint8_t> body;
    str(body,target());str(body,r.contract);u32(body,r.reason);u32(body,r.complete);u32(body,r.compile_attempted);u32(body,r.transcript.truncated);u32(body,r.hw);u32(body,r.sw);u32(body,r.flags);bytes(body,&r.address,8);bytes(body,&r.flip,8);str(body,r.key);str(body,r.detail);u32(body,sizeof(r.runtime));bytes(body,&r.runtime,sizeof(r.runtime));u32(body,sizeof(r.profile));bytes(body,&r.profile,sizeof(r.profile));bytes(body,r.user_data,64);
    u32(body,uint32_t(r.regs.size()));bytes(body,r.regs.data(),r.regs.size()*4);
    str(body,r.reference_resources);str(body,r.reference_flat);
    u32(body,uint32_t(r.transcript.reads.size()));
    for(const auto& read:r.transcript.reads){bytes(body,&read.address,8);u32(body,read.size);u32(body,read.ok);if(read.ok)bytes(body,read.bytes.data(),read.bytes.size());}
    if(body.size()>4*1024*1024)throw ShaderPackageError("shader request file limit");
    const std::string temp=path+".tmp";std::ofstream f(temp,std::ios::binary|std::ios::trunc);const auto hash=digest(body.data(),body.size());f.write("ME1REQ03",8);f.write(hash.data(),64);f.write(reinterpret_cast<const char*>(body.data()),body.size());f.close();if(!f)throw ShaderPackageError("shader first request write failed");
#if defined(_WIN32)
    if(!MoveFileExA(temp.c_str(),path.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH))throw ShaderPackageError("shader request replace failed");
#else
    if(std::rename(temp.c_str(),path.c_str()))throw ShaderPackageError("shader request replace failed");
#endif
  }
  void dump_first_request(const std::string& path) {
    if(const auto* r=first_request())dump_request(path,*r);
  }
  static std::string digest(const void *p, size_t n) {
    Sha256 h(true);
    h.update(p, n);
    char hex[65];
    h.finish_hex(hex);
    return hex;
  }
  static void u32(std::vector<uint8_t> &b, uint32_t v) {
    for (unsigned i = 0; i < 4; ++i)
      b.push_back(uint8_t(v >> (8 * i)));
  }
  static void bytes(std::vector<uint8_t> &b, const void *p, size_t n) {
    if (n > max_bytes || b.size() > max_bytes - n)
      throw ShaderPackageError("shader package exceeds limit");
    if(!n)return;
    const auto *a = static_cast<const uint8_t *>(p);
    b.insert(b.end(), a, a + n);
  }
  static void str(std::vector<uint8_t> &b, const std::string &s) {
    u32(b, uint32_t(s.size()));
    bytes(b, s.data(), s.size());
  }
  struct Reader {
    const std::vector<uint8_t> &b;
    size_t pos = 0;
    void take(void *p, size_t n) {
      if (n > b.size() - pos)
        throw ShaderPackageError("truncated shader package");
      memcpy(p, b.data() + pos, n);
      pos += n;
    }
    uint32_t u32() {
      uint8_t a[4];
      take(a, 4);
      return uint32_t(a[0]) | (uint32_t(a[1]) << 8) | (uint32_t(a[2]) << 16) |
             (uint32_t(a[3]) << 24);
    }
    std::string str(size_t limit = 4096) {
      auto n = u32();
      if (n > limit || n > b.size() - pos)
        throw ShaderPackageError("shader package string limit");
      std::string s(reinterpret_cast<const char *>(b.data() + pos), n);
      pos += n;
      return s;
    }
  };
  static const char* target() {
#if defined(__SWITCH__)
    return "switch2-aarch64-libounce";
#elif defined(_WIN64)
    return "windows-x64-msvc";
#else
    return "unsupported-host";
#endif
  }
  void load(const std::string &path, bool allow_legacy_probe = false) {
    invalidate_negative();
    std::ifstream f(path, std::ios::binary | std::ios::ate);
    if (!f)
      throw ShaderPackageError("cannot open shader package: " + path);
    auto n = f.tellg();
    if (n < 72 || n > std::streamoff(max_bytes))
      throw ShaderPackageError("shader package size limit");
    std::vector<uint8_t> b(static_cast<size_t>(n));
    f.seekg(0);
    if (!f.read(reinterpret_cast<char *>(b.data()), b.size()))
      throw ShaderPackageError("shader package read failed");
    Reader r{b};
    char magic[8];
    r.take(magic, 8);
    const bool legacy=!memcmp(magic,"ME1SPK01",8);
    if(memcmp(magic,"ME1SPK03",8)&&memcmp(magic,"ME1SPK02",8)&&!legacy)throw ShaderPackageError("shader package format mismatch");
    if(legacy&&!allow_legacy_probe)throw ShaderPackageError("shader package lacks explicit destination ABI");
    char hash[64];
    r.take(hash, 64);
    if (std::string(hash, 64) != digest(b.data() + 72, b.size() - 72))
      throw ShaderPackageError("shader package integrity mismatch");
    destination=legacy?"legacy-unspecified":r.str();
    if(!legacy&&destination!=target())throw ShaderPackageError("shader package destination ABI mismatch");
    if(!std::strcmp(target(),"unsupported-host"))throw ShaderPackageError("unsupported shader package host ABI");
    if (r.str() != gcn_shader_cache_id())
      throw ShaderPackageError("shader package translator contract mismatch");
    const auto count = r.u32();
    if (count > 4096)
      throw ShaderPackageError("shader package entry limit");
    std::vector<Entry> pending;
    for (uint32_t i = 0; i < count; ++i) {
      Entry e;
      e.key = r.str();
      auto len = r.u32();
      if (len > 16 * 1024 * 1024 || len > b.size() - r.pos)
        throw ShaderPackageError("shader blob size limit");
      e.blob.resize(len);
      r.take(e.blob.data(), len);
      pending.push_back(std::move(e));
    }
    if (r.pos != b.size())
      throw ShaderPackageError("shader package trailing bytes");
    entries = std::move(pending);initialization_error.clear();
  }
  void save() {
    std::vector<uint8_t> body;
    str(body, target());
    str(body, gcn_shader_cache_id());
    u32(body, uint32_t(entries.size()));
    for (const auto &e : entries) {
      str(body, e.key);
      u32(body, uint32_t(e.blob.size()));
      bytes(body, e.blob.data(), e.blob.size());
    }
    const std::string temp = output + ".tmp";
    std::ofstream f(temp, std::ios::binary | std::ios::trunc);
    auto h = digest(body.data(), body.size());
    f.write("ME1SPK03", 8);
    f.write(h.data(), 64);
    f.write(reinterpret_cast<const char *>(body.data()), body.size());
    f.close();
    if (!f)
      throw ShaderPackageError("shader package write failed");
#if defined(_WIN32)
    if (!MoveFileExA(temp.c_str(), output.c_str(),
                     MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH))
      throw ShaderPackageError("shader package replace failed");
#else
    if (std::rename(temp.c_str(), output.c_str()))
      throw ShaderPackageError("shader package replace failed");
#endif
  }
  void init() {
    if (loaded)
      return;
    if (const char *p = std::getenv("ME1_SHADER_PACKAGE"))
      input = p;
    if (const char *p = std::getenv("ME1_SHADER_EXPORT"))
      output = p;
    std::string mode;
    if(const char* value=std::getenv("ME1_SHADER_MODE"))mode=value;
#if defined(__SWITCH__)
    if(mode.empty()){std::ifstream mode_file("sdmc:/me1/shader-mode.txt");mode_file>>mode;}
#endif
    if(!mode.empty()&&mode!="normal"&&mode!="strict")throw ShaderPackageError("unknown shader mode");
    if(mode=="strict")no_compile=true;
#if defined(__SWITCH__)
    if (input.empty()) {
      std::ifstream f("sdmc:/me1/shaders.me1spk");
      if (f || no_compile)
        input = "sdmc:/me1/shaders.me1spk";
    }
#endif
    if (!input.empty()) {
      try{load(input);}catch(const ShaderPackageError& e){initialization_error=e.what();initialization_reason=(initialization_error.find("integrity")!=std::string::npos||initialization_error.find("size")!=std::string::npos||initialization_error.find("blob")!=std::string::npos)?Blob:Contract;invalidate_negative();if(no_compile||std::getenv("ME1_SHADER_NO_COMPILE"))throw;entries.clear();}
    }
    loaded = true;
  }
  static std::string key(const gcn_compile_desc &d) {
    uint32_t size = 0;
    uint64_t hash = 0;
    if (!gcn_find_binary_info(d.read_guest, d.read_ctx, d.code_addr, &size,
                              &hash) ||
        size > 1024 * 1024)
      throw ShaderPackageError("shader package needs bounded GCN identity");
    std::vector<uint8_t> code(size);
    if (!d.read_guest(d.read_ctx, d.code_addr, code.data(), size))
      throw ShaderPackageError("shader package cannot read GCN");
    std::ostringstream s;
    s << uint32_t(d.hw_stage) << ":" << uint32_t(d.sw_stage) << ":"
      << digest(code.data(), size) << ":" << digest(d.profile, sizeof(*d.profile));
    return s.str();
  }
  static std::string primary_key(const std::string& key) {
    std::vector<std::string> fields;std::istringstream in(key);std::string field;
    while(std::getline(in,field,':'))fields.push_back(field);
    if(fields.size()==4)return key;
    if(fields.size()==6)return fields[0]+":"+fields[1]+":"+fields[3]+":"+fields[5];
    throw ShaderPackageError("shader package index identity mismatch");
  }
  gcn_status resolve(const gcn_compile_desc *d, gcn_shader **shader, char *err,size_t len) {
    WorkScope timing(WorkPhase::Shaders);*shader=nullptr;
    Transcript transcript;transcript.source=d->read_guest;transcript.context=d->read_ctx;
    auto request=*d;request.read_guest=Transcript::read;request.read_ctx=&transcript;
    try{init();}catch(const ShaderPackageError& e){remember(*d,initialization_error.empty()?Contract:initialization_reason,"",e.what(),std::move(transcript),false);throw;}
    if(negative_contract!=gcn_shader_cache_id()){invalidate_negative();negative_contract=gcn_shader_cache_id();}
    const bool strict=no_compile||std::getenv("ME1_SHADER_NO_COMPILE");
    const bool packaged=!input.empty()||!output.empty()||strict;
    std::string k,mismatch_identity;
    bool identity_failed=false;
    if(packaged){try{k=key(request);}catch(const ShaderPackageError& e){identity_failed=true;mismatch_identity=e.what();if(strict){remember(*d,IdentityRead,"",e.what(),std::move(transcript),false);throw;}}}
    bool candidate=false,decoded=false,corrupt_blob=false;std::string mismatch;
    for(const auto& e:entries)if(!k.empty()&&primary_key(e.key)==k) {
      candidate=true;gcn_shader* variant=nullptr;
      if(gcn_shader_deserialize(e.blob.data(),e.blob.size(),d->code_addr,&variant,err,len)!=GCN_OK){++blob_rejections;corrupt_blob=true;mismatch=err?err:"invalid blob";continue;}
      decoded=true;
      if(gcn_shader_is_compatible(variant,d->user_data,d->runtime,request.read_guest,request.read_ctx)){*shader=variant;++hits;return GCN_OK;}
      char detail[512]{};gcn_shader_explain_mismatch(variant,d->user_data,d->runtime,request.read_guest,request.read_ctx,detail,sizeof detail);mismatch=detail;gcn_shader_destroy(variant);
    }
    const Reason reason=!initialization_error.empty()?initialization_reason:(identity_failed?IdentityRead:(candidate?(!decoded&&corrupt_blob?Blob:IncompatibleVariant):MissingCode));
    if(!initialization_error.empty())mismatch=initialization_error;
    if(identity_failed&&initialization_error.empty())mismatch=mismatch_identity;
    if(packaged){++misses;++reasons[reason];}
    if(strict){remember(*d,reason,k,mismatch,std::move(transcript),false);throw ShaderPackageError(std::string("shader package missing compatible variant: ")+reason_name(reason)+" "+k);}
    std::vector<uint8_t> fingerprint;bytes(fingerprint,&d->code_addr,8);bytes(fingerprint,d->runtime,sizeof(*d->runtime));bytes(fingerprint,d->user_data,64);bytes(fingerprint,d->profile,sizeof(*d->profile));const std::string identity=k+":"+digest(fingerprint.data(),fingerprint.size());
    for(const auto& negative:negatives)if(negative.identity==identity&&negative.generation==generation&&negative.contract==gcn_shader_cache_id()&&negative.transcript.unchanged(d->read_guest,d->read_ctx)) {
      ++negative_hits;if(err&&len)std::snprintf(err,len,"%s",negative.error.c_str());remember(*d,reason,k,negative.error,std::move(transcript),false);return negative.status;
    }
    ++compiles;const auto rc=gcn_compile(&request,shader,err,len);
    if(rc!=GCN_OK) {
      ++reasons[CompileFailure];if(*shader){gcn_shader_destroy(*shader);*shader=nullptr;}const std::string error=err?err:"";
      if(!transcript.truncated&&transcript.bytes<=4*1024*1024-negative_bytes&&negatives.size()<32){negative_bytes+=transcript.bytes;negatives.push_back({identity,error,gcn_shader_cache_id(),rc,generation,transcript});}
      remember(*d,reason,k,error,std::move(transcript),true);return rc;
    }
    std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> compiled(*shader,gcn_shader_destroy);*shader=nullptr;
    if(packaged&&!k.empty()) {
      void* data=nullptr;size_t size=0;if(gcn_shader_serialize(compiled.get(),&data,&size)!=GCN_OK)throw ShaderPackageError("shader serialization failed");std::unique_ptr<void,decltype(&gcn_free)> hold(data,gcn_free);
      size_t resident=0;for(const auto& e:entries)resident+=e.blob.size()+e.key.size();
      if(entries.size()<4096&&size<=max_bytes-resident){Entry e;e.key=k;e.blob.assign(static_cast<uint8_t*>(data),static_cast<uint8_t*>(data)+size);entries.push_back(std::move(e));++admissions;invalidate_negative();if(!output.empty())save();}
      else {++admission_bypasses;if(!output.empty())throw ShaderPackageError("shader package entry limit");}
    }
    if(packaged)remember(*d,reason,k,mismatch,std::move(transcript),true,compiled.get());
    shader_probe_record(*d,compiled.get());*shader=compiled.release();return rc;
  }
  void inspect(bool verify) {
    init();
    for (const auto &e : entries) {
      if (verify) {
        gcn_shader *s = nullptr;
        char err[512]{};
        if (gcn_shader_deserialize(e.blob.data(), e.blob.size(), 0, &s, err,
                                   sizeof err) != GCN_OK)
          throw ShaderPackageError(err);
        gcn_shader_destroy(s);
      }
      std::cout << e.key << " bytes=" << e.blob.size()
                << " sha256=" << digest(e.blob.data(), e.blob.size()) << "\n";
    }
    std::cout << "package entries=" << entries.size()
              << " destination=" << (destination.empty()?target():destination) << " contract=" << gcn_shader_cache_id() << " verified=" << verify
              << "\n";
  }
  ~ShaderPackage() {
    if (loaded)
      std::fprintf(
          stderr,
          "SHADER_PACKAGE compiles=%llu hits=%llu misses=%llu entries=%zu\n",
          (unsigned long long)compiles, (unsigned long long)hits,
          (unsigned long long)misses, entries.size());
  }
};
ShaderPackage g_shader_package;

#include "shader_probe.h"
#include "shader_request.h"
