#include <cstddef>
#include "shader_recompiler/specialization.h"
extern "C" {
char compute_stage_plus_one[static_cast<unsigned>(Shader::Stage::Compute)+1];
char compute_logical_plus_one[static_cast<unsigned>(Shader::LogicalStage::Compute)+1];
char runtime_bytes[sizeof(Shader::RuntimeInfo)];
char bindings_bytes[sizeof(Shader::Backend::Bindings)];
char vertex_bytes[sizeof(Shader::VsAttribSpecialization)];
char buffer_bytes[sizeof(Shader::BufferSpecialization)];
char image_bytes[sizeof(Shader::ImageSpecialization)];
char fmask_bytes[sizeof(Shader::FMaskSpecialization)];
char sampler_bytes[sizeof(Shader::SamplerSpecialization)];
char fetch_attribute_bytes[sizeof(Shader::Gcn::VertexAttribute)];
char info_bytes[sizeof(Shader::InfoPersistent)];
char info_hash_offset_plus_one[offsetof(Shader::InfoPersistent, pgm_hash)+1];
char info_stage_offset_plus_one[offsetof(Shader::InfoPersistent, stage)+1];
char info_logical_stage_offset_plus_one[offsetof(Shader::InfoPersistent, l_stage)+1];
char info_mask_offset_plus_one[offsetof(Shader::InfoPersistent, ud_mask)+1];
}
