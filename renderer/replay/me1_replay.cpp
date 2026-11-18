// Offline ME1 PM4 replay and shader/Vulkan smoke renderer.
//
// It consumes the raw ME1FRAME snapshot written by
// runtime/bare/gnm/gnm_driver.c, resolves guest addresses into its captured
// ranges, walks the DCB, reuses shadPS4's GCN recompiler, and submits the
// translated first draw to a headless Vulkan framebuffer.

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <memory>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#if defined(_WIN32)
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

#include <gcn_recompiler.h>
#include <vulkan/vulkan.h>

namespace {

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
    std::vector<uint8_t> bytes;
    uint32_t version = 0;
    std::vector<Submit> submits;
    std::vector<Range> ranges;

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

    explicit Capture(const std::string& path) {
        std::ifstream in(path, std::ios::binary | std::ios::ate);
        if (!in) throw std::runtime_error("cannot open capture: " + path);
        const auto n = in.tellg();
        if (n < 0) throw std::runtime_error("cannot stat capture");
        bytes.resize(static_cast<size_t>(n));
        in.seekg(0);
        if (!bytes.empty() && !in.read(reinterpret_cast<char*>(bytes.data()), n))
            throw std::runtime_error("cannot read capture");
        if (bytes.size() < 24) throw std::runtime_error("capture header is truncated");
        if (u32(bytes, 0) != kMagic0 || u32(bytes, 4) != kMagic1)
            throw std::runtime_error("not an ME1FRAME capture");
        version = u32(bytes, 8);
        if (version != 1) throw std::runtime_error("unsupported ME1FRAME version");
        const uint32_t nsub = u32(bytes, 12);
        const uint32_t nrange = u32(bytes, 16);
        if (u32(bytes, 20) != 0) throw std::runtime_error("nonzero reserved header");

        size_t off = 24;
        if (nsub > (bytes.size() - off) / 32) throw std::runtime_error("bad submit count");
        submits.reserve(nsub);
        for (uint32_t i = 0; i < nsub; ++i) {
            submits.push_back({u64(bytes, off), u64(bytes, off + 8),
                               u64(bytes, off + 16), u64(bytes, off + 24)});
            off += 32;
        }
        ranges.reserve(nrange);
        for (uint32_t i = 0; i < nrange; ++i) {
            if (off + 16 > bytes.size()) throw std::runtime_error("truncated range table");
            const uint64_t guest = u64(bytes, off);
            const uint64_t size = u64(bytes, off + 8);
            off += 16;
            if (size > bytes.size() - off) throw std::runtime_error("truncated range data");
            ranges.push_back({guest, size, off});
            off += static_cast<size_t>(size);
        }
        if (off != bytes.size()) throw std::runtime_error("trailing capture bytes");
    }

    std::vector<uint8_t> read(uint64_t guest, uint64_t size) const {
        for (const Range& r : ranges) {
            if (guest >= r.guest && size <= r.size && guest - r.guest <= r.size - size) {
                const size_t off = r.file_offset + static_cast<size_t>(guest - r.guest);
                return std::vector<uint8_t>(bytes.begin() + off,
                                            bytes.begin() + off + static_cast<size_t>(size));
            }
        }
        std::ostringstream msg;
        msg << "guest address is outside captured ranges: 0x" << std::hex << guest
            << "+0x" << size;
        throw std::runtime_error(msg.str());
    }

    std::vector<uint32_t> dwords(uint64_t guest, uint64_t size) const {
        if ((size & 3) != 0) throw std::runtime_error("PM4 byte size is not dword aligned");
        const auto raw = read(guest, size);
        std::vector<uint32_t> out(raw.size() / 4);
        if (!raw.empty()) std::memcpy(out.data(), raw.data(), raw.size());
        return out;
    }
};

// Optional post-submit VRAM source. A ME1FRAME snapshot contains guest ranges,
// but GPU-written render targets may be exported separately after the submit.
struct VramRegion {
    uint64_t base_addr = 0;
    std::vector<uint8_t> bytes;

    const uint8_t* at(uint64_t guest_addr, size_t size) const {
        if (guest_addr < base_addr || guest_addr - base_addr > bytes.size() ||
            size > bytes.size() - static_cast<size_t>(guest_addr - base_addr)) {
            throw std::runtime_error("VRAM address is outside loaded region");
        }
        return bytes.data() + static_cast<size_t>(guest_addr - base_addr);
    }
};

VramRegion load_vram_region(const char* path, uint64_t base_addr, size_t size) {
    if (!path || !*path) throw std::runtime_error("VRAM dump path is empty");
    std::ifstream in(path, std::ios::binary | std::ios::ate);
    if (!in) throw std::runtime_error(std::string("cannot open VRAM dump: ") + path);
    const std::streamoff file_size = in.tellg();
    if (file_size < 0 || static_cast<uint64_t>(file_size) < size) {
        throw std::runtime_error(std::string("VRAM dump is shorter than requested: ") + path);
    }
    VramRegion region;
    region.base_addr = base_addr;
    region.bytes.resize(size);
    in.seekg(0, std::ios::beg);
    if (size != 0 && !in.read(reinterpret_cast<char*>(region.bytes.data()),
                               static_cast<std::streamsize>(size))) {
        throw std::runtime_error(std::string("cannot read VRAM dump: ") + path);
    }
    return region;
}

const uint8_t* decode_gcn_image(const uint32_t* t_sharp, const VramRegion& vram,
                                uint32_t x, uint32_t y) {
    gcn_image_desc image{};
    gcn_decode_image(t_sharp, &image);
    if (!image.valid || x >= image.width || y >= image.height || image.pitch < image.width)
        throw std::runtime_error("invalid GCN image or coordinates");
    const uint32_t tile = image.tiling_index;
    uint64_t offset = 0;
    if (tile == 8 || tile == 31) {
        offset = (static_cast<uint64_t>(y) * image.pitch + x) * 4;
    } else if (tile == 5 || tile == 9 || tile == 13) {
        if (image.pitch % 8) throw std::runtime_error("unaligned micro-tile pitch");
        const uint32_t x0 = x & 1, x1 = (x >> 1) & 1, x2 = (x >> 2) & 1;
        const uint32_t y0 = y & 1, y1 = (y >> 1) & 1, y2 = (y >> 2) & 1;
        // shadPS4 tiling.comp: display and thin/depth use different swizzles.
        const uint32_t pixel = tile == 9
            ? x0 | (x1 << 1) | (y0 << 2) | (x2 << 3) | (y1 << 4) | (y2 << 5)
            : x0 | (y0 << 1) | (x1 << 2) | (y1 << 3) | (x2 << 4) | (y2 << 5);
        offset = ((static_cast<uint64_t>(y / 8) * (image.pitch / 8) + x / 8) * 64 + pixel) * 4;
    } else {
        // TODO: implement shadPS4-compatible macro de-tiling for tile 14
        // (Thin2DThin); determine the GPU pipe/bank and macro-tile parameters
        // for the captured surface before attempting to decode real pixels.
        throw std::runtime_error("unsupported GCN tile mode " + std::to_string(tile));
    }
    return vram.at(image.base_address + offset, 4);
}

float decode_ufloat(uint32_t value, unsigned mantissa_bits) {
    const uint32_t mantissa = value & ((1u << mantissa_bits) - 1);
    const uint32_t exponent = value >> mantissa_bits;
    if (exponent == 31) return mantissa ? std::numeric_limits<float>::quiet_NaN()
                                      : std::numeric_limits<float>::infinity();
    if (exponent == 0) return std::ldexp(static_cast<float>(mantissa), -14 - static_cast<int>(mantissa_bits));
    return std::ldexp(1.0f + static_cast<float>(mantissa) / (1u << mantissa_bits),
                      static_cast<int>(exponent) - 15);
}

#if defined(_WIN32)
LRESULT CALLBACK replay_window_proc(HWND hwnd, UINT message, WPARAM wparam, LPARAM lparam) {
    switch (message) {
    case WM_KEYDOWN:
        if (wparam == VK_ESCAPE) {
            DestroyWindow(hwnd);
            return 0;
        }
        break;
    case WM_CLOSE:
        DestroyWindow(hwnd);
        return 0;
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    case WM_ERASEBKGND:
        return 1;
    case WM_PAINT: {
        PAINTSTRUCT paint{};
        BeginPaint(hwnd, &paint);
        EndPaint(hwnd, &paint);
        return 0;
    }
    default:
        break;
    }
    return DefWindowProcW(hwnd, message, wparam, lparam);
}

struct ReplayWin32Window {
    HWND hwnd = nullptr;
    BITMAPINFO bitmap_info{};
};

