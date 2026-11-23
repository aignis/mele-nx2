# T5: CI dependency authorization gate, 2026-11-23

Goal: full .me1cap -> Liverpool::SubmitGfx -> presented target -> PNG.
Half-day Linux deadline starts with this official T5 change; if unsuccessful,
report Windows relocation fallback. No more synthetic component banks.

Source revision: f952ac205b8b31f52e47c37a15e0b22b9558f2aa.
Read local .github/workflows/build.yml at that revision. linux-sdl uses
clang-19/clang++-19, mold and Ubuntu 24.04. Linux test job uses clang/clang++
with -stdlib=libc++ and libc++-dev/libc++abi-dev. The release job does not itself
set -stdlib=libc++; T5 explicitly requests it. Use versioned libc++-19-dev and
libc++abi-19-dev to match clang-19, rather than claiming this exact combination
is written in one CI job. Include release and Linux test dependency union,
ccache launcher and pkg-config build discovery. Formatting/packaging-only
clang-format and macOS tooling excluded. clang-19 packages are already candidates
in configured Ubuntu repositories; no repository/key change is currently needed.

Ubuntu WSL is 24.04.1, /home/icasula is ext4. No clang++ exists currently.
cmake, ninja-build, git, wget, ca-certificates and uuid-dev are installed.
UUID was installed earlier under explicit authorization; do not reinstall it.

Missing explicit packages (25):
clang-19 libc++-19-dev libc++abi-19-dev mold build-essential libx11-dev libxext-dev libwayland-dev libdecor-0-dev libxkbcommon-dev libglfw3-dev libgles2-mesa-dev libfuse2 libasound2-dev libpulse-dev libopenal-dev libudev-dev libxcursor-dev libxi-dev libxss-dev libxtst-dev libxrandr-dev libxfixes-dev ccache pkg-config

Single simulated command (remove only -s after authorization):
wsl -d Ubuntu -- sudo apt-get -s install clang-19 libc++-19-dev libc++abi-19-dev mold build-essential libx11-dev libxext-dev libwayland-dev libdecor-0-dev libxkbcommon-dev libglfw3-dev libgles2-mesa-dev libfuse2 libasound2-dev libpulse-dev libopenal-dev libudev-dev libxcursor-dev libxi-dev libxss-dev libxtst-dev libxrandr-dev libxfixes-dev ccache pkg-config

Simulation exit 0: 22 upgraded, 125 newly installed, 0 removed, 74 not upgraded.
Full resolved Inst/version list is in out/e3-t5-ci-audit/simulation.log.
The CI spelling libfuse2 is resolved by apt to libfuse2t64.
No package or repository changes performed for T5. Authorization pending.

Hygiene: none of the ten dirty files in the shared root was identified as
E3 work; left all untouched. E3 worktree was clean and origin matched f1c7556.
Old GCC13/DrvFS build is stopped (log says interrupted by user), no active
cmake/ninja/cc1plus. Original build and logs preserved; do not resume it.
New ext4 checkout/build must start from pristine upstream, not copy the prior
logging/include/libpng/protoc compatibility edits. No new upstream compiler
workarounds allowed. Dependency audit evidence is out/e3-t5-ci-audit.

### T5 installation and clean ext4 build started

The authorized 25-package command completed with exit 0; all 25 explicit
packages show install ok installed. Logs in out/e3-t5-ci-audit/install*. sudo -n
required a password, so the same approved package list was installed through
WSL root, as earlier. No repository/key change or apt update was performed.

Fresh canonical clone in /home/icasula/e3-t5-f952-20261123/upstream at f952ac20.
The old shared clone failed because its alternates contained a CR; preserved.
The initial all-platform submodule recursion was stopped while fetching Apple
Mesa. Linux submodules were then checked out at their fixed revisions; no
compiler compatibility patches copied. Apple-only directories are excluded
from the build and may retain interrupted checkout status. Top-level sources
and the required Linux submodules are pristine. Logs are under that ext4 root.

Configure exited 0 in 124.4 seconds using clang-19/clang++-19, -stdlib=libc++,
mold and ccache. Stock shadps4 build active, parallel 6, all sources/objects on
ext4. This is not a completed replay or screenshot. Goal remains full .me1cap.
Presented target for flip_2268 is buffer0=0x55c20000, 1920x1080 pitch1920,
VideoOut format0x80000000, as recorded in the source qemu.log (RegisterBuffers
and SubmitFlip 2268), not inferred from the final PM4 color-buffer register.
