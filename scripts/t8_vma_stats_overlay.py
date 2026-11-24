"""Bound only vmaBuildStatsString's temporary CPU allocations; no GPU allocator policy."""
from pathlib import Path

def generate_header(upstream: Path, destination: Path, project: Path):
    source=upstream.read_text()
    # Exact anchored API implementation and private JSON writer changes.
    begin=source.rindex('VMA_CALL_PRE void VMA_CALL_POST vmaBuildStatsString(')
    end=source.index('VMA_CALL_PRE void VMA_CALL_POST vmaFreeStatsString(',begin)
    original=source[begin:end]
    old='    VmaStringBuilder sb(allocator->GetAllocationCallbacks());'
    assert original.count(old)==1
    body=original.replace(old,'''    *ppStatsString = VMA_NULL;
    try {
    T8VmaStatsBudget budget{allocator->GetAllocationCallbacks()};
    VkAllocationCallbacks callbacks{};
    callbacks.pUserData=&budget;callbacks.pfnAllocation=T8VmaStatsAllocate;callbacks.pfnFree=T8VmaStatsFree;
    VmaStringBuilder sb(&callbacks);''')
    old='        VmaJsonWriter json(allocator->GetAllocationCallbacks(), sb);'
    assert body.count(old)==1;body=body.replace(old,'        VmaJsonWriter json(&callbacks, sb, true);')
    old='    *ppStatsString = VmaCreateStringCopy(allocator->GetAllocationCallbacks(), sb.GetData(), sb.GetLength());'
    assert body.count(old)==1
    body=body.replace(old,'''    if(sb.GetLength()>T8_VMA_STATS_STRING_LIMIT)throw std::bad_alloc();
    const auto* owner=allocator->GetAllocationCallbacks();
    void* storage=owner&&owner->pfnAllocation?
        owner->pfnAllocation(owner->pUserData,sb.GetLength()+1,alignof(char),VK_SYSTEM_ALLOCATION_SCOPE_OBJECT):
        VMA_SYSTEM_ALIGNED_MALLOC(sb.GetLength()+1,alignof(char));
    if(!storage)throw std::bad_alloc();
    char* output=static_cast<char*>(storage);memcpy(output,sb.GetData(),sb.GetLength());output[sb.GetLength()]='\\0';
    *ppStatsString=output;
    } catch(...) { *ppStatsString=VMA_NULL; }''')
    helper=(project/'renderer/switch_videocore/diagnostics/t8_vma_stats_budget.inc').read_text()
    source=source[:begin]+helper+'\n'+body+source[end:]
    # TLSF's detailed-map list must use the same bounded stats callbacks.
    marker='class VmaJsonWriter\n'
    assert source.count(marker)==1
    a=source.index(marker);b=source.index('\n};',a)
    declaration=source[a:b]
    anchor='public:\n'
    assert declaration.count(anchor)==1
    declaration=declaration.replace(anchor,anchor+'    const VkAllocationCallbacks* T8StatsCallbacks() const { return m_T8StatsCallbacks; }\n',1)
    # Discover the actual constructor initializer below before replacing it.
    assert 'm_SB' in declaration
    declaration=declaration.replace('private:\n','private:\n    const VkAllocationCallbacks* m_T8StatsCallbacks;\n    bool m_T8SkipAssertions;\n',1)
    declaration=declaration.replace('VmaStringBuilder& sb);','VmaStringBuilder& sb, bool tolerateUnwind = false);')
    source=source[:a]+declaration+source[b:]
    marker='VmaJsonWriter::VmaJsonWriter('
    a=source.index(marker);b=source.index('\n}',a)
    constructor=source[a:b]
    assert ': m_SB' in constructor
    constructor=constructor.replace('VmaStringBuilder& sb)','VmaStringBuilder& sb, bool tolerateUnwind)')
    constructor=constructor.replace(': m_SB',': m_T8StatsCallbacks(pAllocationCallbacks), m_T8SkipAssertions(tolerateUnwind), m_SB',1)
    source=source[:a]+constructor+source[b:]
    old='''VmaJsonWriter::~VmaJsonWriter()
{
    VMA_ASSERT(!m_InsideString);
    VMA_ASSERT(m_Stack.empty());
}'''
    new='''VmaJsonWriter::~VmaJsonWriter()
{
    // Bounded stats may unwind in the middle of an object; its vector still frees.
    if(!m_T8SkipAssertions) { VMA_ASSERT(!m_InsideString); VMA_ASSERT(m_Stack.empty()); }
}'''
    assert source.count(old)==1;source=source.replace(old,new)
    marker='void VmaBlockMetadata_TLSF::PrintDetailedMap('
    a=source.index(marker);b=source.index('\n}',a)
    function=source[a:b]
    old='VmaStlAllocator<Block*> allocator(GetAllocationCallbacks());'
    assert function.count(old)==1;function=function.replace(old,'VmaStlAllocator<Block*> allocator(json.T8StatsCallbacks());')
    source=source[:a]+function+source[b:]
    destination.parent.mkdir(parents=True,exist_ok=True);destination.write_text(source)
