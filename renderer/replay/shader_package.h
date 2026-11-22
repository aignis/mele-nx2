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
    if(memcmp(magic,"ME1SPK02",8)&&!legacy)throw ShaderPackageError("shader package format mismatch");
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
    entries = std::move(pending);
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
    f.write("ME1SPK02", 8);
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
#if defined(__SWITCH__)
    std::ifstream strict_file("sdmc:/me1/f22/shaders.strict");
    if(strict_file)no_compile=true;
    if (input.empty()) {
      std::ifstream f("sdmc:/me1/shaders.me1spk");
      if (f || no_compile)
        input = "sdmc:/me1/shaders.me1spk";
    }
#endif
    if (!input.empty())
      load(input);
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
    s << uint32_t(d.hw_stage) << ":" << uint32_t(d.sw_stage) << ":" << std::hex
      << d.code_addr << ":" << digest(code.data(), size) << ":"
      << digest(d.runtime, sizeof(*d.runtime)) << ":"
      << digest(d.profile, sizeof(*d.profile));
    return s.str();
  }
  gcn_status resolve(const gcn_compile_desc *d, gcn_shader **shader, char *err,
                     size_t len) {
    init();
    // Preserve the normal translator path when package support is not
    // requested.
    if (input.empty() && output.empty() &&
        !(no_compile || std::getenv("ME1_SHADER_NO_COMPILE"))) {
      ++compiles;
      return gcn_compile(d, shader, err, len);
    }
    const auto k = key(*d);
    for (const auto &e : entries)
      if (e.key == k) {
        if (gcn_shader_deserialize(e.blob.data(), e.blob.size(), d->code_addr,
                                   shader, err, len) != GCN_OK)
          throw ShaderPackageError(std::string("shader blob rejected: ") + err);
        if (gcn_shader_is_compatible(*shader, d->user_data, d->runtime,
                                     d->read_guest, d->read_ctx)) {
          ++hits;
          return GCN_OK;
        }
        gcn_shader_destroy(*shader);
        *shader = nullptr;
      }
    ++misses;
    if ((no_compile || std::getenv("ME1_SHADER_NO_COMPILE")))
      throw ShaderPackageError("shader package missing compatible variant: " +
                               k);
    ++compiles;
    auto rc = gcn_compile(d, shader, err, len);
    if (rc != GCN_OK)
      return rc;
    std::unique_ptr<gcn_shader, decltype(&gcn_shader_destroy)> compiled(
        *shader, gcn_shader_destroy);
    if (!output.empty()) {
      if (entries.size() >= 4096)
        throw ShaderPackageError("shader package entry limit");
      void *p = nullptr;
      size_t n = 0;
      if (gcn_shader_serialize(*shader, &p, &n) != GCN_OK)
        throw ShaderPackageError("shader serialization failed");
      std::unique_ptr<void, decltype(&gcn_free)> hold(p, gcn_free);
      Entry e;
      e.key = k;
      e.blob.assign(static_cast<uint8_t *>(p), static_cast<uint8_t *>(p) + n);
      entries.push_back(std::move(e));
      save();
    }
    shader_probe_record(*d, *shader);
    compiled.release();
    return rc;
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
