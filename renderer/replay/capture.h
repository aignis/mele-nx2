#pragma once
// Shared replay capture parser and guest reader; no GPU work is performed.
constexpr uint32_t kMagic0 = 0x4631454d; // ME1FRAME, little endian
constexpr uint32_t kMagic1 = 0x454d4152;

struct Range {
    uint64_t guest = 0;
    uint64_t size = 0;
    size_t file_offset = 0;
};

struct Submit {
    uint64_t dcb = 0;
    uint64_t dcb_bytes = 0;
    uint64_t ccb = 0;
    uint64_t ccb_bytes = 0;
};

struct Capture {
    // The capture (up to ~3 GB) is NOT loaded into memory: only the header/range table is parsed and
    // guest ranges are read from the file on demand (the Switch heap cannot spare it twice).
    mutable std::ifstream in;
    size_t file_size = 0;
    // Alternative guest source: a flat in-memory image where guest address A is mem[A] (the
    // runtime's `guest + addr`). When set, the file is not used; `ranges` still bounds what is valid.
    const uint8_t* mem = nullptr;
    size_t mem_size = 0;
    uint32_t version = 0;
    std::vector<Submit> submits;
    std::vector<Range> ranges;

    std::vector<uint8_t> rd(size_t off, size_t n) const {
        if (off > file_size || n > file_size - off) throw std::runtime_error("truncated capture read");
        std::vector<uint8_t> out(n);
        if (n == 0) return out;
        in.clear();
        in.seekg(static_cast<std::streamoff>(off));
        if (!in.read(reinterpret_cast<char*>(out.data()), static_cast<std::streamsize>(n)))
            throw std::runtime_error("cannot read capture");
        return out;
    }
    static uint32_t u32(const std::vector<uint8_t>& b, size_t off) {
        if (off + 4 > b.size()) throw std::runtime_error("truncated u32");
        uint32_t v;
        std::memcpy(&v, b.data() + off, sizeof(v));
        return v;
    }
    static uint64_t u64(const std::vector<uint8_t>& b, size_t off) {
        if (off + 8 > b.size()) throw std::runtime_error("truncated u64");
        uint64_t v;
        std::memcpy(&v, b.data() + off, sizeof(v));
        return v;
    }

    // In-memory guest source: `guest_base[A]` is guest address A. The caller keeps the buffer alive.
    Capture(const uint8_t* guest_base, size_t guest_size, std::vector<Submit> submit_list,
            std::vector<Range> range_list)
        : mem(guest_base), mem_size(guest_size), version(1), submits(std::move(submit_list)),
          ranges(std::move(range_list)) {
        if (!mem) throw std::runtime_error("null guest memory");
    }

    explicit Capture(const std::string& path) {
        in.open(path, std::ios::binary | std::ios::ate);
        if (!in) throw std::runtime_error("cannot open capture: " + path);
        const auto n = in.tellg();
        if (n < 0) throw std::runtime_error("cannot stat capture");
        file_size = static_cast<size_t>(n);
        if (file_size < 24) throw std::runtime_error("capture header is truncated");
        const std::vector<uint8_t> head = rd(0, 24);
        if (u32(head, 0) != kMagic0 || u32(head, 4) != kMagic1)
            throw std::runtime_error("not an ME1FRAME capture");
        version = u32(head, 8);
        if (version != 1) throw std::runtime_error("unsupported ME1FRAME version");
        const uint32_t nsub = u32(head, 12);
        const uint32_t nrange = u32(head, 16);
        if (u32(head, 20) != 0) throw std::runtime_error("nonzero reserved header");

        size_t off = 24;
        if (nsub > (file_size - off) / 32) throw std::runtime_error("bad submit count");
        submits.reserve(nsub);
        const std::vector<uint8_t> subs = rd(off, static_cast<size_t>(nsub) * 32);
        for (uint32_t i = 0; i < nsub; ++i) {
            submits.push_back({u64(subs, i * 32), u64(subs, i * 32 + 8),
                               u64(subs, i * 32 + 16), u64(subs, i * 32 + 24)});
        }
        off += static_cast<size_t>(nsub) * 32;
        ranges.reserve(nrange);
        for (uint32_t i = 0; i < nrange; ++i) {
            if (off + 16 > file_size) throw std::runtime_error("truncated range table");
            const std::vector<uint8_t> rh = rd(off, 16);
            const uint64_t guest = u64(rh, 0);
            uint64_t size = u64(rh, 8);
            off += 16;
            if (size > file_size - off) {
                // The semihosting write of a >2 GiB range can be cut short; keep the part that
                // was written (last range only) so the replay still works.
                if (i + 1 != nrange) throw std::runtime_error("truncated range data");
                std::cerr << "warning: last capture range truncated: " << (file_size - off)
                          << " of " << size << " bytes present" << std::endl;
                size = file_size - off;
            }
            ranges.push_back({guest, size, off});
            off += static_cast<size_t>(size);
        }
        if (off != file_size) throw std::runtime_error("trailing capture bytes");
    }

    std::vector<uint8_t> read(uint64_t guest, uint64_t size, Pm4Probe* probe = nullptr) const {
        for (const Range& r : ranges) {
            if (guest >= r.guest && size <= r.size && guest - r.guest <= r.size - size) {
                if (mem) {
                    if (guest > mem_size || size > mem_size - guest)
                        throw std::runtime_error("guest address is outside the memory image");
                    return pm4_allocate(probe, LIFT_PM4_DCB_BYTES, size,
                                    [&] { return std::vector<uint8_t>(mem + guest, mem + guest + size); });
                }
                const size_t off = r.file_offset + static_cast<size_t>(guest - r.guest);
                return rd(off, static_cast<size_t>(size));
            }
        }
        std::ostringstream msg;
        msg << "guest address is outside captured ranges: 0x" << std::hex << guest
            << "+0x" << size;
        throw std::runtime_error(msg.str());
    }

    bool contains(uint64_t guest, uint64_t size) const {
        if (mem) return guest <= mem_size && size <= mem_size - guest;
        for (const Range& r : ranges)
            if (guest >= r.guest && size <= r.size && guest - r.guest <= r.size - size) return true;
        return false;
    }

    std::vector<uint32_t> dwords(uint64_t guest, uint64_t size, Pm4Probe* probe = nullptr) const {
        if ((size & 3) != 0) throw std::runtime_error("PM4 byte size is not dword aligned");
        if (probe) probe->begin_dcb(guest);
        const auto raw = read(guest, size, probe);
        auto out = pm4_allocate(probe, LIFT_PM4_DCB_DWORDS, raw.size(),
                            [&] { return std::vector<uint32_t>(raw.size() / 4); });
        if (!raw.empty()) std::memcpy(out.data(), raw.data(), raw.size());
        return out;
    }
};

inline bool capture_read_guest(void* context, uint64_t address, void* dst, uint64_t size) {
    try {
        if (size > static_cast<uint64_t>(std::numeric_limits<size_t>::max())) return false;
        const Capture& cap = *static_cast<const Capture*>(context);
        const auto bytes = cap.read(address, size);
        std::memcpy(dst, bytes.data(), bytes.size());
        return true;
    } catch (...) {
        return false;
    }
}

