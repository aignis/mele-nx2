#!/bin/bash
# Generate the files FEXCore's CMake would generate (IR defines, config values).
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"

mkdir -p "$GEN/include/FEXCore/IR" "$GEN/include/FEXCore/Config" "$GEN/generated/Config"
S="$FEX_SRC/FEXCore/Source"
sed -e 's|@CMAKE_INSTALL_FULL_LIBDIR@|/switch/fexcore|g' -e 's|@CMAKE_INSTALL_PREFIX@|/switch/fexcore|g' \
  "$S/Interface/Config/Config.json.in" > "$GEN/generated/Config/Config.json"
python3 -I "$FEX_SRC/FEXCore/Scripts/json_ir_generator.py" "$S/Interface/IR/IR.json" \
  "$GEN/include/FEXCore/IR/IRDefines.inc" "$GEN/include/FEXCore/IR/IRDefines_Dispatch.inc"
python3 -I "$FEX_SRC/FEXCore/Scripts/config_generator.py" "$GEN/generated/Config/Config.json" \
  "$GEN/include/FEXCore/Config/ConfigValues.inl" "$GEN/generated/FEX.1" "$GEN/include/FEXCore/Config/ConfigOptions.inl"
ls "$GEN/include/FEXCore/IR" "$GEN/include/FEXCore/Config"

# git_version.h (FEXCore/CMakeLists.txt configure_file). Pinned to the base SHA of this port.
BASE_SHA="${FEX_BASE_SHA:-957754da7c8a80cc77b1956b62fc957a25664d23}"
ARR="$(echo "$BASE_SHA" | sed -E 's/(..)/0x\1, /g; s/, $//')"
sed -e "s|@GIT_HASH_ARRAY@|$ARR|" -e "s|@GIT_DESCRIBE_STRING@|FEX-horizon-${BASE_SHA:0:8}|" \
  "$FEX_SRC/FEXCore/include/git_version.h.in" > "$GEN/generated/git_version.h"
echo "wrote $GEN/generated/git_version.h"