ReplayWin32Window create_replay_window(uint32_t width, uint32_t height) {
    static constexpr wchar_t kClassName[] = L"ME1ReplayFrameWindow";
    HINSTANCE instance = GetModuleHandleW(nullptr);
    WNDCLASSW window_class{};
    window_class.hInstance = instance;
    window_class.lpfnWndProc = replay_window_proc;
    window_class.lpszClassName = kClassName;
    window_class.hCursor = LoadCursorW(nullptr, MAKEINTRESOURCEW(32512));
    if (!RegisterClassW(&window_class) && GetLastError() != ERROR_CLASS_ALREADY_EXISTS)
        throw std::runtime_error("RegisterClassW failed");

    RECT outer{0, 0, static_cast<LONG>(width), static_cast<LONG>(height)};
    if (!AdjustWindowRect(&outer, WS_OVERLAPPEDWINDOW, FALSE))
        throw std::runtime_error("AdjustWindowRect failed");
    HWND window = CreateWindowExW(0, kClassName, L"Mass Effect 1 — ME1FRAME replay",
                                  WS_OVERLAPPEDWINDOW, CW_USEDEFAULT, CW_USEDEFAULT,
                                  outer.right - outer.left, outer.bottom - outer.top,
                                  nullptr, nullptr, instance, nullptr);
    if (!window) throw std::runtime_error("CreateWindowExW failed");
    ReplayWin32Window result;
    result.hwnd = window;
    result.bitmap_info.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    result.bitmap_info.bmiHeader.biWidth = static_cast<LONG>(width);
    result.bitmap_info.bmiHeader.biHeight = -static_cast<LONG>(height);
    result.bitmap_info.bmiHeader.biPlanes = 1;
    result.bitmap_info.bmiHeader.biBitCount = 32;
    result.bitmap_info.bmiHeader.biCompression = BI_RGB;
    ShowWindow(window, SW_SHOW);
    UpdateWindow(window);
    return result;
}

bool pump_replay_window(HWND window) {
    MSG message{};
    while (PeekMessageW(&message, nullptr, 0, 0, PM_REMOVE)) {
        if (message.message == WM_QUIT) return false;
        TranslateMessage(&message);
        DispatchMessageW(&message);
    }
    return IsWindow(window) != FALSE;
}

void paint_replay_window(HWND window, const BITMAPINFO& bitmap_info,
                         const std::vector<uint8_t>& bgra, uint32_t width, uint32_t height) {
    HDC dc = GetDC(window);
    if (!dc) return;
    RECT client{};
    GetClientRect(window, &client);
    StretchDIBits(dc, 0, 0, client.right - client.left, client.bottom - client.top,
                  0, 0, static_cast<int>(width), static_cast<int>(height),
                  bgra.data(), &bitmap_info, DIB_RGB_COLORS, SRCCOPY);
    ReleaseDC(window, dc);
}

void rgba_to_bgra(const uint8_t* rgba, std::vector<uint8_t>& bgra) {
    const size_t pixels = bgra.size() / 4;
    for (size_t i = 0; i < pixels; ++i) {
        bgra[i * 4 + 0] = rgba[i * 4 + 2];
        bgra[i * 4 + 1] = rgba[i * 4 + 1];
        bgra[i * 4 + 2] = rgba[i * 4 + 0];
        bgra[i * 4 + 3] = 0xff;
    }
}

void show_frame_window(const uint8_t* rgba, uint32_t width, uint32_t height) {
    if (!rgba || width == 0 || height == 0)
        throw std::runtime_error("cannot show an empty framebuffer");
    const ReplayWin32Window frame_window = create_replay_window(width, height);

    std::vector<uint8_t> bgra(static_cast<size_t>(width) * height * 4);
    rgba_to_bgra(rgba, bgra);

    std::cout << "  Win32 framebuffer window open (ESC or close to exit)\n";
    bool running = true;
    while (running) {
        running = pump_replay_window(frame_window.hwnd);
        if (!running) break;
        paint_replay_window(frame_window.hwnd, frame_window.bitmap_info, bgra, width, height);
        Sleep(16);
    }
    if (IsWindow(frame_window.hwnd)) DestroyWindow(frame_window.hwnd);
}

void show_live_window_old(const char* path, uint32_t width, uint32_t height) {
    const size_t frame_bytes = static_cast<size_t>(width) * height * 4;
    const ReplayWin32Window frame_window = create_replay_window(width, height);
    std::vector<uint8_t> rgba(frame_bytes, 0);
    std::vector<uint8_t> bgra(frame_bytes, 0);
    uint8_t sequence = 0xff;
    std::cout << "  Win32 live framebuffer window open (ESC or close to exit)\n";
    bool running = true;
    while (running) {
        running = pump_replay_window(frame_window.hwnd);
        if (!running) break;
        std::ifstream in(path, std::ios::binary | std::ios::ate);
        if (in) {
            const std::streamoff file_size = in.tellg();
            if (file_size == static_cast<std::streamoff>(frame_bytes + 1)) {
                in.seekg(0, std::ios::beg);
                uint8_t next_sequence = 0;
                if (in.read(reinterpret_cast<char*>(&next_sequence), 1) &&
                    in.read(reinterpret_cast<char*>(rgba.data()),
                            static_cast<std::streamsize>(frame_bytes)) &&
                    next_sequence != sequence) {
                    sequence = next_sequence;
                    rgba_to_bgra(rgba.data(), bgra);
                }
            }
        }
        paint_replay_window(frame_window.hwnd, frame_window.bitmap_info, bgra, width, height);
        Sleep(16);
    }
    if (IsWindow(frame_window.hwnd)) DestroyWindow(frame_window.hwnd);
}
#else
void show_frame_window(const uint8_t*, uint32_t, uint32_t) {
    throw std::runtime_error("window mode requires Win32; use --headless on this host");
}
void show_live_window(const char*, uint32_t, uint32_t) {
    throw std::runtime_error("live window mode requires Win32 on this host");
}
#endif

struct Stats {
    uint64_t packets = 0;
    uint64_t type2 = 0;
    uint64_t type3 = 0;
    uint64_t nop = 0;
    uint64_t register_packets = 0;
    uint64_t config_registers = 0;
    uint64_t context_registers = 0;
    uint64_t shader_registers = 0;
    uint64_t uconfig_registers = 0;
    uint64_t dma = 0;
    uint64_t index_type = 0;
    uint64_t num_instances = 0;
    uint64_t draw_index_auto = 0;
    uint64_t draw_index_2 = 0;
    uint64_t dispatch_direct = 0;
    uint64_t dispatch_indirect = 0;
    uint64_t events = 0;
    uint64_t waits = 0;
    uint64_t acquire = 0;
    uint64_t indirect = 0;
    uint64_t unknown = 0;
    std::map<uint32_t, uint64_t> opcodes;
    std::set<uint64_t> vs_shaders;
    std::set<uint64_t> ps_shaders;
    std::set<uint64_t> cs_shaders;
    std::set<uint64_t> color_targets;
};

constexpr size_t kRegisterWords = 0xd000;

struct DrawSnapshot {
    std::array<uint32_t, kRegisterWords> regs{};
    uint32_t opcode = 0;
    uint32_t vertex_count = 4;
};

struct ReplayState {
    std::array<uint32_t, kRegisterWords> regs{};
    std::vector<DrawSnapshot> draws;
};

const char* opcode_name(uint32_t op) {
    switch (op) {
    case 0x10: return "NOP";
    case 0x15: return "DISPATCH_DIRECT";
    case 0x16: return "DISPATCH_INDIRECT";
    case 0x27: return "DRAW_INDEX_2";
    case 0x2d: return "DRAW_INDEX_AUTO";
    case 0x2a: return "INDEX_TYPE";
    case 0x2f: return "NUM_INSTANCES";
    case 0x37: return "WRITE_DATA";
    case 0x3c: return "WAIT_REG_MEM";
    case 0x3f: return "INDIRECT_BUFFER";
    case 0x46: return "EVENT_WRITE";
    case 0x47: return "EVENT_WRITE_EOP";
    case 0x48: return "EVENT_WRITE_EOS";
    case 0x49: return "RELEASE_MEM";
    case 0x50: return "DMA_DATA";
    case 0x58: return "ACQUIRE_MEM";
    case 0x68: return "SET_CONFIG_REG";
    case 0x69: return "SET_CONTEXT_REG";
    case 0x76: return "SET_SH_REG";
    case 0x79: return "SET_UCONFIG_REG";
    default: return nullptr;
    }
}

void add_shader(std::set<uint64_t>& set, const std::vector<uint32_t>& body) {
    if (body.size() >= 2) set.insert(static_cast<uint64_t>(body[1]) << 8);
}

void process_registers(uint32_t op, const std::vector<uint32_t>& body, Stats& s,
                       ReplayState& state) {
    if (body.empty()) return;
    ++s.register_packets;
    const uint32_t reg = body[0] & 0xffff;
    const uint64_t values = body.size() - 1;
    uint32_t base = 0;
    switch (op) {
    case 0x68: s.config_registers += values; base = 0x2000; break;
    case 0x69:
        s.context_registers += values;
        base = 0xa000;
        // CB_COLOR0_BASE in the PM4 context-register space.
        if (reg == 0x318 && body.size() >= 2)
            s.color_targets.insert(static_cast<uint64_t>(body[1]) << 8);
        break;
    case 0x76:
        s.shader_registers += values;
        base = 0x2c00;
        // SPI_SHADER_PGM_LO_VS/PS and COMPUTE_PGM_LO offsets in SH space.
        // COMPUTE_PGM_LO is SH offset 0x20c; 0x208 is COMPUTE_NUM_THREAD_Y.
        if (reg == 0x48) add_shader(s.vs_shaders, body);
        else if (reg == 0x08) add_shader(s.ps_shaders, body);
        else if (reg == 0x20c) add_shader(s.cs_shaders, body);
        break;
    case 0x79: s.uconfig_registers += values; base = 0xc000; break;
    default: break;
    }
    if (base != 0) {
        for (size_t i = 1; i < body.size(); ++i) {
            const uint32_t index = base + reg + static_cast<uint32_t>(i - 1);
            if (index < state.regs.size()) state.regs[index] = body[i];
        }
    }
}

