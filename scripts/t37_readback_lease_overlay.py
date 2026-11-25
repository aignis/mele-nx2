# SPDX-License-Identifier: GPL-3.0-or-later
"""Acquire byte ownership before download recording and retain it through copy.
Raw translated stores require the matching runtime lease contract; this alone
cannot serialize an uninstrumented guest store.
"""
import shutil

def generate(root,upstream,project):
    shutil.copy2(project/'runtime/switch/source/lift_vc_memory_lease.h',root/'include/lift_vc_memory_lease.h')
    p=root/'src/video_core/buffer_cache/buffer_cache.cpp'
    text=p.read_text()
    (root/'t37-baseline-buffer-cache.cpp').write_text(text)
    needle='    const auto [download, offset] = download_buffer.Map(total_size_bytes);'
    assert needle in text
    text=text.replace(needle,'    T8::GuestWriteLease lease(device_addr, size);\n'+needle)
    needle='    const auto write_data = [&]() {'
    assert needle in text
    text=text.replace(needle,'    const VAddr buffer_addr = buffer.CpuAddr();\n    auto write_data = [this, copies = std::move(copies), buffer_addr, offset, download, device_addr, size, lease = std::move(lease)] {')
    text=text.replace('const VAddr copy_device_addr = buffer.CpuAddr() + copy.srcOffset;','const VAddr copy_device_addr = buffer_addr + copy.srcOffset;')
    block='''    if constexpr (async) {
        scheduler.DeferOperation(write_data);
    } else {
        scheduler.Finish();
        write_data();
    }'''
    assert block in text
    text=text.replace(block,'''    // Guest writes may resume only after this leased transaction retires.
    // Keep async entry points synchronous until a pending-copy protocol is integrated.
    scheduler.Finish();
    write_data();''')
    p.write_text('#include "t8_guest_write_lease.h"\n'+text)
    p=root/'src/video_core/texture_cache/texture_cache.cpp'
    text=p.read_text()
    needle='void TextureCache::DownloadImageMemory(ImageId image_id, bool sync) {'
    assert needle in text
    text=text.replace(needle,needle+'\n    sync = true; // No pending guest copy may outlive its ownership transaction.')
    needle='    const auto [download, offset] = download_buffer.Map(download_size);';assert needle in text
    text=text.replace(needle,'    T8::GuestWriteLease lease(image.info.guest_address, download_size);\n'+needle)
    needle='[this, device_addr = image.info.guest_address, download, download_size] {';assert needle in text
    text=text.replace(needle,'[this, device_addr = image.info.guest_address, download, download_size, lease = std::move(lease)] {')
    p.write_text('#include "t8_guest_write_lease.h"\n'+text)
