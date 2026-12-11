Fetch guest address fix from 628346e3

Actual overlay GetFetchShaderCode + ParseFetchShader host test PASS with a relocated 4 GiB arena and fetch address 0x5aeec000, S_SETPC_B64 terminal. Null, unmapped, unaligned, out-of-arena addresses and truncated SGPR pair rejected. Uses actual decoder and format tables; only logging/thread/assert host support supplied.

Audit: info.h ReadUdReg/tessellation uses SrtSafeRead, SRT pointer stack uses guest offsets. Shader register Code uses GuestCast; ShaderParams::Base uses GuestOffset. vk_pipeline_cache consumes these APIs; vk_rasterizer buffer base already GuestCast. Liverpool reinterpret casts consume host command/header spans or queue state; indirect guest addresses use translated PM4 accessors. No equivalent untranslated guest dereference found in this scoped review. This does not establish a complete audit of all upstream subsystems.

Only archive member changed: src__shader_recompiler__frontend__fetch_shader.cpp.o (all other member contents compared byte-for-byte against accepted TLS archive).
185 members: 0 hardware TLS MRS; 0 forbidden instructions. Whole-archive bank links, nm -u empty.

Reproduce in WSL ext4 with scripts/t8b_verify_fetchfix.py ~/NEW_DIRECTORY; relies on accepted T8 and TLS build inputs. Build/test logs retained in ~/e3-t8b-fetchfix-20261123. Upstream and prior accepted objects/artifacts untouched. No hardware execution claimed.