void process_dcb(const std::vector<uint32_t>& words, Stats& s, ReplayState& state) {
    size_t i = 0;
    while (i < words.size()) {
        const size_t packet_offset = i;
        const uint32_t h = words[i];
        const uint32_t type = h >> 30;
        if (type == 2) {
            ++s.type2;
            ++s.packets;
            ++i;
            continue;
        }
        if (type != 3) {
            std::ostringstream msg;
            msg << "invalid PM4 packet type " << type << " at dword " << packet_offset;
            throw std::runtime_error(msg.str());
        }
        const uint32_t op = (h >> 8) & 0xff;
        const size_t body_count = ((h >> 16) & 0x3fff) + 1;
        if (body_count > words.size() - i - 1) {
            std::ostringstream msg;
            msg << "truncated PM4 opcode 0x" << std::hex << op
                << " at dword " << std::dec << packet_offset;
            throw std::runtime_error(msg.str());
        }
        const std::vector<uint32_t> body(words.begin() + i + 1,
                                         words.begin() + i + 1 + body_count);
        ++s.packets;
        ++s.type3;
        ++s.opcodes[op];
        switch (op) {
        case 0x10: ++s.nop; break;
        case 0x15: ++s.dispatch_direct; break;
        case 0x16: ++s.dispatch_indirect; break;
        case 0x27: ++s.draw_index_2; break;
        case 0x2d: ++s.draw_index_auto; break;
        case 0x2a: ++s.index_type; break;
        case 0x2f: ++s.num_instances; break;
        case 0x37: ++s.events; break; // counted as a recognized memory write
        case 0x3c: ++s.waits; break;
        case 0x3f: ++s.indirect; break;
        case 0x46: case 0x47: case 0x48: case 0x49: ++s.events; break;
        case 0x50: ++s.dma; break;
        case 0x58: ++s.acquire; break;
        case 0x68: case 0x69: case 0x76: case 0x79:
            process_registers(op, body, s, state);
            break;
        default: ++s.unknown; break;
        }
        if ((op == 0x2d || op == 0x27) && state.draws.size() < 2) {
            DrawSnapshot snapshot;
            snapshot.regs = state.regs;
            snapshot.opcode = op;
            if (op == 0x2d && !body.empty()) {
                snapshot.vertex_count = body[0];
            } else if (op == 0x27 && body.size() >= 4) {
                snapshot.vertex_count = body[3];
            }
            if (snapshot.vertex_count == 0) snapshot.vertex_count = 4;
            state.draws.push_back(std::move(snapshot));
        }
        i += body_count + 1;
    }
}

void print_set(const char* label, const std::set<uint64_t>& values) {
    std::cout << label << "=" << values.size();
    for (uint64_t value : values) std::cout << " 0x" << std::hex << value;
    std::cout << std::dec << "\n";
}

void print_summary(const Capture& cap, const Stats& s) {
    std::cout << "me1_replay: ME1FRAME v" << cap.version
              << " submits=" << cap.submits.size()
              << " ranges=" << cap.ranges.size() << "\n";
    for (const Range& r : cap.ranges)
        std::cout << "  range guest=0x" << std::hex << r.guest
                  << " size=0x" << r.size << std::dec << "\n";
    std::cout << "  packets=" << s.packets << " type3=" << s.type3
              << " type2=" << s.type2 << " unknown=" << s.unknown << "\n";
    std::cout << "  registers: packets=" << s.register_packets
              << " config=" << s.config_registers
              << " context=" << s.context_registers
              << " shader=" << s.shader_registers
              << " uconfig=" << s.uconfig_registers << "\n";
    std::cout << "  draws: DRAW_INDEX_AUTO=" << s.draw_index_auto
              << " DRAW_INDEX_2=" << s.draw_index_2
              << " INDEX_TYPE=" << s.index_type
              << " NUM_INSTANCES=" << s.num_instances << "\n";
    std::cout << "  dispatch: DIRECT=" << s.dispatch_direct
              << " INDIRECT=" << s.dispatch_indirect << "\n";
    std::cout << "  memory: DMA=" << s.dma << " events=" << s.events
              << " waits=" << s.waits << " acquire=" << s.acquire
              << " indirect_buffers=" << s.indirect << "\n";
    print_set("  shaders.vs", s.vs_shaders);
    print_set("  shaders.ps", s.ps_shaders);
    print_set("  shaders.cs", s.cs_shaders);
    print_set("  color_targets", s.color_targets);
    std::cout << "  opcodes:";
    for (const auto& [op, count] : s.opcodes) {
        const char* name = opcode_name(op);
        std::cout << " " << (name ? name : "OP_" + std::to_string(op)) << "=" << count;
    }
    std::cout << "\n";
}

struct TranslatedShader {
    std::vector<uint32_t> spirv;
    uint64_t code_addr = 0;
    uint32_t user_data[16]{};
    std::vector<uint32_t> flatbuf;
    std::vector<gcn_image_desc> images;
    std::vector<gcn_buffer_desc> buffers;
    std::vector<gcn_sampler_desc> samplers;
};

