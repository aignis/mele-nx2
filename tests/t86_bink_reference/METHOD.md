# T86: official RAD comparison

Official public Linux player 2026.11 from https://www.radgametools.com/bnkdown.htm
(download https://www.radgametools.com/down/Bink/BinkLinuxPlayer.7z).
The SDK is not needed for this RGB measurement. Native YUV export is not
provided by this player's command line. No native RAD YUV values are claimed.

Run `python3 run.py /home/icasula/FRESH_BANK /absolute/path/GLO_Relay_LOAD.bik`.
Requires Ubuntu clang-19, apt package download, Xvfb, libX11 and Mesa OpenGL.
All downloaded binaries stay outside Git. The LD_PRELOAD hook wraps dlsym and
GL function lookup, samples the CPU RGB upload before scaling/presentation,
and stops after the third upload. It publishes no image or memory payload.
Only four RGBA samples and an FNV64 identity per upload are logged. That hash
is a continuity check, not a cryptographic identity. Whole asset/player/archive
SHA256 values are in results/comparison.json.

The unmodified original asset is opened from its start. At uploads 1/2/3 the
observed Bink public prefix is Width2880, Height1620, Frames399,
FrameNum2/3/4, LastFrameNum1/2/3, rate10000000/333333. Thus upload2 is the
requested one-based frame2, zero-based index1, PTS0.0333333s. Two independent
runs reproduce all three upload hashes and samples. Prefix scanning reads
only process-local readable/writable mappings and prints selected fields.
The private object's address is not an ABI contract. Separate temporary
one/two/three/four-frame header truncation controls yielded 0/1/2/3 uploads,
respectively; the production comparison uses the complete unmodified asset.

GL format BGRA + UNSIGNED_INT_8_8_8_8_REV on little endian gives bytes B,G,R,A.
UNPACK_ROW_LENGTH=2880, alignment=1, pixel-unpack-buffer=0 were queried at
all measured uploads. No row padding or screen resize affects coordinates.
Centers are (1072,112) for303 and (1040,112) for302, chroma (536,56)/(520,56).
Both are in the visible1620 rows; GPU Y1632/UV816 are cropped as in T80.
GPU channels are V,U, confirmed by the captured draw matrix in T80.
The extra two logged points use x1062/1030 at y112, not T80's y96 samples.

Both KB2j and GPU native YUV are converted with the SAME full-range BT.601
matrix and chroma center128, then clamped to0..255; no RGB-to-YUV inversion
is used. `compare.py results/comparison.json` checks this calculation.
Native YUV center values come from T80's retained exact2.yuv and d16/d17
readbacks, whose SHA256 identities are published by T80. RAD RGB is measured
at the same exact coordinates. Floating results preserve the chosen matrix;
rounding to8-bit would introduce at most0.5 per channel with nearest rounding.
RAD's internal matrix, rounding and chroma reconstruction are not controlled,
so this is not a claim of bit-exact equivalence or a total error bound of0.5.
The observed maximum KB2j-to-RAD difference is3 RGB levels at303 and1.544 at302.
The missing KB2j in-loop filter and RAD conversion can contribute to those
small differences; their individual contributions are not isolated.

RAD independently confirms dark near-neutral pixels in both centers, unlike
the green RGB resulting from the replay's zero YUV at303. This confirms the
center discrepancy against an official implementation, without identifying
the first erroneous coefficient/shader operation or proving whole-frame
correctness. No fix, NRO, image, video, raw plane or proprietary binary is
published. Native RAD YUV would require a documented SDK framebuffer API
and access to the licensed Linux Bink2 SDK; it is not needed for this result.
