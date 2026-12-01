#!/usr/bin/env python3
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

REPO_GIT = "/mnt/v/masseffect/me1-sw2/.git"
OUT_DIR = Path("/mnt/v/masseffect/me1-sw2/out/profile-lifecycle-fix")
BUILD_DIR = Path("/tmp/me1-build/t1656-t351")
NM = "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm"
OBJDUMP = "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump"


def git_show(commit: str, rel_path: str) -> bytes:
    return subprocess.check_output(["git", f"--git-dir={REPO_GIT}", "show", f"{commit}:{rel_path}"])


def run_capture_and_sink_tests(commit: str, test_dir: Path) -> dict:
    # Export real C files from commit
    p_dir = test_dir / "profiler"
    p_dir.mkdir(parents=True, exist_ok=True)
    for rel in (
        "runtime/switch/profiler/capture.h",
        "runtime/switch/profiler/capture.c",
        "runtime/switch/profiler/profiler.h",
        "runtime/switch/profiler/profiler.c",
    ):
        (p_dir / Path(rel).name).write_bytes(git_show(commit, rel))

    cap_test = test_dir / "test_capture.c"
    cap_test.write_text(
        '#include "capture.h"\n'
        "#include <assert.h>\n"
        "int main(void){\n"
        "  PfCapture c={0};\n"
        "  assert(!pc_configure(&c,1,0,45*PF_SECOND));\n"
        "  assert(c.meta.state==PC_ARMED);\n"
        "  assert(!pf_activate((void*)1,11));\n"
        "  assert(!pf_activate(0,0));\n"
        "  assert(!pf_activate((void*)1,12));\n"
        "  PfBindTrace t[8];\n"
        "  assert(pf_bind_trace(t,8)==3);\n"
        "  assert(t[1].kind==2);\n"
        "  assert(t[2].generation==2);\n"
        "  assert(!pc_bind(&c,12,10));\n"
        "  assert(!pc_mark(&c,20));\n"
        "  assert(pc_mark(&c,21));\n"
        "  pc_tick(&c,20);\n"
        "  assert(c.meta.state==PC_RUNNING);\n"
        "  pc_tick(&c,46*PF_SECOND);\n"
        "  assert(c.meta.state==PC_COMPLETE);\n"
        "  return 0;\n"
        "}\n"
    )
    cap_cmd = [
        "gcc", "-std=c11", "-Wall", "-Wextra", "-Werror",
        f"-I{p_dir}", str(cap_test), str(p_dir / "capture.c"), str(p_dir / "profiler.c"),
        "-o", str(test_dir / "test_capture"),
    ]
    subprocess.check_call(cap_cmd)
    subprocess.check_call([str(test_dir / "test_capture")])

    # Real session sink extraction test
    ls_c = git_show(commit, "runtime/switch/source/lift_session.c").decode("utf-8")
    start = ls_c.index("int lift_session_fatal_write(")
    end = ls_c.index("int lift_session_failure(", start)
    body = ls_c[start:end]
    sink_c = test_dir / "test_sink.c"
    sink_c.write_text(
        "#include <assert.h>\n#include <stddef.h>\n"
        "static int fatal_fd=1,emergency_fd=2,failures,calls,primary_ok=1;\n"
        "void pf_switch_failure(void){failures++;}\n"
        "int raw_record(int fd,const char*d,size_t n){(void)d;(void)n;calls++;return fd==2||primary_ok;}\n"
        "int lift_session_record_write(const char*,unsigned long);\n"
        + body +
        "\nint main(void){\n"
        '  assert(lift_session_record_write("ok",2)); assert(!failures);\n'
        '  primary_ok=0; calls=0; assert(lift_session_record_write("ok",2)); assert(calls==2); assert(!failures);\n'
        '  assert(lift_session_fatal_write("bad",3)); assert(failures==1);\n'
        "  return 0;\n}\n"
    )
    sink_cmd = ["gcc", "-std=c11", "-Wall", "-Werror", str(sink_c), "-o", str(test_dir / "test_sink")]
    subprocess.check_call(sink_cmd)
    subprocess.check_call([str(test_dir / "test_sink")])
    return {"status": "PASS", "capture_cmd": cap_cmd, "sink_cmd": sink_cmd}