bool capture_read_guest(void* context, uint64_t address, void* dst, uint64_t size) {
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

TranslatedShader translate_stage(const Capture& cap, const DrawSnapshot& snapshot,
                                 gcn_hw_stage hw_stage, gcn_sw_stage sw_stage,
                                 const std::string& label, const std::string& output_path) {
    gcn_profile profile{};
    gcn_runtime_info runtime{};
    TranslatedShader result;
    char error[2048]{};
    gcn_shader* shader = nullptr;
    gcn_profile_default_metal(&profile);
    profile.supports_fragment_shader_barycentric = true;
    if (!gcn_runtime_info_from_regs(snapshot.regs.data(), snapshot.regs.size(), hw_stage,
                                    sw_stage, &profile, &runtime) ||
        !gcn_stage_from_regs(snapshot.regs.data(), snapshot.regs.size(), hw_stage,
                             &result.code_addr, result.user_data)) {
        throw std::runtime_error(label + ": cannot derive GCN runtime state");
    }
    gcn_compile_desc desc{};
    desc.hw_stage = hw_stage;
    desc.sw_stage = sw_stage;
    desc.code_addr = result.code_addr;
    desc.runtime = &runtime;
    desc.profile = &profile;
    desc.read_guest = capture_read_guest;
    desc.read_ctx = const_cast<Capture*>(&cap);
    desc.flags = GCN_COMPILE_ALLOW_NO_FOOTER;
    std::memcpy(desc.user_data, result.user_data, sizeof(result.user_data));
    if (gcn_compile(&desc, &shader, error, sizeof(error)) != GCN_OK) {
        throw std::runtime_error(label + ": GCN compilation failed: " + std::string(error));
    }
    size_t words = 0;
    const uint32_t* module = gcn_shader_spirv(shader, &words);
    if (!module || words == 0) {
        gcn_shader_destroy(shader);
        throw std::runtime_error(label + ": compiler returned an empty SPIR-V module");
    }
    result.spirv.assign(module, module + words);
    gcn_shader_info shader_info{};
    gcn_shader_get_info(shader, &shader_info);
    if (shader_info.flatbuf_size_dw >= 16 && shader_info.flatbuf_size_dw <= 65536) {
        result.flatbuf.resize(shader_info.flatbuf_size_dw);
        const bool flatbuf_ok = gcn_shader_build_flatbuf(
            shader, result.user_data, capture_read_guest, const_cast<Capture*>(&cap),
            result.flatbuf.data(), result.flatbuf.size());
        std::cout << "  " << label << ": resources buffers=" << shader_info.num_buffers
                  << " images=" << shader_info.num_images
                  << " samplers=" << shader_info.num_samplers
                  << " flatbuf_dw=" << shader_info.flatbuf_size_dw
                  << " flatbuf=" << (flatbuf_ok ? "ok" : "partial") << "\n";
        result.images.resize(shader_info.num_images);
        for (uint32_t i = 0; i < shader_info.num_images; ++i) {
            uint32_t sharp[8]{};
            gcn_image_desc decoded{};
            const bool fetched = gcn_shader_fetch_image_sharp(
                shader, i, result.flatbuf.data(), sharp);
            if (fetched) gcn_decode_image(sharp, &decoded);
            result.images[i] = decoded;
            std::cout << "    image[" << i << "]: fetched=" << (fetched ? "yes" : "no")
                      << " base=0x" << std::hex << decoded.base_address << std::dec
                      << " " << decoded.width << "x" << decoded.height
                      << " pitch=" << decoded.pitch
                      << " format=" << static_cast<unsigned>(decoded.data_format)
                      << " type=" << decoded.type << " valid=" << decoded.valid << "\n";
            if (fetched && label == "PS[1]" && i == 0 && decoded.base_address == 0xb520000) {
                const char* dump = "out/gnm/frame20-target/guest_0xb520000_0x7ef000.bin";
                std::ifstream exists(dump, std::ios::binary);
                if (exists) {
                    const auto vram = load_vram_region(dump, decoded.base_address, 0x7ef000);
                    std::cout << "    T# base=0x" << std::hex << decoded.base_address << std::dec
                              << " tile=" << static_cast<unsigned>(decoded.tiling_index)
                              << " pitch=" << decoded.pitch << "\n";
                    try {
                    for (uint32_t x = 0; x < 16; ++x) {
                        uint32_t packed = 0;
                        std::memcpy(&packed, decode_gcn_image(sharp, vram, x, 0), sizeof(packed));
                        std::cout << "decoded px[" << x << "] = ("
                                  << decode_ufloat(packed & 0x7ff, 6) << ", "
                                  << decode_ufloat((packed >> 11) & 0x7ff, 6) << ", "
                                  << decode_ufloat((packed >> 22) & 0x3ff, 5) << ")\n";
                    }
                    } catch (const std::exception& e) {
                        std::cerr << "    VRAM decode unavailable: " << e.what() << "\n";
                    }
                }
            }
        }
        result.buffers.resize(shader_info.num_buffers);
        for (uint32_t i = 0; i < shader_info.num_buffers; ++i) {
            uint32_t sharp[4]{};
            gcn_buffer_desc decoded{};
            const bool fetched = gcn_shader_fetch_buffer_sharp(
                shader, i, result.flatbuf.data(), result.code_addr, sharp);
            if (fetched) gcn_decode_buffer(sharp, &decoded);
            result.buffers[i] = decoded;
            std::cout << "    buffer[" << i << "]: fetched=" << (fetched ? "yes" : "no")
                      << " base=0x" << std::hex << decoded.base_address << std::dec
                      << " bytes=" << decoded.size_bytes << " stride=" << decoded.stride
                      << " format=" << static_cast<unsigned>(decoded.data_format)
                      << " valid=" << decoded.valid << "\n";
        }
        result.samplers.resize(shader_info.num_samplers);
        for (uint32_t i = 0; i < shader_info.num_samplers; ++i) {
            uint32_t sharp[4]{};
            gcn_sampler_desc decoded{};
            const bool fetched = gcn_shader_fetch_sampler_sharp(
                shader, i, result.flatbuf.data(), sharp);
            if (fetched) gcn_decode_sampler(sharp, &decoded);
            result.samplers[i] = decoded;
            std::cout << "    sampler[" << i << "]: fetched=" << (fetched ? "yes" : "no")
                      << " filter=" << static_cast<unsigned>(decoded.filter_mode)
                      << " clamp=" << static_cast<unsigned>(decoded.clamp_x) << ","
                      << static_cast<unsigned>(decoded.clamp_y) << ","
                      << static_cast<unsigned>(decoded.clamp_z) << "\n";
        }
    }
    gcn_shader_destroy(shader);
    std::ofstream out(output_path, std::ios::binary);
    if (!out || !out.write(reinterpret_cast<const char*>(result.spirv.data()),
                           static_cast<std::streamsize>(result.spirv.size() * sizeof(uint32_t)))) {
        throw std::runtime_error(label + ": cannot write " + output_path);
    }
    std::cout << "  " << label << ": code=0x" << std::hex << result.code_addr << std::dec
              << " SPIR-V words=" << result.spirv.size() << " -> " << output_path << "\n";
    return result;
}

void vk_check(VkResult result, const char* operation) {
    if (result != VK_SUCCESS) {
        throw std::runtime_error(std::string(operation) + " failed with VkResult=" +
                                 std::to_string(static_cast<int>(result)));
    }
}

uint32_t find_memory_type(VkPhysicalDevice physical, uint32_t bits, VkMemoryPropertyFlags wanted) {
    VkPhysicalDeviceMemoryProperties props{};
    vkGetPhysicalDeviceMemoryProperties(physical, &props);
    for (uint32_t i = 0; i < props.memoryTypeCount; ++i) {
        if ((bits & (1u << i)) && (props.memoryTypes[i].propertyFlags & wanted) == wanted)
            return i;
    }
    throw std::runtime_error("no compatible Vulkan memory type");
}

struct VkBufferResource {
    VkBuffer buffer = VK_NULL_HANDLE;
    VkDeviceMemory memory = VK_NULL_HANDLE;
};

struct VkImageResource {
    VkImage image = VK_NULL_HANDLE;
    VkDeviceMemory memory = VK_NULL_HANDLE;
    VkImageView view = VK_NULL_HANDLE;
};

VkBufferResource make_buffer(VkDevice device, VkPhysicalDevice physical, VkDeviceSize size,
                             VkBufferUsageFlags usage, VkMemoryPropertyFlags properties) {
    VkBufferResource out;
    VkBufferCreateInfo info{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};
    info.size = size;
    info.usage = usage;
    info.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
    vk_check(vkCreateBuffer(device, &info, nullptr, &out.buffer), "vkCreateBuffer");
    VkMemoryRequirements req{};
    vkGetBufferMemoryRequirements(device, out.buffer, &req);
    VkMemoryAllocateInfo alloc{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};
    alloc.allocationSize = req.size;
    alloc.memoryTypeIndex = find_memory_type(physical, req.memoryTypeBits, properties);
    try {
        vk_check(vkAllocateMemory(device, &alloc, nullptr, &out.memory), "vkAllocateMemory");
        vk_check(vkBindBufferMemory(device, out.buffer, out.memory, 0), "vkBindBufferMemory");
    } catch (...) {
        vkDestroyBuffer(device, out.buffer, nullptr);
        throw;
    }
    return out;
}

VkImageResource make_image(VkDevice device, VkPhysicalDevice physical, uint32_t width,
                          uint32_t height, VkFormat format, VkImageUsageFlags usage) {
    VkImageResource out;
    VkImageCreateInfo info{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};
    info.imageType = VK_IMAGE_TYPE_2D;
    info.format = format;
    info.extent = {width, height, 1};
    info.mipLevels = 1;
    info.arrayLayers = 1;
    info.samples = VK_SAMPLE_COUNT_1_BIT;
    info.tiling = VK_IMAGE_TILING_OPTIMAL;
    info.usage = usage;
    info.initialLayout = VK_IMAGE_LAYOUT_UNDEFINED;
    vk_check(vkCreateImage(device, &info, nullptr, &out.image), "vkCreateImage");
    VkMemoryRequirements req{};
    vkGetImageMemoryRequirements(device, out.image, &req);
    VkMemoryAllocateInfo alloc{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};
    alloc.allocationSize = req.size;
    alloc.memoryTypeIndex = find_memory_type(physical, req.memoryTypeBits,
                                             VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    try {
        vk_check(vkAllocateMemory(device, &alloc, nullptr, &out.memory), "vkAllocateMemory(image)");
        vk_check(vkBindImageMemory(device, out.image, out.memory, 0), "vkBindImageMemory");
        VkImageViewCreateInfo view{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};
        view.image = out.image;
        view.viewType = VK_IMAGE_VIEW_TYPE_2D;
        view.format = info.format;
        view.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
        view.subresourceRange.levelCount = 1;
        view.subresourceRange.layerCount = 1;
        vk_check(vkCreateImageView(device, &view, nullptr, &out.view), "vkCreateImageView");
    } catch (...) {
        if (out.view) vkDestroyImageView(device, out.view, nullptr);
        if (out.memory) vkFreeMemory(device, out.memory, nullptr);
        vkDestroyImage(device, out.image, nullptr);
        throw;
    }
    return out;
}

struct DrawPipeline {
    const Capture* capture = nullptr;
    const TranslatedShader* vs = nullptr;
    const TranslatedShader* ps = nullptr;
    uint32_t vertex_count = 4;
    uint32_t opcode = 0;
};

TranslatedShader load_spirv_module(const std::string& path, const std::string& label) {
    std::ifstream in(path, std::ios::binary);
    if (!in) throw std::runtime_error(label + ": cannot open " + path);
    in.seekg(0, std::ios::end);
    const std::streamoff bytes = in.tellg();
    if (bytes <= 0 || (bytes % static_cast<std::streamoff>(sizeof(uint32_t))) != 0)
        throw std::runtime_error(label + ": invalid SPIR-V size");
    in.seekg(0, std::ios::beg);
    TranslatedShader result;
    result.spirv.resize(static_cast<size_t>(bytes / sizeof(uint32_t)));
    if (!in.read(reinterpret_cast<char*>(result.spirv.data()), bytes))
        throw std::runtime_error(label + ": cannot read " + path);
    std::cout << "  " << label << ": host SPIR-V words=" << result.spirv.size()
              << " <- " << path << "\n";
    return result;
}

void render_vulkan_frame(const std::vector<DrawPipeline>& draws,
                         const std::string& output_path, bool show_window,
                         std::vector<uint8_t>* live_pixels = nullptr) {
    if (draws.empty()) throw std::runtime_error("no translated draw pipelines");
    constexpr uint32_t width = 1920;
    constexpr uint32_t height = 1080;
    std::vector<uint8_t> texture_data;
    std::vector<uint8_t> resource_buffer_data;
    VkFormat sample_format = VK_FORMAT_R8G8B8A8_UNORM;
    uint32_t sample_width = 1;
    uint32_t sample_height = 1;
    uint32_t sample_row_pitch = 1;
    for (const DrawPipeline& draw : draws) {
        if (!draw.capture || !draw.ps || draw.ps->images.empty()) continue;
        const gcn_image_desc& image = draw.ps->images.front();
        if (!image.valid || image.base_address == 0 || image.width == 0 || image.height == 0)
            continue;
        // The first draw's auxiliary R8 image is not the color-composition
        // source. The second draw's Format10_11_11 target is the resource
        // described by PS1 and is the one replayed here.
        if (image.data_format != 6 && image.data_format != 10) continue;
        sample_width = image.width;
        sample_height = image.height;
        sample_row_pitch = image.pitch;
        if (image.data_format == 6) {
            sample_format = VK_FORMAT_B10G11R11_UFLOAT_PACK32;
        } else if (image.data_format == 10) {
            sample_format = VK_FORMAT_R8G8B8A8_UNORM;
        } else {
            throw std::runtime_error("PS image format is not supported by the replay: " +
                                     std::to_string(image.data_format));
        }
        const uint64_t row_bytes = static_cast<uint64_t>(image.pitch) * 4;
        const uint64_t image_bytes = row_bytes * image.height;
        if (image_bytes == 0 || image_bytes > 256ull * 1024ull * 1024ull)
            throw std::runtime_error("PS image size is invalid");
        texture_data = draw.capture->read(image.base_address, image_bytes);
        if (!draw.ps->buffers.empty()) {
            const gcn_buffer_desc& buffer = draw.ps->buffers.front();
            if (buffer.valid && buffer.base_address && buffer.size_bytes)
                resource_buffer_data = draw.capture->read(buffer.base_address, buffer.size_bytes);
        }
        std::cout << "  resolved PS image: guest=0x" << std::hex << image.base_address
                  << std::dec << " bytes=" << texture_data.size() << " format="
                  << static_cast<unsigned>(image.data_format) << " nonzero="
                  << std::count_if(texture_data.begin(), texture_data.end(),
                                   [](uint8_t byte) { return byte != 0; }) << "\n";
        if (!resource_buffer_data.empty())
            std::cout << "  resolved PS buffer: guest=0x" << std::hex
                      << draw.ps->buffers.front().base_address << std::dec
                      << " bytes=" << resource_buffer_data.size() << "\n";
        break;
    }
    if (texture_data.empty())
        throw std::runtime_error("no resolvable PS texture in captured resources");
    VkInstance instance = VK_NULL_HANDLE;
    VkDevice device = VK_NULL_HANDLE;
    VkPhysicalDevice physical = VK_NULL_HANDLE;
    VkQueue queue = VK_NULL_HANDLE;
    VkCommandPool command_pool = VK_NULL_HANDLE;
    VkRenderPass render_pass = VK_NULL_HANDLE;
    VkPipelineLayout pipeline_layout = VK_NULL_HANDLE;
    std::vector<VkPipeline> pipelines;
    VkDescriptorSetLayout descriptor_layout = VK_NULL_HANDLE;
    VkDescriptorPool descriptor_pool = VK_NULL_HANDLE;
    VkDescriptorSet descriptor_set = VK_NULL_HANDLE;
    VkFramebuffer framebuffer = VK_NULL_HANDLE;
    std::vector<VkShaderModule> vs_modules;
    std::vector<VkShaderModule> ps_modules;
    VkSampler sampler = VK_NULL_HANDLE;
    VkBufferResource storage{};
    VkBufferResource sample_upload{};
    VkBufferResource vertex{};
    VkBufferResource readback{};
    VkImageResource color{};
    VkImageResource sample{};
    uint32_t queue_family = UINT32_MAX;
    try {
        VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};
        app.pApplicationName = "me1_replay";
        app.pEngineName = "me1-sw2";
        app.apiVersion = VK_API_VERSION_1_2;
        VkInstanceCreateInfo instance_info{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
        instance_info.pApplicationInfo = &app;
        vk_check(vkCreateInstance(&instance_info, nullptr, &instance), "vkCreateInstance");

        uint32_t physical_count = 0;
        vk_check(vkEnumeratePhysicalDevices(instance, &physical_count, nullptr),
                 "vkEnumeratePhysicalDevices(count)");
        if (physical_count == 0) throw std::runtime_error("no Vulkan physical device");
        std::vector<VkPhysicalDevice> physical_devices(physical_count);
        vk_check(vkEnumeratePhysicalDevices(instance, &physical_count, physical_devices.data()),
                 "vkEnumeratePhysicalDevices");
        for (VkPhysicalDevice candidate : physical_devices) {
            uint32_t family_count = 0;
            vkGetPhysicalDeviceQueueFamilyProperties(candidate, &family_count, nullptr);
            std::vector<VkQueueFamilyProperties> families(family_count);
            vkGetPhysicalDeviceQueueFamilyProperties(candidate, &family_count, families.data());
            for (uint32_t i = 0; i < family_count; ++i) {
                if (families[i].queueCount && (families[i].queueFlags & VK_QUEUE_GRAPHICS_BIT)) {
                    physical = candidate;
                    queue_family = i;
                    break;
                }
            }
            if (physical) break;
        }
        if (!physical) throw std::runtime_error("no Vulkan graphics queue");
        const float priority = 1.0f;
        VkDeviceQueueCreateInfo queue_info{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};
        queue_info.queueFamilyIndex = queue_family;
        queue_info.queueCount = 1;
        queue_info.pQueuePriorities = &priority;
        VkDeviceCreateInfo device_info{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};
        device_info.queueCreateInfoCount = 1;
        device_info.pQueueCreateInfos = &queue_info;
        vk_check(vkCreateDevice(physical, &device_info, nullptr, &device), "vkCreateDevice");
        vkGetDeviceQueue(device, queue_family, 0, &queue);

        VkCommandPoolCreateInfo pool_info{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
        pool_info.queueFamilyIndex = queue_family;
        pool_info.flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT;
        vk_check(vkCreateCommandPool(device, &pool_info, nullptr, &command_pool),
                 "vkCreateCommandPool");

        color = make_image(device, physical, width, height, VK_FORMAT_R8G8B8A8_UNORM,
                           VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT);
        sample = make_image(device, physical, sample_width, sample_height, sample_format,
                            VK_IMAGE_USAGE_SAMPLED_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT);
        VkAttachmentDescription attachment{};
        attachment.format = VK_FORMAT_R8G8B8A8_UNORM;
        attachment.samples = VK_SAMPLE_COUNT_1_BIT;
        attachment.loadOp = VK_ATTACHMENT_LOAD_OP_CLEAR;
        attachment.storeOp = VK_ATTACHMENT_STORE_OP_STORE;
        attachment.initialLayout = VK_IMAGE_LAYOUT_UNDEFINED;
        attachment.finalLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        VkAttachmentReference color_ref{0, VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
        VkSubpassDescription subpass{};
        subpass.pipelineBindPoint = VK_PIPELINE_BIND_POINT_GRAPHICS;
        subpass.colorAttachmentCount = 1;
        subpass.pColorAttachments = &color_ref;
        VkRenderPassCreateInfo render_info{VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO};
        render_info.attachmentCount = 1;
        render_info.pAttachments = &attachment;
        render_info.subpassCount = 1;
        render_info.pSubpasses = &subpass;
        vk_check(vkCreateRenderPass(device, &render_info, nullptr, &render_pass),
                 "vkCreateRenderPass");
        VkFramebufferCreateInfo framebuffer_info{VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO};
        framebuffer_info.renderPass = render_pass;
        framebuffer_info.attachmentCount = 1;
        framebuffer_info.pAttachments = &color.view;
        framebuffer_info.width = width;
        framebuffer_info.height = height;
        framebuffer_info.layers = 1;
        vk_check(vkCreateFramebuffer(device, &framebuffer_info, nullptr, &framebuffer),
                 "vkCreateFramebuffer");

        VkDescriptorSetLayoutBinding bindings[5]{};
        bindings[0] = {0, VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, 1,
                       VK_SHADER_STAGE_VERTEX_BIT | VK_SHADER_STAGE_FRAGMENT_BIT, nullptr};
        bindings[1] = {1, VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, 1, VK_SHADER_STAGE_FRAGMENT_BIT, nullptr};
        bindings[2] = {2, VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, 1, VK_SHADER_STAGE_FRAGMENT_BIT, nullptr};
        bindings[3] = {3, VK_DESCRIPTOR_TYPE_SAMPLER, 1, VK_SHADER_STAGE_FRAGMENT_BIT, nullptr};
        bindings[4] = {4, VK_DESCRIPTOR_TYPE_SAMPLER, 1, VK_SHADER_STAGE_FRAGMENT_BIT, nullptr};
        VkDescriptorSetLayoutCreateInfo layout_info{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};
        layout_info.bindingCount = 5;
        layout_info.pBindings = bindings;
        vk_check(vkCreateDescriptorSetLayout(device, &layout_info, nullptr, &descriptor_layout),
                 "vkCreateDescriptorSetLayout");
        VkPushConstantRange push_range{};
        push_range.stageFlags = VK_SHADER_STAGE_VERTEX_BIT | VK_SHADER_STAGE_FRAGMENT_BIT;
        push_range.offset = 0;
        push_range.size = 64;
        VkPipelineLayoutCreateInfo pipeline_layout_info{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};
        pipeline_layout_info.setLayoutCount = 1;
        pipeline_layout_info.pSetLayouts = &descriptor_layout;
        pipeline_layout_info.pushConstantRangeCount = 1;
        pipeline_layout_info.pPushConstantRanges = &push_range;
        vk_check(vkCreatePipelineLayout(device, &pipeline_layout_info, nullptr, &pipeline_layout),
                 "vkCreatePipelineLayout");

        storage = make_buffer(device, physical, 4096, VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,
                              VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
        std::array<uint32_t, 12> storage_values{};
        const auto f32 = [](float value) {
            uint32_t bits = 0;
            std::memcpy(&bits, &value, sizeof(bits));
            return bits;
        };
        storage_values[0] = f32(1.0f);
        storage_values[1] = f32(0.0f);
        storage_values[2] = f32(1.0f);
        storage_values[4] = f32(1.0f);
        storage_values[5] = f32(0.0f);
        storage_values[6] = f32(0.0f);
        storage_values[7] = f32(1.0f);
        storage_values[8] = f32(1.0f);
        storage_values[9] = 0;
        storage_values[10] = 0;
        void* storage_mapped = nullptr;
        vk_check(vkMapMemory(device, storage.memory, 0, sizeof(storage_values), 0, &storage_mapped),
                 "vkMapMemory(storage)");
        std::memcpy(storage_mapped, storage_values.data(), sizeof(storage_values));
        if (!resource_buffer_data.empty()) {
            std::memcpy(storage_mapped, resource_buffer_data.data(),
                        std::min(resource_buffer_data.size(), static_cast<size_t>(4096)));
        }
        vkUnmapMemory(device, storage.memory);
        struct Vertex { float position[4]; float attribute[4]; };
        const Vertex vertices[4] = {
            {{-0.90f, -0.90f, 0.0f, 1.0f}, {1.0f, 0.0f, 0.0f, 1.0f}},
            {{ 0.90f, -0.90f, 0.0f, 1.0f}, {0.0f, 1.0f, 0.0f, 1.0f}},
            {{-0.90f,  0.90f, 0.0f, 1.0f}, {0.0f, 0.0f, 1.0f, 1.0f}},
            {{ 0.90f,  0.90f, 0.0f, 1.0f}, {1.0f, 1.0f, 1.0f, 1.0f}},
        };
        vertex = make_buffer(device, physical, sizeof(vertices), VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,
                             VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
        void* mapped = nullptr;
        vk_check(vkMapMemory(device, vertex.memory, 0, sizeof(vertices), 0, &mapped), "vkMapMemory(vertex)");
        std::memcpy(mapped, vertices, sizeof(vertices));
        vkUnmapMemory(device, vertex.memory);
        readback = make_buffer(device, physical, static_cast<VkDeviceSize>(width) * height * 4,
                               VK_BUFFER_USAGE_TRANSFER_DST_BIT,
                               VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
        sample_upload = make_buffer(device, physical, texture_data.size(),
                                    VK_BUFFER_USAGE_TRANSFER_SRC_BIT,
                                    VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
        void* sample_mapped = nullptr;
        vk_check(vkMapMemory(device, sample_upload.memory, 0, texture_data.size(), 0, &sample_mapped),
                 "vkMapMemory(sample_upload)");
        std::memcpy(sample_mapped, texture_data.data(), texture_data.size());
        vkUnmapMemory(device, sample_upload.memory);
        VkImageView sample_view = sample.view;
        VkSamplerCreateInfo sampler_info{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};
        sampler_info.magFilter = VK_FILTER_NEAREST;
        sampler_info.minFilter = VK_FILTER_NEAREST;
        sampler_info.mipmapMode = VK_SAMPLER_MIPMAP_MODE_NEAREST;
        sampler_info.addressModeU = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
        sampler_info.addressModeV = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
        sampler_info.addressModeW = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
        sampler_info.maxLod = 1.0f;
        vk_check(vkCreateSampler(device, &sampler_info, nullptr, &sampler), "vkCreateSampler");
        VkDescriptorPoolSize pool_sizes[3] = {
            {VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, 1},
            {VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, 2},
            {VK_DESCRIPTOR_TYPE_SAMPLER, 2},
        };
        VkDescriptorPoolCreateInfo descriptor_pool_info{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};
        descriptor_pool_info.maxSets = 1;
        descriptor_pool_info.poolSizeCount = 3;
        descriptor_pool_info.pPoolSizes = pool_sizes;
        vk_check(vkCreateDescriptorPool(device, &descriptor_pool_info, nullptr, &descriptor_pool),
                 "vkCreateDescriptorPool");
        VkDescriptorSetAllocateInfo descriptor_alloc{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};
        descriptor_alloc.descriptorPool = descriptor_pool;
        descriptor_alloc.descriptorSetCount = 1;
        descriptor_alloc.pSetLayouts = &descriptor_layout;
        vk_check(vkAllocateDescriptorSets(device, &descriptor_alloc, &descriptor_set),
                 "vkAllocateDescriptorSets");
        VkDescriptorBufferInfo storage_info{storage.buffer, 0, 4096};
        VkDescriptorImageInfo image_info{VK_NULL_HANDLE, sample_view, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
        VkDescriptorImageInfo sampler_image_info{sampler, VK_NULL_HANDLE, VK_IMAGE_LAYOUT_UNDEFINED};
        VkWriteDescriptorSet writes[5]{};
        writes[0] = {VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, descriptor_set, 0, 0, 1,
                     VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, nullptr, &storage_info, nullptr};
        writes[1] = {VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, descriptor_set, 1, 0, 1,
                     VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, &image_info, nullptr, nullptr};
        writes[2] = {VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, descriptor_set, 2, 0, 1,
                     VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, &image_info, nullptr, nullptr};
        writes[3] = {VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, descriptor_set, 3, 0, 1,
                     VK_DESCRIPTOR_TYPE_SAMPLER, &sampler_image_info, nullptr, nullptr};
        writes[4] = {VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, descriptor_set, 4, 0, 1,
                     VK_DESCRIPTOR_TYPE_SAMPLER, &sampler_image_info, nullptr, nullptr};
        vkUpdateDescriptorSets(device, 5, writes, 0, nullptr);

        VkVertexInputBindingDescription vertex_binding{0, sizeof(Vertex), VK_VERTEX_INPUT_RATE_VERTEX};
        VkVertexInputAttributeDescription vertex_attributes[2] = {
            {0, 0, VK_FORMAT_R32G32B32A32_SFLOAT, 0},
            {1, 0, VK_FORMAT_R32G32B32A32_SFLOAT, sizeof(float) * 4},
        };
        VkPipelineVertexInputStateCreateInfo vertex_input{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
        vertex_input.vertexBindingDescriptionCount = 1;
        vertex_input.pVertexBindingDescriptions = &vertex_binding;
        vertex_input.vertexAttributeDescriptionCount = 2;
        vertex_input.pVertexAttributeDescriptions = vertex_attributes;
        VkPipelineInputAssemblyStateCreateInfo assembly{VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO};
        assembly.topology = VK_PRIMITIVE_TOPOLOGY_TRIANGLE_STRIP;
        VkViewport viewport{0, 0, static_cast<float>(width), static_cast<float>(height), 0, 1};
        VkRect2D scissor{{0, 0}, {width, height}};
        VkPipelineViewportStateCreateInfo viewport_state{VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO};
        viewport_state.viewportCount = 1;
        viewport_state.pViewports = &viewport;
        viewport_state.scissorCount = 1;
        viewport_state.pScissors = &scissor;
        VkPipelineRasterizationStateCreateInfo raster{VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO};
        raster.polygonMode = VK_POLYGON_MODE_FILL;
        raster.cullMode = VK_CULL_MODE_NONE;
        raster.frontFace = VK_FRONT_FACE_COUNTER_CLOCKWISE;
        raster.lineWidth = 1.0f;
        VkPipelineMultisampleStateCreateInfo multisample{VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO};
        multisample.rasterizationSamples = VK_SAMPLE_COUNT_1_BIT;
        VkPipelineColorBlendAttachmentState blend_attachment{};
        blend_attachment.colorWriteMask = VK_COLOR_COMPONENT_R_BIT | VK_COLOR_COMPONENT_G_BIT |
                                          VK_COLOR_COMPONENT_B_BIT | VK_COLOR_COMPONENT_A_BIT;
        VkPipelineColorBlendStateCreateInfo blend{VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO};
        blend.attachmentCount = 1;
        blend.pAttachments = &blend_attachment;
        pipelines.reserve(draws.size());
        vs_modules.reserve(draws.size());
        ps_modules.reserve(draws.size());
        for (size_t i = 0; i < draws.size(); ++i) {
            const auto& draw = draws[i];
            VkShaderModuleCreateInfo vs_info{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};
            vs_info.codeSize = draw.vs->spirv.size() * sizeof(uint32_t);
            vs_info.pCode = draw.vs->spirv.data();
            VkShaderModule vs_module = VK_NULL_HANDLE;
            vk_check(vkCreateShaderModule(device, &vs_info, nullptr, &vs_module),
                     "vkCreateShaderModule(VS)");
            vs_modules.push_back(vs_module);

            VkShaderModuleCreateInfo ps_info{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};
            ps_info.codeSize = draw.ps->spirv.size() * sizeof(uint32_t);
            ps_info.pCode = draw.ps->spirv.data();
            VkShaderModule ps_module = VK_NULL_HANDLE;
            vk_check(vkCreateShaderModule(device, &ps_info, nullptr, &ps_module),
                     "vkCreateShaderModule(PS)");
            ps_modules.push_back(ps_module);

            VkPipelineShaderStageCreateInfo stages[2]{};
            stages[0] = {VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, nullptr, 0,
                         VK_SHADER_STAGE_VERTEX_BIT, vs_module, "main", nullptr};
            stages[1] = {VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, nullptr, 0,
                         VK_SHADER_STAGE_FRAGMENT_BIT, ps_module, "main", nullptr};
            VkGraphicsPipelineCreateInfo pipeline_info{VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO};
            pipeline_info.stageCount = 2;
            pipeline_info.pStages = stages;
            pipeline_info.pVertexInputState = &vertex_input;
            pipeline_info.pInputAssemblyState = &assembly;
            pipeline_info.pViewportState = &viewport_state;
            pipeline_info.pRasterizationState = &raster;
            pipeline_info.pMultisampleState = &multisample;
            pipeline_info.pColorBlendState = &blend;
            pipeline_info.layout = pipeline_layout;
            pipeline_info.renderPass = render_pass;
            pipeline_info.subpass = 0;
            VkPipeline pipeline = VK_NULL_HANDLE;
            vk_check(vkCreateGraphicsPipelines(device, VK_NULL_HANDLE, 1, &pipeline_info,
                                               nullptr, &pipeline),
                     "vkCreateGraphicsPipelines");
            pipelines.push_back(pipeline);
        }

        VkCommandBufferAllocateInfo command_alloc{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
        command_alloc.commandPool = command_pool;
        command_alloc.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY;
        command_alloc.commandBufferCount = 1;
        VkCommandBuffer command = VK_NULL_HANDLE;
        vk_check(vkAllocateCommandBuffers(device, &command_alloc, &command), "vkAllocateCommandBuffers");
        VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
        vk_check(vkBeginCommandBuffer(command, &begin), "vkBeginCommandBuffer");
        VkImageMemoryBarrier sample_barrier{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
        sample_barrier.srcAccessMask = 0;
        sample_barrier.dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
        sample_barrier.oldLayout = VK_IMAGE_LAYOUT_UNDEFINED;
        sample_barrier.newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
        sample_barrier.image = sample.image;
        sample_barrier.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
        sample_barrier.subresourceRange.levelCount = 1;
        sample_barrier.subresourceRange.layerCount = 1;
        vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,
                             VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, nullptr, 0, nullptr,
                             1, &sample_barrier);
        VkBufferImageCopy sample_copy{};
        sample_copy.bufferRowLength = sample_row_pitch;
        sample_copy.bufferImageHeight = sample_height;
        sample_copy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
        sample_copy.imageSubresource.layerCount = 1;
        sample_copy.imageExtent = {sample_width, sample_height, 1};
        vkCmdCopyBufferToImage(command, sample_upload.buffer, sample.image,
                               VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &sample_copy);
        sample_barrier.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
        sample_barrier.dstAccessMask = VK_ACCESS_SHADER_READ_BIT;
        sample_barrier.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
        sample_barrier.newLayout = VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
        vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_TRANSFER_BIT,
                             VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT, 0, 0, nullptr, 0, nullptr,
                             1, &sample_barrier);
        VkClearValue clear{};
        clear.color = {{0.95f, 0.95f, 0.95f, 1.0f}};
        VkRenderPassBeginInfo render_begin{VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO};
        render_begin.renderPass = render_pass;
        render_begin.framebuffer = framebuffer;
        render_begin.renderArea = {{0, 0}, {width, height}};
        render_begin.clearValueCount = 1;
        render_begin.pClearValues = &clear;
        vkCmdBeginRenderPass(command, &render_begin, VK_SUBPASS_CONTENTS_INLINE);
        std::array<uint8_t, 64> push{};
        const float scale = 1.0f;
        const uint32_t storage_dwords = static_cast<uint32_t>(storage_values.size());
        std::memcpy(push.data() + 28, &storage_dwords, sizeof(storage_dwords));
        std::memcpy(push.data() + 8, &scale, sizeof(scale));
        std::memcpy(push.data() + 12, &scale, sizeof(scale));
        vkCmdPushConstants(command, pipeline_layout, VK_SHADER_STAGE_VERTEX_BIT | VK_SHADER_STAGE_FRAGMENT_BIT,
                           0, static_cast<uint32_t>(push.size()), push.data());
        vkCmdBindDescriptorSets(command, VK_PIPELINE_BIND_POINT_GRAPHICS, pipeline_layout, 0, 1,
                                &descriptor_set, 0, nullptr);
        const VkDeviceSize vertex_offset = 0;
        vkCmdBindVertexBuffers(command, 0, 1, &vertex.buffer, &vertex_offset);
        for (size_t i = 0; i < draws.size(); ++i) {
            vkCmdBindPipeline(command, VK_PIPELINE_BIND_POINT_GRAPHICS, pipelines[i]);
            // The offline fixture supplies a four-vertex quad. The captured
            // indexed draw has six indices, but the replay intentionally uses
            // the host quad vertices rather than pretending its guest index
            // buffer is a Vulkan vertex stream.
            const uint32_t vertex_count = std::min(4u, std::max(3u, draws[i].vertex_count));
            vkCmdDraw(command, vertex_count, 1, 0, 0);
        }
        vkCmdEndRenderPass(command);
        VkBufferImageCopy copy{};
        copy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
        copy.imageSubresource.layerCount = 1;
        copy.imageExtent = {width, height, 1};
        vkCmdCopyImageToBuffer(command, color.image, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
                               readback.buffer, 1, &copy);
        vk_check(vkEndCommandBuffer(command), "vkEndCommandBuffer");
        VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};
        submit.commandBufferCount = 1;
        submit.pCommandBuffers = &command;
        vk_check(vkQueueSubmit(queue, 1, &submit, VK_NULL_HANDLE), "vkQueueSubmit");
        vk_check(vkQueueWaitIdle(queue), "vkQueueWaitIdle");
        void* pixels = nullptr;
        vk_check(vkMapMemory(device, readback.memory, 0,
                             static_cast<VkDeviceSize>(width) * height * 4, 0, &pixels),
                 "vkMapMemory(readback)");
        std::ofstream ppm(output_path, std::ios::binary);
        if (!ppm) throw std::runtime_error("cannot open framebuffer output: " + output_path);
        ppm << "P6\n" << width << " " << height << "\n255\n";
        const auto* rgba = static_cast<const uint8_t*>(pixels);
        if (live_pixels) live_pixels->assign(rgba, rgba + static_cast<size_t>(width) * height * 4);
        for (size_t i = 0; i < static_cast<size_t>(width) * height; ++i)
            ppm.write(reinterpret_cast<const char*>(rgba + i * 4), 3);
        if (show_window) show_frame_window(rgba, width, height);
        vkUnmapMemory(device, readback.memory);
        std::cout << "  Vulkan framebuffer " << width << "x" << height << " -> " << output_path << "\n";
        vkDeviceWaitIdle(device);
    } catch (...) {
        if (device) vkDeviceWaitIdle(device);
        if (sampler) vkDestroySampler(device, sampler, nullptr);
        if (descriptor_pool) vkDestroyDescriptorPool(device, descriptor_pool, nullptr);
        if (descriptor_layout) vkDestroyDescriptorSetLayout(device, descriptor_layout, nullptr);
        for (VkPipeline pipeline : pipelines)
            if (pipeline) vkDestroyPipeline(device, pipeline, nullptr);
        if (pipeline_layout) vkDestroyPipelineLayout(device, pipeline_layout, nullptr);
        for (VkShaderModule module : ps_modules)
            if (module) vkDestroyShaderModule(device, module, nullptr);
        for (VkShaderModule module : vs_modules)
            if (module) vkDestroyShaderModule(device, module, nullptr);
        if (framebuffer) vkDestroyFramebuffer(device, framebuffer, nullptr);
        if (render_pass) vkDestroyRenderPass(device, render_pass, nullptr);
        if (color.view) vkDestroyImageView(device, color.view, nullptr);
        if (color.image) vkDestroyImage(device, color.image, nullptr);
        if (color.memory) vkFreeMemory(device, color.memory, nullptr);
        if (sample.view) vkDestroyImageView(device, sample.view, nullptr);
        if (sample.image) vkDestroyImage(device, sample.image, nullptr);
        if (sample.memory) vkFreeMemory(device, sample.memory, nullptr);
        for (const auto& resource : {storage, vertex, readback, sample_upload}) {
            if (resource.buffer) vkDestroyBuffer(device, resource.buffer, nullptr);
            if (resource.memory) vkFreeMemory(device, resource.memory, nullptr);
        }
        if (command_pool) vkDestroyCommandPool(device, command_pool, nullptr);
        if (device) vkDestroyDevice(device, nullptr);
        if (instance) vkDestroyInstance(instance, nullptr);
        throw;
    }
    if (sampler) vkDestroySampler(device, sampler, nullptr);
    if (descriptor_pool) vkDestroyDescriptorPool(device, descriptor_pool, nullptr);
    if (descriptor_layout) vkDestroyDescriptorSetLayout(device, descriptor_layout, nullptr);
    for (VkPipeline pipeline : pipelines)
        if (pipeline) vkDestroyPipeline(device, pipeline, nullptr);
    if (pipeline_layout) vkDestroyPipelineLayout(device, pipeline_layout, nullptr);
    for (VkShaderModule module : ps_modules)
        if (module) vkDestroyShaderModule(device, module, nullptr);
    for (VkShaderModule module : vs_modules)
        if (module) vkDestroyShaderModule(device, module, nullptr);
    if (framebuffer) vkDestroyFramebuffer(device, framebuffer, nullptr);
    if (render_pass) vkDestroyRenderPass(device, render_pass, nullptr);
    if (color.view) vkDestroyImageView(device, color.view, nullptr);
    if (color.image) vkDestroyImage(device, color.image, nullptr);
    if (color.memory) vkFreeMemory(device, color.memory, nullptr);
    if (sample.view) vkDestroyImageView(device, sample.view, nullptr);
    if (sample.image) vkDestroyImage(device, sample.image, nullptr);
    if (sample.memory) vkFreeMemory(device, sample.memory, nullptr);
    for (const auto& resource : {storage, vertex, readback, sample_upload}) {
        if (resource.buffer) vkDestroyBuffer(device, resource.buffer, nullptr);
        if (resource.memory) vkFreeMemory(device, resource.memory, nullptr);
    }
    if (command_pool) vkDestroyCommandPool(device, command_pool, nullptr);
    if (device) vkDestroyDevice(device, nullptr);
    if (instance) vkDestroyInstance(instance, nullptr);
}

void replay_live_pm4(const Capture& cap, ReplayState& state, const Stats& stats,
                     std::vector<uint8_t>& pixels) {
    if (state.draws.empty()) throw std::runtime_error("live PM4 has no recognized draws");
    std::vector<TranslatedShader> vs, ps;
    vs.reserve(state.draws.size());
    ps.reserve(state.draws.size());
    std::vector<DrawPipeline> pipelines;
    pipelines.reserve(state.draws.size());
    TranslatedShader host_vs = load_spirv_module("out/me1-replay/me1_quad.vert.spv", "host VS fallback");
    for (size_t i = 0; i < state.draws.size(); ++i) {
        const auto& draw = state.draws[i];
        vs.push_back(translate_stage(cap, draw, GCN_HW_VS, GCN_SW_VERTEX, "live VS",
                                    "out/gnm/frame20-shaders/me1_live_vs.spv"));
        ps.push_back(translate_stage(cap, draw, GCN_HW_PS, GCN_SW_FRAGMENT, "live PS",
                                    "out/gnm/frame20-shaders/me1_live_ps.spv"));
        pipelines.push_back({&cap, i == 1 ? &host_vs : &vs.back(), &ps.back(),
                             draw.vertex_count, draw.opcode});
    }
    render_vulkan_frame(pipelines, "out/frame20.ppm", false, &pixels);
    std::cout << "live PM4 processed: " << stats.packets << " packets\n" << std::flush;
}

#if defined(_WIN32)
void show_live_pm4_window(const char* capture_path) {
    constexpr uint32_t width = 1920, height = 1080;
    const ReplayWin32Window window = create_replay_window(width, height);
    std::vector<uint8_t> rgba(static_cast<size_t>(width) * height * 4, 0), bgra(rgba.size(), 0);
    int sequence = -1;
    uint32_t previous_size = 0, previous_opcode = 0;
    bool have_previous = false;
    ReplayState state;
    state.regs[0xa202] = 0x10;
    std::unique_ptr<Capture> cap;
    while (pump_replay_window(window.hwnd)) {
        std::ifstream seq("C:/Temp/me1_seq", std::ios::binary);
        unsigned char next = 0;
        if (seq.read(reinterpret_cast<char*>(&next), 1) && next != sequence) {
            std::ifstream pm4("C:/Temp/me1_frame.pm4", std::ios::binary | std::ios::ate);
            if (pm4) {
                const auto length = pm4.tellg();
                pm4.seekg(0);
                uint32_t size = 0;
                if (pm4.read(reinterpret_cast<char*>(&size), 4) && size && !(size & 3) &&
                    size <= 64u * 1024u * 1024u && length == static_cast<std::streamoff>(size) + 4) {
                    std::vector<uint32_t> words(size / 4);
                    if (pm4.read(reinterpret_cast<char*>(words.data()), size)) {
                        std::ifstream verify("C:/Temp/me1_seq", std::ios::binary);
                        unsigned char current = 0;
                        if (verify.read(reinterpret_cast<char*>(&current), 1) && current == next) {
                            sequence = next;
                            try {
                                Stats stats;
                                state.draws.clear();
                                process_dcb(words, stats, state);
                                const uint32_t opcode = (words.front() >> 8) & 0xff;
                                std::cout << "[live] frame " << static_cast<unsigned>(next)
                                          << " size=" << size << " pkts=" << stats.packets
                                          << " op0=0x" << std::hex << std::setw(2)
                                          << std::setfill('0') << opcode << std::dec
                                          << std::setfill(' ') << "\n";
                                if (have_previous && previous_size == size && previous_opcode == opcode)
                                    std::cout << "[live] static frame (splash?)\n";
                                previous_size = size;
                                previous_opcode = opcode;
                                have_previous = true;
                                std::cout << std::flush;
                                const std::wstring title = L"ME1 Live | frame #" +
                                    std::to_wstring(static_cast<unsigned>(next)) + L" | PKTs: " +
                                    std::to_wstring(stats.packets);
                                SetWindowTextW(window.hwnd, title.c_str());
                                if (!cap) cap.reset(new Capture(capture_path));
                                replay_live_pm4(*cap, state, stats, rgba);
                                rgba_to_bgra(rgba.data(), bgra);
                            } catch (const std::exception& e) {
                                std::cerr << "live PM4: " << e.what() << "\n";
                            }
                        }
                    }
                }
            }
        }
        paint_replay_window(window.hwnd, window.bitmap_info, bgra, width, height);
        Sleep(16);
    }
    if (IsWindow(window.hwnd)) DestroyWindow(window.hwnd);
}
#else
void show_live_pm4_window(const char*) { throw std::runtime_error("live mode requires Win32"); }
#endif

} // namespace

int main(int argc, char** argv) {
    bool headless = false;
    bool live = false;
    const char* capture_path = nullptr;
    if ((argc == 2 || argc == 3) && std::string(argv[1]) == "--live") {
        live = true;
        capture_path = argc == 3 ? argv[2] : "out/gnm/frame.me1cap";
    } else if (argc == 2) {
        capture_path = argv[1];
    } else if (argc == 3 && std::string(argv[1]) == "--headless") {
        headless = true;
        capture_path = argv[2];
    } else {
        std::cerr << "usage: me1_replay [--headless] <out/gnm/frame.me1cap>\n"
                  << "       me1_replay --live [out/gnm/frame.me1cap]\n";
        return 2;
    }
    try {
        if (live) {
            show_live_pm4_window(capture_path);
            return 0;
        }
        const Capture cap(capture_path);
        Stats total;
        ReplayState replay_state;
        // The capture starts after the normal Liverpool context setup. In
        // hardware CB_COLOR_CONTROL retains its Normal default even though
        // this DCB does not rewrite it; zero-initializing it would make the
        // recompiler discard all PS color exports.
        replay_state.regs[0xa202] = 0x10;
        for (size_t i = 0; i < cap.submits.size(); ++i) {
            const Submit& sub = cap.submits[i];
            if (sub.dcb == 0 || sub.dcb_bytes == 0) {
                std::cout << "submit[" << i << "]: empty DCB\n";
                continue;
            }
            const auto words = cap.dwords(sub.dcb, sub.dcb_bytes);
            std::cout << "submit[" << i << "]: DCB guest=0x" << std::hex << sub.dcb
                      << " bytes=0x" << sub.dcb_bytes << std::dec
                      << " dwords=" << words.size() << "\n";
            process_dcb(words, total, replay_state);
        }
        print_summary(cap, total);
        if (replay_state.draws.empty())
            throw std::runtime_error("capture contains no recognized draw");
        std::vector<TranslatedShader> translated_vs;
        std::vector<TranslatedShader> translated_ps;
        translated_vs.reserve(replay_state.draws.size());
        translated_ps.reserve(replay_state.draws.size());
        TranslatedShader host_vs = load_spirv_module("out/me1-replay/me1_quad.vert.spv",
                                                     "host VS fallback");
        std::vector<DrawPipeline> pipelines;
        pipelines.reserve(replay_state.draws.size());
        for (size_t i = 0; i < replay_state.draws.size(); ++i) {
            const DrawSnapshot& draw = replay_state.draws[i];
            std::cout << "translated draw[" << i << "] opcode=0x" << std::hex << draw.opcode
                      << " vertices=" << std::dec << draw.vertex_count << "\n";
            translated_vs.push_back(translate_stage(
                cap, draw, GCN_HW_VS, GCN_SW_VERTEX, "VS[" + std::to_string(i) + "]",
                "out/gnm/frame20-shaders/me1_replay_vs_" + std::to_string(i) + ".spv"));
            translated_ps.push_back(translate_stage(
                cap, draw, GCN_HW_PS, GCN_SW_FRAGMENT, "PS[" + std::to_string(i) + "]",
                "out/gnm/frame20-shaders/me1_replay_ps_" + std::to_string(i) + ".spv"));
            // The captured VS currently compiles to a degenerate position export
            // because its fetch-shader/vertex-memory state is not in the framecap.
            // Keep the real translated VS for the preliminary draw; use the
            // host quad only for the color draw so the captured PS can execute.
            const TranslatedShader* pipeline_vs = (i == 1) ? &host_vs : &translated_vs.back();
            pipelines.push_back({&cap, pipeline_vs, &translated_ps.back(), draw.vertex_count,
                                 draw.opcode});
        }
        render_vulkan_frame(pipelines, "out/frame20.ppm", !headless);
    } catch (const std::exception& e) {
        std::cerr << "me1_replay: error: " << e.what() << "\n";
        return 1;
    }
    return 0;
}
