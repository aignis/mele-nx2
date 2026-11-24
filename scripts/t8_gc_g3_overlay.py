"""G3 overlay: complete UniqueBuffer/Buffer move semantics and RAII.

Runs after t8_gc_g1g2_overlay, so buffer.h and buffer.cpp are already generated as
`#if defined(__SWITCH__) || defined(T8_BUFFER_GC_HOST_TEST)` / `#else` / `#endif`
wrappers. G3 edits only the active branch (the g1g2-modified text); the pristine
`#else` fallback is preserved untouched.
"""
from pathlib import Path


def _once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(f"G3 anchor count {text.count(old)}: {old[:80]!r}")
    return text.replace(old, new, 1)


def _unwrap(wrapped):
    lines = wrapped.splitlines(keepends=True)
    assert lines[0].startswith("#if "), repr(lines[0])
    cond = lines[0].rstrip("\n")
    # The active branch may contain nested #ifdef/#endif pairs added by the G1/G2
    # overlay, so track depth to find the outer #else/#endif (depth 1 -> 0).
    depth = 0
    else_i = endif_i = None
    for i, l in enumerate(lines):
        s = l.strip()
        if s.startswith("#if"):
            depth += 1
        elif s == "#else":
            if depth == 1 and else_i is None:
                else_i = i
        elif s == "#endif":
            depth -= 1
            if depth == 0:
                endif_i = i
                break
    assert else_i is not None and endif_i is not None, (else_i, endif_i)
    branch = "".join(lines[1:else_i])
    original = "".join(lines[else_i + 1:endif_i])
    return cond, branch, original


def _rewrap(cond, branch, original):
    return cond + "\n" + branch + "#else\n" + original + "#endif\n"


