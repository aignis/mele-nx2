const int poison = std::stoi(std::getenv("T1110_SEED"));
auto seed_capacity = [&](auto& list) {
    require(list.empty(), "resource already active before translation");
    std::memset(list.data(), poison, list.capacity() * sizeof(list[0]));
};
seed_capacity(info.buffers);
seed_capacity(info.images);
seed_capacity(info.samplers);
seed_capacity(info.fmasks);
const size_t tail = offsetof(Shader::InfoPersistent, uses_dma) + sizeof(info.uses_dma);
std::memset(info_storage + tail, poison, sizeof(Shader::InfoPersistent) - tail);