def run_t351_routing_test(commit: str, test_dir: Path) -> dict:
    # Compile the REAL committed t351_host_import.h + lift_session.h under g++ -D__SWITCH__
    t351_dir = test_dir / "t351_test"
    (t351_dir / "common/logging").mkdir(parents=True, exist_ok=True)
    (t351_dir / "t351_host_import.h").write_bytes(git_show(commit, "renderer/switch_videocore/diagnostics/t351_host_import.h"))
    (t351_dir / "lift_session.h").write_bytes(git_show(commit, "runtime/switch/source/lift_session.h"))
    (t351_dir / "t351_host_import_plan.h").write_bytes(Path("/home/icasula/e2-t1404-merged/source/t351_host_import_plan.h").read_bytes())

    (t351_dir / "common/logging/log.h").write_text("#pragma once\n#define LOG_INFO(...) do{}while(0)\n#define LOG_ERROR(...) do{}while(0)\n")
    (t351_dir / "t376_metrics.h").write_text("#pragma once\n#include <cstdint>\nnamespace T376 { inline uint64_t flushes=0, flush_bytes=0, invalidates=0; }\n")
    (t351_dir / "t8_frame_profile.h").write_text("#pragma once\n#include <cstdint>\nnamespace T8::Profile { inline uint64_t cp_t351_flush_ns=0; struct CpScope { CpScope(uint64_t&){} }; }\n")
    (t351_dir / "ouncevk_channel_tap.h").write_text("#pragma once\n#include <cstdint>\ninline void lo_ouncevk_channel_range(uintptr_t, uint64_t, uint64_t, int) {}\n")
    (t351_dir / "va1354.h").write_text("#pragma once\n#include <cstdint>\nnamespace VA1354 { inline uint64_t retired_id=0; inline int retire_calls=0; inline void Retire(uint64_t id){ retired_id=id; retire_calls++; } }\n")
    (t351_dir / "vk_mem_alloc.h").write_text(r'''#pragma once
#include <cstdint>
#include <cstring>
using VkPhysicalDevice = void*;
using VkDevice = void*;
using VkDeviceMemory = void*;
using VkBuffer = void*;
using VkDeviceSize = uint64_t;
using VkBufferUsageFlags = uint32_t;
enum VkResult { VK_SUCCESS = 0, VK_ERROR_EXTENSION_NOT_PRESENT = -7, VK_ERROR_INITIALIZATION_FAILED = -3, VK_ERROR_FEATURE_NOT_PRESENT = -8 };
enum VkStructureType {
  VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_MEMORY_HOST_PROPERTIES_EXT = 1,
  VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MAINTENANCE_3_PROPERTIES = 2,
  VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MAINTENANCE_4_PROPERTIES = 3,
  VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2 = 4,
  VK_STRUCTURE_TYPE_MEMORY_HOST_POINTER_PROPERTIES_EXT = 5,
  VK_STRUCTURE_TYPE_EXTERNAL_MEMORY_BUFFER_CREATE_INFO = 6,
  VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO = 7,
  VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS = 8,
  VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2 = 9,
  VK_STRUCTURE_TYPE_BUFFER_MEMORY_REQUIREMENTS_INFO_2 = 10,
  VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_FLAGS_INFO = 11,
  VK_STRUCTURE_TYPE_IMPORT_MEMORY_HOST_POINTER_INFO_EXT = 12,
  VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO = 13,
  VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE = 14
};
#define VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT 1u
#define VK_SHARING_MODE_EXCLUSIVE 0u
#define VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT 2u
#define VK_MEMORY_PROPERTY_HOST_COHERENT_BIT 4u
#define VK_MEMORY_ALLOCATE_DEVICE_ADDRESS_BIT 2u
struct VkPhysicalDeviceExternalMemoryHostPropertiesEXT { VkStructureType sType; void* pNext; uint64_t minImportedHostPointerAlignment; };
struct VkPhysicalDeviceMaintenance3Properties { VkStructureType sType; void* pNext; uint32_t maxPerSetDescriptors; uint64_t maxMemoryAllocationSize; };
struct VkPhysicalDeviceMaintenance4Properties { VkStructureType sType; void* pNext; uint64_t maxBufferSize; };
struct VkPhysicalDeviceLimits { uint64_t nonCoherentAtomSize, minStorageBufferOffsetAlignment, maxStorageBufferRange, maxUniformBufferRange, minUniformBufferOffsetAlignment; };
struct VkPhysicalDeviceProperties { VkPhysicalDeviceLimits limits; };
struct VkPhysicalDeviceProperties2 { VkStructureType sType; void* pNext; VkPhysicalDeviceProperties properties; };
struct VkMemoryRequirements { uint64_t size, alignment; uint32_t memoryTypeBits; };
struct VkMemoryHostPointerPropertiesEXT { VkStructureType sType; void* pNext; uint32_t memoryTypeBits; };
struct VkExternalMemoryBufferCreateInfo { VkStructureType sType; void* pNext; uint32_t handleTypes; };
struct VkBufferCreateInfo { VkStructureType sType; void* pNext; uint32_t flags; uint64_t size; VkBufferUsageFlags usage; uint32_t sharingMode; };
struct VkMemoryDedicatedRequirements { VkStructureType sType; void* pNext; uint32_t prefersDedicatedAllocation; uint32_t requiresDedicatedAllocation; };
struct VkMemoryRequirements2 { VkStructureType sType; void* pNext; VkMemoryRequirements memoryRequirements; };
struct VkBufferMemoryRequirementsInfo2 { VkStructureType sType; void* pNext; VkBuffer buffer; };
struct VkMemoryType { uint32_t propertyFlags; uint32_t heapIndex; };
struct VkPhysicalDeviceMemoryProperties { uint32_t memoryTypeCount; VkMemoryType memoryTypes[32]; };
struct VkMemoryAllocateFlagsInfo { VkStructureType sType; void* pNext; uint32_t flags; };
struct VkImportMemoryHostPointerInfoEXT { VkStructureType sType; void* pNext; uint32_t handleType; void* pHostPointer; };
struct VkMemoryAllocateInfo { VkStructureType sType; void* pNext; uint64_t allocationSize; uint32_t memoryTypeIndex; };
struct VkMappedMemoryRange { VkStructureType sType; void* pNext; VkDeviceMemory memory; uint64_t offset; uint64_t size; };
using PFN_vkGetMemoryHostPointerPropertiesEXT = VkResult(*)(VkDevice, uint32_t, const void*, VkMemoryHostPointerPropertiesEXT*);
struct MockDispatcher {
  static VkResult query_host(VkDevice, uint32_t, const void*, VkMemoryHostPointerPropertiesEXT* p) { p->memoryTypeBits = 1u; return VK_SUCCESS; }
  void vkGetPhysicalDeviceProperties2(VkPhysicalDevice, VkPhysicalDeviceProperties2* p) {
    p->properties.limits = {64, 64, 1ull<<30, 1ull<<20, 64};
    auto* m4 = (VkPhysicalDeviceMaintenance4Properties*)p->pNext; m4->maxBufferSize = 1ull<<32;
    auto* m3 = (VkPhysicalDeviceMaintenance3Properties*)m4->pNext; m3->maxMemoryAllocationSize = 1ull<<32;
    auto* hp = (VkPhysicalDeviceExternalMemoryHostPropertiesEXT*)m3->pNext; hp->minImportedHostPointerAlignment = 4096;
  }
  void* vkGetDeviceProcAddr(VkDevice, const char*) { return (void*)&query_host; }
  VkResult vkCreateBuffer(VkDevice, const VkBufferCreateInfo*, void*, VkBuffer* b) { *b = (VkBuffer)0x1234; return VK_SUCCESS; }
  void vkDestroyBuffer(VkDevice, VkBuffer, void*) {}
  void vkGetBufferMemoryRequirements2(VkDevice, const VkBufferMemoryRequirementsInfo2*, VkMemoryRequirements2* r) {
    r->memoryRequirements = {4096, 4096, 1u};
    ((VkMemoryDedicatedRequirements*)r->pNext)->requiresDedicatedAllocation = 0;
  }
  void vkGetPhysicalDeviceMemoryProperties(VkPhysicalDevice, VkPhysicalDeviceMemoryProperties* mp) {
    mp->memoryTypeCount = 1; mp->memoryTypes[0] = {VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT, 0};
  }
  VkResult vkAllocateMemory(VkDevice, const VkMemoryAllocateInfo*, void*, VkDeviceMemory* m) { *m = (VkDeviceMemory)0x5678; return VK_SUCCESS; }
  void vkFreeMemory(VkDevice, VkDeviceMemory, void*) {}
  VkResult vkBindBufferMemory(VkDevice, VkBuffer, VkDeviceMemory, uint64_t) { return VK_SUCCESS; }
  VkResult vkMapMemory(VkDevice, VkDeviceMemory, uint64_t, uint64_t, uint32_t, void** p) { *p = (void*)0x9000; return VK_SUCCESS; }
  void vkUnmapMemory(VkDevice, VkDeviceMemory) {}
  VkResult vkFlushMappedMemoryRanges(VkDevice, uint32_t, const VkMappedMemoryRange*) { return VK_SUCCESS; }
  VkResult vkInvalidateMappedMemoryRanges(VkDevice, uint32_t, const VkMappedMemoryRange*) { return VK_SUCCESS; }
};
inline MockDispatcher VULKAN_HPP_DEFAULT_DISPATCHER;
''')

    t351_cpp = t351_dir / "test_t351.cpp"
    t351_cpp.write_text(r'''#include <cassert>
#include <string>
#include "t351_host_import.h"

static int g_record_calls = 0;
static int g_fatal_calls = 0;
static std::string g_last_record;
static std::string g_last_fatal;

extern "C" int lift_session_record_write(const char* data, unsigned long size) {
  g_record_calls++;
  g_last_record.assign(data, size);
  return 1;
}
extern "C" int lift_session_fatal_write(const char* data, unsigned long size) {
  g_fatal_calls++;
  g_last_fatal.assign(data, size);
  return 1;
}

int main() {
  alignas(4096) char host_mem[4096] = {};
  // 1. Authentic failure (extension unavailable) -> must call fatal_write, NOT record_write
  bool ok_fail = T351::Create((VkPhysicalDevice)1, (VkDevice)2, host_mem, 4096, 0xAB, false);
  assert(!ok_fail);
  assert(g_fatal_calls == 1);
  assert(g_record_calls == 0);
  assert(g_last_fatal.find("T351_HOST_IMPORT success=0 step=extension_unavailable") != std::string::npos);

  // 2. Success -> must call record_write (informational), NOT fatal_write; must set va_usage
  bool ok_succ = T351::Create((VkPhysicalDevice)1, (VkDevice)2, host_mem, 4096, 0xAB, true);
  assert(ok_succ);
  assert(g_record_calls == 1);
  assert(g_fatal_calls == 1);
  assert(g_last_record.find("T351_HOST_IMPORT success=1 step=complete") != std::string::npos);
  assert(T351::imported.va_usage == 0xAB);

  // 3. Destroy -> must invoke VA1354::Retire
  T351::Destroy();
  assert(VA1354::retire_calls == 1);
  assert(VA1354::retired_id == 0x1234);
  return 0;
}
''')
    cmd = ["g++", "-std=gnu++20", "-Wall", "-Wextra", "-Werror", "-Wno-missing-field-initializers", "-Wno-misleading-indentation", "-D__SWITCH__", f"-I{t351_dir}", str(t351_cpp), "-o", str(t351_dir / "test_t351")]
    subprocess.check_call(cmd)
    subprocess.check_call([str(t351_dir / "test_t351")])
    return {"status": "PASS", "command": cmd}