def apply(upstream: Path, root: Path, save, switch):
    def generated(rel):
        base = root / "src" if rel.endswith(".cpp") else root / "include"
        return (base / rel).read_text()

    # --- buffer.h: UniqueBuffer 5-field move, reset, VkResult Create -------------
    rel = "video_core/buffer_cache/buffer.h"
    cond, branch, original = _unwrap(generated(rel))

    old = '''struct UniqueBuffer {
    explicit UniqueBuffer(vk::Device device, VmaAllocator allocator);
    ~UniqueBuffer();

    UniqueBuffer(const UniqueBuffer&) = delete;
    UniqueBuffer& operator=(const UniqueBuffer&) = delete;

    UniqueBuffer(UniqueBuffer&& other)
        : allocator{std::exchange(other.allocator, VK_NULL_HANDLE)},
          allocation{std::exchange(other.allocation, VK_NULL_HANDLE)},
          buffer{std::exchange(other.buffer, VK_NULL_HANDLE)} {}
    UniqueBuffer& operator=(UniqueBuffer&& other) {
        buffer = std::exchange(other.buffer, VK_NULL_HANDLE);
        allocator = std::exchange(other.allocator, VK_NULL_HANDLE);
        allocation = std::exchange(other.allocation, VK_NULL_HANDLE);
        return *this;
    }

    void Create(const vk::BufferCreateInfo& image_ci, MemoryUsage usage,
                VmaAllocationInfo* out_alloc_info);

    operator vk::Buffer() const {
        return buffer;
    }

    vk::Device device;
    VmaAllocator allocator;
    VmaAllocation allocation;
    vk::Buffer buffer{};
    vk::DeviceAddress bda_addr = 0;
};'''
    new = '''struct UniqueBuffer {
    explicit UniqueBuffer(vk::Device device, VmaAllocator allocator);
    ~UniqueBuffer();

    UniqueBuffer(const UniqueBuffer&) = delete;
    UniqueBuffer& operator=(const UniqueBuffer&) = delete;

    UniqueBuffer(UniqueBuffer&& other) noexcept
        : device{std::exchange(other.device, VK_NULL_HANDLE)},
          allocator{std::exchange(other.allocator, VK_NULL_HANDLE)},
          allocation{std::exchange(other.allocation, VK_NULL_HANDLE)},
          buffer{std::exchange(other.buffer, VK_NULL_HANDLE)},
          bda_addr{std::exchange(other.bda_addr, 0)} {}
    UniqueBuffer& operator=(UniqueBuffer&& other) noexcept {
        if (this == &other) {
            return *this;
        }
        reset();
        device = std::exchange(other.device, VK_NULL_HANDLE);
        allocator = std::exchange(other.allocator, VK_NULL_HANDLE);
        allocation = std::exchange(other.allocation, VK_NULL_HANDLE);
        buffer = std::exchange(other.buffer, VK_NULL_HANDLE);
        bda_addr = std::exchange(other.bda_addr, 0);
        return *this;
    }

    /// Destroys the owned buffer exactly once (if any) and clears all five fields.
    void reset() noexcept;

    /// Allocates through VMA and publishes ownership only on VK_SUCCESS. The
    /// VkBufferCreateInfo, VmaAllocationCreateInfo and VkResult stay in scope at the
    /// failure return for the G4 t8_oom_report hook (053c7d1f).
    [[nodiscard]] VkResult Create(const vk::BufferCreateInfo& buffer_ci, MemoryUsage usage,
                                  VmaAllocationInfo* out_alloc_info);

    operator vk::Buffer() const {
        return buffer;
    }

    vk::Device device;
    VmaAllocator allocator;
    VmaAllocation allocation;
    vk::Buffer buffer{};
    vk::DeviceAddress bda_addr = 0;
};'''
    branch = _once(branch, old, new)

    old = '''    Buffer& operator=(Buffer&&) = default;
    Buffer(Buffer&&) = default;'''
    new = '''    Buffer(Buffer&&) noexcept;
    Buffer& operator=(Buffer&&) noexcept;'''
    branch = _once(branch, old, new)
    save(rel, _rewrap(cond, branch, original))

    # --- buffer.cpp: destructor/reset, Create returns VkResult, Buffer moves ------
    rel = "video_core/buffer_cache/buffer.cpp"
    cond, branch, original = _unwrap(generated(rel))

    old = '''UniqueBuffer::~UniqueBuffer() {
    if (buffer) {
        vmaDestroyBuffer(allocator, buffer, allocation);
    }
}'''
    new = '''UniqueBuffer::~UniqueBuffer() {
    reset();
}

void UniqueBuffer::reset() noexcept {
    if (buffer) {
        vmaDestroyBuffer(allocator, buffer, allocation);
    }
    device = VK_NULL_HANDLE;
    allocator = VK_NULL_HANDLE;
    allocation = VK_NULL_HANDLE;
    buffer = VK_NULL_HANDLE;
    bda_addr = 0;
}'''
    branch = _once(branch, old, new)

    old = '''void UniqueBuffer::Create(const vk::BufferCreateInfo& buffer_ci, MemoryUsage usage,
                          VmaAllocationInfo* out_alloc_info) {
    const bool with_bda = bool(buffer_ci.usage & vk::BufferUsageFlagBits::eShaderDeviceAddress);
    const VmaAllocationCreateFlags bda_flag =
        with_bda ? VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT : 0;
    const VmaAllocationCreateInfo alloc_ci = {
        .flags = VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT | bda_flag | MemoryUsageVmaFlags(usage),
        .usage = MemoryUsageVma(usage),
        .requiredFlags = 0,
        .preferredFlags = MemoryUsagePreferredVmaFlags(usage),
        .pool = VK_NULL_HANDLE,
        .pUserData = nullptr,
    };

    const VkBufferCreateInfo buffer_ci_unsafe = static_cast<VkBufferCreateInfo>(buffer_ci);
    VkBuffer unsafe_buffer{};
    VkResult result = vmaCreateBuffer(allocator, &buffer_ci_unsafe, &alloc_ci, &unsafe_buffer,
                                      &allocation, out_alloc_info);
    ASSERT_MSG(result == VK_SUCCESS, "Failed allocating buffer with error {}",
               vk::to_string(vk::Result{result}));
    buffer = vk::Buffer{unsafe_buffer};

    if (with_bda) {
        vk::BufferDeviceAddressInfo bda_info{
            .buffer = buffer,
        };
        auto bda_result = device.getBufferAddress(bda_info);
        ASSERT_MSG(bda_result != 0, "Failed to get buffer device address");
        bda_addr = bda_result;
    }
}'''
    new = '''VkResult UniqueBuffer::Create(const vk::BufferCreateInfo& buffer_ci, MemoryUsage usage,
                              VmaAllocationInfo* out_alloc_info) {
    const bool with_bda = bool(buffer_ci.usage & vk::BufferUsageFlagBits::eShaderDeviceAddress);
    const VmaAllocationCreateFlags bda_flag =
        with_bda ? VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT : 0;
    const VmaAllocationCreateInfo alloc_ci = {
        .flags = VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT | bda_flag | MemoryUsageVmaFlags(usage),
        .usage = MemoryUsageVma(usage),
        .requiredFlags = 0,
        .preferredFlags = MemoryUsagePreferredVmaFlags(usage),
        .pool = VK_NULL_HANDLE,
        .pUserData = nullptr,
    };

    const VkBufferCreateInfo buffer_ci_unsafe = static_cast<VkBufferCreateInfo>(buffer_ci);
    VkBuffer unsafe_buffer = VK_NULL_HANDLE;
    VmaAllocation new_allocation = VK_NULL_HANDLE;
    const VkResult result = vmaCreateBuffer(allocator, &buffer_ci_unsafe, &alloc_ci, &unsafe_buffer,
                                            &new_allocation, out_alloc_info);
    if (result != VK_SUCCESS) {
        // G4 hook point (t8_oom_report from 053c7d1f): buffer_ci_unsafe, alloc_ci and
        // result remain in scope here for the terminal OOM composition. Ownership is
        // never published on failure, so this UniqueBuffer stays empty (null handles,
        // bda_addr 0).
        return result;
    }

    vk::DeviceAddress new_bda_addr = 0;
    if (with_bda) {
        const vk::BufferDeviceAddressInfo bda_info{
            .buffer = unsafe_buffer,
        };
        new_bda_addr = device.getBufferAddress(bda_info);
        if (new_bda_addr == 0) {
            vmaDestroyBuffer(allocator, unsafe_buffer, new_allocation);
            return VK_ERROR_UNKNOWN;
        }
    }

    // Publish ownership only after full success.
    buffer = vk::Buffer{unsafe_buffer};
    allocation = new_allocation;
    bda_addr = new_bda_addr;
    return VK_SUCCESS;
}'''
    branch = _once(branch, old, new)

    old = '''    VmaAllocationInfo alloc_info{};
    buffer.Create(buffer_ci, usage, &alloc_info);

    const auto device = instance->GetDevice();'''
    new = '''    VmaAllocationInfo alloc_info{};
    if (buffer.Create(buffer_ci, usage, &alloc_info) != VK_SUCCESS) {
        // G4: propagate as OOM through CreateBuffer/OnSubmit and t8_oom_report. For G3
        // the object stays empty (null handle, no mapped_data) and must not be used.
        return;
    }

    const auto device = instance->GetDevice();'''
    branch = _once(branch, old, new)

    old = '''    is_coherent = property_flags & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
}

void Buffer::Fill(u64 offset, u32 num_bytes, u32 value) {'''
    new = '''    is_coherent = property_flags & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
}

Buffer::Buffer(Buffer&& other) noexcept
    : cpu_addr{other.cpu_addr}, is_picked{other.is_picked}, is_coherent{other.is_coherent},
      is_deleted{other.is_deleted}, stream_score{other.stream_score},
      size_bytes{other.size_bytes}, lru_id{other.lru_id}, mapped_data{other.mapped_data},
      instance{other.instance}, scheduler{other.scheduler}, usage{other.usage},
      buffer{std::move(other.buffer)}, access_mask{other.access_mask}, stage{other.stage} {
    other.mapped_data = {};
}

Buffer& Buffer::operator=(Buffer&& other) noexcept {
    if (this == &other) {
        return *this;
    }
    cpu_addr = other.cpu_addr;
    is_picked = other.is_picked;
    is_coherent = other.is_coherent;
    is_deleted = other.is_deleted;
    stream_score = other.stream_score;
    size_bytes = other.size_bytes;
    lru_id = other.lru_id;
    mapped_data = other.mapped_data;
    instance = other.instance;
    scheduler = other.scheduler;
    usage = other.usage;
    buffer = std::move(other.buffer);
    access_mask = other.access_mask;
    stage = other.stage;
    other.mapped_data = {};
    return *this;
}

void Buffer::Fill(u64 offset, u32 num_bytes, u32 value) {'''
    branch = _once(branch, old, new)
    save(rel, _rewrap(cond, branch, original))
