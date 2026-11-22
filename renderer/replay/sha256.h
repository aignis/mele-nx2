// SHA-256 implementation shared by replay and shader-package host/hosrun
// validation.
struct Sha256 {
  uint32_t state[8];
  uint64_t bit_count = 0;
  std::array<uint8_t, 64> block{};
  size_t block_len = 0;

  bool standard_words = false;

  explicit Sha256(bool standard = false) : standard_words(standard) {
    static constexpr uint32_t iv[8] = {0x6a09e667u, 0xbb67ae85u, 0x3c6ef372u,
                                       0xa54ff53au, 0x510e527fu, 0x9b05688cu,
                                       0x1f83d9abu, 0x5be0cd19u};
    std::memcpy(state, iv, sizeof(state));
  }

  static uint32_t rotr(uint32_t x, unsigned n) {
    return (x >> n) | (x << (32 - n));
  }

  void process_block(const uint8_t *p) {
    static constexpr uint32_t k[64] = {
        0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u, 0x3956c25bu,
        0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u, 0xd807aa98u, 0x12835b01u,
        0x243185beu, 0x550c7dc3u, 0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u,
        0xc19bf174u, 0xe49b69c1u, 0xefbe4786u, 0x0fc19dc6u, 0x240ca1ccu,
        0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau, 0x983e5152u,
        0xa831c66du, 0xb00327c8u, 0xbf597fc7u, 0xc6e00bf3u, 0xd5a79147u,
        0x06ca6351u, 0x14292967u, 0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu,
        0x53380d13u, 0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u,
        0xa2bfe8a1u, 0xa81a664bu, 0xc24b8b70u, 0xc76c51a3u, 0xd192e819u,
        0xd6990624u, 0xf40e3585u, 0x106aa070u, 0x19a4c116u, 0x1e376c08u,
        0x2748774cu, 0x34b0bcb5u, 0x391c0cb3u, 0x4ed8aa4au, 0x5b9cca4fu,
        0x682e6ff3u, 0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u,
        0x90befffau, 0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u};
    uint32_t w[64];
    for (int i = 0; i < 16; ++i) {
      uint32_t v;
      std::memcpy(&v, p + i * 4, sizeof(v));
      w[i] = standard_words
                 ? (uint32_t(p[i * 4]) << 24 | uint32_t(p[i * 4 + 1]) << 16 |
                    uint32_t(p[i * 4 + 2]) << 8 | p[i * 4 + 3])
                 : v;
    }
    for (int i = 16; i < 64; ++i) {
      const uint32_t s0 =
          rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3);
      const uint32_t s1 =
          rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10);
      w[i] = w[i - 16] + s0 + w[i - 7] + s1;
    }
    uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
    uint32_t e = state[4], f = state[5], g = state[6], h = state[7];
    for (int i = 0; i < 64; ++i) {
      const uint32_t S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
      const uint32_t ch = (e & f) ^ ((~e) & g);
      const uint32_t t1 = h + S1 + ch + k[i] + w[i];
      const uint32_t S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
      const uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
      const uint32_t t2 = S0 + maj;
      h = g;
      g = f;
      f = e;
      e = d + t1;
      d = c;
      c = b;
      b = a;
      a = t1 + t2;
    }
    state[0] += a;
    state[1] += b;
    state[2] += c;
    state[3] += d;
    state[4] += e;
    state[5] += f;
    state[6] += g;
    state[7] += h;
  }

  void update(const void *data, size_t len) {
    WorkScope profile(WorkPhase::Hash);
    const uint8_t *p = static_cast<const uint8_t *>(data);
    bit_count += static_cast<uint64_t>(len) * 8;
    while (len != 0) {
      const size_t take = std::min(len, block.size() - block_len);
      std::memcpy(block.data() + block_len, p, take);
      block_len += take;
      p += take;
      len -= take;
      if (block_len == block.size()) {
        process_block(block.data());
        block_len = 0;
      }
    }
  }

  void finish() {
    const uint64_t bits = bit_count;
    static const uint8_t zero[64] = {};
    const std::array<uint8_t, 1> one{0x80};
    update(one.data(),
           1); // bit_count is not used past here; `bits` is the true length
    if (block_len > 56)
      update(zero, 64 - block_len);
    if (block_len < 56)
      update(zero, 56 - block_len);
    std::array<uint8_t, 8> lenbytes{};
    for (int i = 0; i < 8; ++i)
      lenbytes[i] = static_cast<uint8_t>(bits >> (56 - 8 * i));
    update(lenbytes.data(), lenbytes.size());
  }

  void finish_hex(char *out) {
    finish();
    static constexpr char hex[] = "0123456789abcdef";
    for (uint32_t word : state)
      for (int shift = 28; shift >= 0; shift -= 4)
        *out++ = hex[(word >> shift) & 15];
    *out = 0;
  }

  std::string hexdigest() {
    finish();
    std::ostringstream os;
    os << std::hex << std::setfill('0');
    for (int i = 0; i < 8; ++i)
      os << std::setw(8) << state[i];
    return os.str();
  }
};