def run_real_hud_formatter_test(commit: str, test_dir: Path) -> dict:
    # Compile the REAL committed lift_overlay.c with -D__SWITCH__ and minimal stubs
    hud_dir = test_dir / "hud_test"
    hud_dir.mkdir(parents=True, exist_ok=True)
    for rel in (
        "runtime/switch/source/lift_overlay.c",
        "runtime/switch/source/lift_overlay.h",
        "runtime/switch/source/lift_instrumentation.h",
        "runtime/switch/source/lift_session.h",
    ):
        (hud_dir / Path(rel).name).write_bytes(git_show(commit, rel))

    (hud_dir / "switch.h").write_text(r'''#pragma once
#include <stdint.h>
typedef int64_t s64;
typedef uint32_t u32;
typedef int32_t s32;
typedef uint32_t Result;
#define R_SUCCEEDED(x) ((x)==0)
#define AppletOperationMode_Console 1
#define TsLocation_Internal 0
static inline void svcSleepThread(s64 ns) { (void)ns; }
static inline unsigned fsdevCommitDevice(const char* d) { (void)d; return 0u; }
static inline int appletGetOperationMode(void) { return 0; }
static inline Result psmInitialize(void) { return 1; }
static inline Result psmGetBatteryChargePercentage(u32* p) { (void)p; return 1; }
static inline void psmExit(void) {}
static inline Result tsInitialize(void) { return 1; }
static inline Result tsGetTemperatureMilliC(int loc, s32* p) { (void)loc; (void)p; return 1; }
static inline void tsExit(void) {}
''')

    hud_test_c = hud_dir / "test_hud_real.c"
    hud_test_c.write_text(r'''#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include "lift_overlay.h"
#include "lift_instrumentation.h"

static const char* g_status = "ARMED";
static const char* g_reason = "NONE";
static const char* g_mark = "WAIT";

const char* pf_switch_status(void) { return g_status; }
const char* pf_switch_reason(void) { return g_reason; }
const char* pf_switch_mark_result(void) { return g_mark; }
int pf_switch_mark(unsigned id, uint64_t ns) { (void)id; (void)ns; return 0; }

int lift_session_path(char* out, size_t cap, const char* name) { (void)out; (void)cap; (void)name; return 0; }
void lift_session_log_line(const char* line) { (void)line; }
void lift_perf_clock_format(char* dst, size_t n) { snprintf(dst, n, "clk_cpu_mhz=1020 clk_gpu_mhz=307 clk_emc_mhz=1600 clk_rc=0x0"); }
uint64_t lift_overlay_clk_gpu_mhz(void) { return 307; }

extern void lift_overlay_runtime_init(void);
extern uint32_t lift_overlay_runtime_input(uint32_t b, uint64_t now);
extern void lift_overlay_get_hud_lines(char* dst, size_t n);

static void check_contains(const char* buf, const char* expected) {
  if (!strstr(buf, expected)) {
    fprintf(stderr, "FAIL: expected '%s' in HUD:\n---\n%s\n---\n", expected, buf);
    assert(0);
  }
}

int main(void) {
  char buf[2048];
  lift_overlay_runtime_init();

  // 1. Default boot: menu closed, HUD basic (mode=1), before FPS window (frame=0)
  lift_overlay_get_hud_lines(buf, sizeof(buf));
  check_contains(buf, "preparando ventana");
  check_contains(buf, "PF ARMED NONE mark=WAIT");

  // 2. Light instrumentation mode (light=1), menu closed, HUD basic, before FPS window
  lift_instrumentation_set(1);
  g_status = "RUN"; g_reason = "START"; g_mark = "ACCEPT";
  lift_overlay_get_hud_lines(buf, sizeof(buf));
  check_contains(buf, "PF RUN START mark=ACCEPT");

  // 3. Open menu (ZL+ZR+MINUS held 1s), switch HUD mode from 1 (Basico) -> 0 (Oculto) with LEFT, close menu with B
  uint32_t chord = OVERLAY_ZL | OVERLAY_ZR | OVERLAY_MINUS;
  lift_overlay_runtime_input(chord, 1000000000ull);
  lift_overlay_runtime_input(chord, 2100000000ull); // opens menu, selected=0 (Monitor)
  lift_overlay_runtime_input(0, 2200000000ull);
  lift_overlay_runtime_input(OVERLAY_LEFT, 2300000000ull); // mode 1 -> 0 (Oculto)
  lift_overlay_runtime_input(0, 2400000000ull);
  // Check menu open in light mode before FPS window
  g_status = "PART"; g_reason = "FATAL"; g_mark = "REJECT";
  lift_overlay_get_hud_lines(buf, sizeof(buf));
  check_contains(buf, "Menu rapido");
  check_contains(buf, "PF PART FATAL mark=REJECT");

  // Close menu with B -> now menu closed (open=0), HUD hidden (mode=0), light mode, before FPS window
  lift_overlay_runtime_input(OVERLAY_B, 2500000000ull);
  lift_overlay_runtime_input(0, 2600000000ull);
  assert(!lift_overlay_is_open());
  assert(lift_overlay_hud_mode() == 0);
  lift_overlay_get_hud_lines(buf, sizeof(buf));
  check_contains(buf, "PF PART FATAL mark=REJECT");

  // 4. Verify all required states/reasons/marks when HUD hidden & menu closed
  const char* states[] = {"ARMED", "RUN", "DONE", "PART", "FAIL"};
  const char* reasons[] = {"NONE", "FATAL", "START", "STOP", "IO", "LIMIT"};
  const char* marks[] = {"WAIT", "PENDING", "ACCEPT", "REJECT"};
  for (size_t i = 0; i < 5; ++i) {
    g_status = states[i];
    g_reason = reasons[i];
    g_mark = marks[i % 4];
    lift_overlay_get_hud_lines(buf, sizeof(buf));
    char exp[64];
    snprintf(exp, sizeof(exp), "PF %s %s mark=%s", g_status, g_reason, g_mark);
    check_contains(buf, exp);
  }
  return 0;
}
''')
    cmd = [
        "gcc", "-std=gnu11", "-Wall", "-Wextra", "-D__SWITCH__", "-D_GNU_SOURCE",
        f"-I{hud_dir}", str(hud_test_c), str(hud_dir / "lift_overlay.c"),
        "-o", str(hud_dir / "test_hud_real"),
    ]
    subprocess.check_call(cmd)
    subprocess.check_call([str(hud_dir / "test_hud_real")])
    return {"status": "PASS", "command": cmd}


