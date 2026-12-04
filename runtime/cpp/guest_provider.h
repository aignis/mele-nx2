// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
namespace lift_cpp {
// IDs in SCE symbol strings are file-local: match resolved module/library names.
struct GuestSymbol {const char *nid,*module,*library;unsigned version;};
struct GuestExport {GuestSymbol identity;uint64_t entry;};
inline bool resolve_guest_export(const GuestSymbol &imported,const GuestExport *exports,size_t count,uint64_t &entry){
 if(!imported.nid||!imported.module||!imported.library)return false;
 size_t matches=0;uint64_t found=0;
 for(size_t i=0;i<count;i++){const auto &s=exports[i].identity;
  if(s.nid&&s.module&&s.library&&s.version==imported.version&&!strcmp(s.nid,imported.nid)&&!strcmp(s.module,imported.module)&&!strcmp(s.library,imported.library)){found=exports[i].entry;matches++;}}
 if(matches!=1)return false;entry=found;return true;
}
struct GuestImport {uint64_t site;GuestSymbol identity;};
enum class GuestLinkResult { NotImport, Resolved, Unresolved };
inline GuestLinkResult link_guest_import(uint64_t &pc,const GuestImport *imports,size_t ni,const GuestExport *exports,size_t ne){
 const GuestImport *found=nullptr;
 for(size_t i=0;i<ni;i++)if(imports[i].site==pc){if(found)return GuestLinkResult::Unresolved;found=imports+i;}
 if(!found)return GuestLinkResult::NotImport;
 uint64_t target;if(!resolve_guest_export(found->identity,exports,ne,target))return GuestLinkResult::Unresolved;
 pc=target;return GuestLinkResult::Resolved;
}
// Caller schedules the returned PC as guest code, outside the HLE result path.
}
