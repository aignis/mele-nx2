// SPDX-License-Identifier: GPL-2.0-or-later
// Canonical definitions included inside namespace Shader in every platform branch.
void PersistentSrtInfo::Serialize(Serialization::Archive& ar) const {
 const std::vector<u32> empty_program{0}; // No extended userdata still ends explicitly.
 const auto& words=program.empty()?empty_program:program;
 if(!SrtWire::Valid(flattened_bufsize_dw,words))throw std::runtime_error("Invalid SRT program");
 std::vector<u8> bytes;bytes.reserve(16+words.size()*4);
 SrtWire::Append32(bytes,SrtWire::Tag);SrtWire::Append32(bytes,SrtWire::Version);
 SrtWire::Append32(bytes,flattened_bufsize_dw);SrtWire::Append32(bytes,u32(words.size()));
 for(auto word:words)SrtWire::Append32(bytes,word);
 Serialization::Writer{ar}.Write(bytes.data(),bytes.size());
}
bool PersistentSrtInfo::Deserialize(Serialization::Archive& ar) {
 const size_t remaining=ar.RemainingBytes();if(remaining<16)return false;
 const auto* ptr=ar.CurrPtr();
 if(SrtWire::Read32(ptr)!=SrtWire::Tag || SrtWire::Read32(ptr+4)!=SrtWire::Version)return false;
 const auto flat=SrtWire::Read32(ptr+8),count=SrtWire::Read32(ptr+12);
 if(flat<16 || flat>SrtWire::MaxFlat || !count || count>SrtWire::MaxWords || count>(remaining-16)/4)return false;
 std::vector<u32> words;words.reserve(count);
 for(u32 i=0;i<count;++i)words.push_back(SrtWire::Read32(ptr+16+size_t(i)*4));
 if(!SrtWire::Valid(flat,words))return false;
 // Publication only after complete validation. Rejected input changes neither object nor cursor.
 ar.Advance(16+size_t(count)*4);
 program=std::move(words);flattened_bufsize_dw=flat;walker_func=nullptr;walker_func_size=0;
 return true;
}