def check_compiled_switch_object() -> dict:
    obj = OUT_DIR / "src__video_core__buffer_cache__buffer_cache-t1662.cpp.o"
    nm_out = subprocess.check_output([NM, "-u", str(obj)], text=True)
    undefs = [line.split()[-1] for line in nm_out.splitlines() if line.strip()]
    assert "lift_session_record_write" in undefs, "Missing unmangled C symbol lift_session_record_write!"
    assert "lift_session_fatal_write" in undefs, "Missing unmangled C symbol lift_session_fatal_write!"
    mangled = [s for s in undefs if "lift_session_record_write" in s and s != "lift_session_record_write"]
    assert not mangled, f"Found mangled C++ symbol: {mangled}"

    # Inspect disassembly of T351::Create lambda to confirm both record_write and fatal_write are referenced
    dis = subprocess.check_output([OBJDUMP, "-drC", str(obj)], text=True)
    # Find lambda section
    in_lambda = False
    lambda_lines = []
    for line in dis.splitlines():
        if "T351::Create" in line and "lambda" in line and ">:" in line:
            in_lambda = True
        elif in_lambda and line.startswith("0000000000000000 <"):
            break
        if in_lambda:
            lambda_lines.append(line)
    lambda_txt = "\n".join(lambda_lines)
    assert "lift_session_record_write" in lambda_txt, "T351::Create lambda does not reference lift_session_record_write!"
    assert "lift_session_fatal_write" in lambda_txt, "T351::Create lambda does not reference lift_session_fatal_write!"

    return {
        "status": "PASS",
        "object": str(obj),
        "has_unmangled_lift_session_record_write": True,
        "has_unmangled_lift_session_fatal_write": True,
        "mangled_record_write_symbols": mangled,
        "lambda_references_both_sinks": True,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--commit", required=True)
    args = ap.parse_args()
    commit = subprocess.check_output(["git", f"--git-dir={REPO_GIT}", "rev-parse", args.commit], text=True).strip()

    test_dir = BUILD_DIR / "tests"
    test_dir.mkdir(parents=True, exist_ok=True)

    res = {
        "task": "T1662",
        "commit": commit,
        "capture_and_sink_tests": run_capture_and_sink_tests(commit, test_dir),
        "t351_routing_host_test": run_t351_routing_test(commit, test_dir),
        "real_hud_formatter_host_test": run_real_hud_formatter_test(commit, test_dir),
        "switch_buffer_cache_object_check": check_compiled_switch_object(),
        "inherited_objects": "conservados por hash, sin acreditar",
        "linked_nro_or_isa": "NOT_RUN_PENDING_E2",
    }
    (OUT_DIR / "t1662-checks.json").write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps({
        "status": "ALL_DIRECTED_CHECKS_PASS",
        "commit": commit,
        "capture_and_sink": res["capture_and_sink_tests"]["status"],
        "t351_routing": res["t351_routing_host_test"]["status"],
        "real_hud_formatter": res["real_hud_formatter_host_test"]["status"],
        "switch_object": res["switch_buffer_cache_object_check"]["status"],
    }, indent=2))


if __name__ == "__main__":
    main()
