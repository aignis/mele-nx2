"""Validate reuse of the uniform T73 Switch bank; no physical acceptance claim."""
from pathlib import Path
import hashlib, json, subprocess
r=Path(__file__).resolve().parents[2];bank=r/"out/t73/library"
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((bank/"receipt.json").read_text())
archive=bank/"libshadps4_videocore_sw2.a"
assert sha(archive)==receipt["sha256"]
checks=[]
for relative in ["video_core/cache_storage.cpp","video_core/renderer_vulkan/vk_pipeline_cache.cpp","video_core/renderer_vulkan/vk_pipeline_serialization.cpp"]:
 source=r/"renderer/switch_videocore/nro32/src"/relative
 snapshot=bank/"tree"/relative
 assert source.read_bytes()==snapshot.read_bytes()
 name="src__"+relative.replace("/","__")+".o"
 assert name in receipt["rebuilt"]
 command=json.loads((bank/(name+".json")).read_text())
 assert any("__SWITCH__" in arg for arg in command)
 assert "-MD" in command
 assert (bank/name).stat().st_size>0 and (bank/(name+".d")).stat().st_size>0
 checks.append(dict(source=str(source),sha256=sha(source),object=str(bank/name),object_sha256=sha(bank/name)))
assert len(receipt["rebuilt"])==101
result=dict(status="PASS uniform Switch bank reuse; runtime sources unchanged",archive_sha256=sha(archive),rebuilt_objects=101,checks=checks,
 physical_pending="Current Switch Profile plus completed native generation; exact-hit/translation counts and scene output on target remain unproven")
print(json.dumps(result,indent=2))
