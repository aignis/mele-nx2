"""Audit the exact104 robustness2 baseline before defining candidate 115 C.

Run in WSL with --out /home/icasula/e3-115/audit. Rebuilds the original
device object and compares it byte for byte with the sealed base archive.
Does not patch sources, link an NRO, or touch any other candidate.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

BASE = Path('/home/icasula/e3-t964-graphics72-import/out/t964')
ARCHIVE = BASE / 'libshadps4_videocore_sw2.a'
EXPECTED = 'e1cd06ea352e1a3db737113b9d58d9a149d66be18b1425ad254f55fabf35a145'
PREFIX = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
MEMBER = 'src__video_core__renderer_vulkan__vk_instance.cpp.o'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    assert sha(ARCHIVE) == EXPECTED
    plan = json.loads(Path('/mnt/v/masseffect/me1-sw2/out/lto84/plan.json').read_text())
    row = next(row for row in plan if row['member'] == MEMBER)
    command = row['original_command'].copy()
    source = Path(command[command.index('-c') + 1])
    original = source.read_text()
    # Only the Switch body matters; the second body belongs to the host branch.
    switch = original.split('\n#else\n// SPDX-', 1)[0]
    checks = {
        'extension_required': 'add_extension(VK_EXT_ROBUSTNESS_2_EXTENSION_NAME)' in switch,
        'buffer_support_required': 'ASSERT_MSG(robustness2_features.robustBufferAccess2,' in switch,
        'image_support_required': 'ASSERT_MSG(robustness2_features.robustImageAccess2,' in switch,
        'buffer_enabled': '.robustBufferAccess2 = true,' in switch,
        'image_enabled': '.robustImageAccess2 = true,' in switch,
        'null_descriptor_enabled': '.nullDescriptor = true,' in switch,
        'feature_not_unlinked': 'unlink<vk::PhysicalDeviceRobustness2FeaturesEXT>' not in switch,
        'chain_passed_to_device': 'physical_device.createDeviceUnique(device_chain.get())' in switch,
    }
    assert all(checks.values()), checks
    command[command.index('-o') + 1] = str(out / 'control.o')
    command[command.index('-MF') + 1] = str(out / 'control.d')
    with (out / 'compile.log').open('w') as log:
        subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
    with (out / 'archive.o').open('wb') as target:
        subprocess.run([PREFIX + 'ar', 'p', str(ARCHIVE), MEMBER], check=True, stdout=target)
    assert sha(out / 'control.o') == sha(out / 'archive.o') == row['native_sha256']
    (out / 'vk_instance.exact104.cpp').write_text(original)
    (out / 'receipt.json').write_text(json.dumps({
        'candidate': '115 (retirada, barreras y robustez)',
        'archive': str(ARCHIVE), 'archive_sha256': EXPECTED,
        'member': MEMBER, 'object_sha256': sha(out / 'control.o'),
        'source': str(source), 'source_sha256': sha(source),
        'command': command, 'checks': checks,
        'conclusion': 'Exact104 already requires and enables buffer and image robustness2. '
                      'C OFF preserving baseline cannot disable them; C ON enabling them is redundant.',
        'limitations': 'Source/object identity only. No new Horizon support or performance claim.',
    }, indent=2) + '\n')
    print('PASS exact104 object identity; robustness2 buffer/image already required and enabled')


if __name__ == '__main__':
    main()
