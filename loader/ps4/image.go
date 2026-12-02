package ps4

import (
	"encoding/binary"
	"fmt"
)

// Relocation types (System V x86-64 subset PS4 uses).
const (
	relNone      = 0
	rel64        = 1
	relGlobDat   = 6
	relJumpSlot  = 7
	relRelative  = 8
	ptSCERelro   = 0x61000010
	ptTLS        = 7
	maxImageSize = 1 << 30
)

// Slot retains the information needed to resolve an imported address later.
// VAddr is a guest offset, never an ARM64 host pointer.
type Slot struct {
	NID    string `json:"nid"`
	Name   string `json:"name"`
	VAddr  uint64 `json:"vaddr"`
	Kind   string `json:"kind"`
	Type   uint32 `json:"type"`
	Symbol uint32 `json:"symbol"`
	Addend int64  `json:"addend"`
}

// Image uses guest base zero: relocated addresses remain guest offsets.
type Image struct {
	Data           []byte
	Base           uint64
	Size           uint64
	RelaTotal      int
	RelativeCount  int
	SymbolRelocs   int
	InternalRelocs int
	JmpRelCount    int
	Slots          []Slot
	Stats          map[string]int
}

func mappedSegment(s Segment) bool         { return s.Type == ptLoad || s.Type == ptSCERelro }
func fits(offset, size, limit uint64) bool { return offset <= limit && size <= limit-offset }

// segmentOffset follows SELF block indirection. Ambiguous same-size blocks
// require canonicalization instead of guessing which block backs a segment.
func (e *Exec) segmentOffset(s Segment) (uint64, error) {
	if s.FileSz == 0 {
		return 0, nil
	}
	off := s.Offset
	if e.IsSELF && s.FileSz != 0 {
		var candidates []Block
		for _, b := range e.Blocks {
			if b.FileSize == s.FileSz {
				candidates = append(candidates, b)
			}
		}
		if len(candidates) != 1 {
			return 0, fmt.Errorf("segment %d: need canonical ELF (SELF backing blocks: %d)", s.Index, len(candidates))
		}
		off = candidates[0].FileOffset
	}
	if !fits(off, s.FileSz, uint64(len(e.Data))) {
		return 0, fmt.Errorf("segment %d: file range is truncated", s.Index)
	}
	return off, nil
}

func (e *Exec) mappedRange(offset, size uint64) bool {
	for _, s := range e.Segments {
		if mappedSegment(s) && offset >= s.VAddr && fits(offset-s.VAddr, size, s.MemSz) {
			return true
		}
	}
	return false
}

// BuildImage maps PT_LOAD and PT_SCE_RELRO, zeroes BSS and applies supported
// relocations. Invalid ranges, missing tables and unsupported types are errors;
// genuine imports are deferred as Slots.
func (e *Exec) BuildImage() (*Image, error) {
	img := &Image{Stats: map[string]int{}}
	var mapped []Segment
	for _, s := range e.Segments {
		if !mappedSegment(s) {
			continue
		}
		if s.FileSz > s.MemSz {
			return nil, fmt.Errorf("segment %d: filesz exceeds memsz", s.Index)
		}
		if !fits(s.VAddr, s.MemSz, maxImageSize) {
			return nil, fmt.Errorf("segment %d: implausible guest image size", s.Index)
		}
		if s.MemSz == 0 {
			continue
		}
		for _, prev := range mapped {
			if s.VAddr < prev.VAddr+prev.MemSz && prev.VAddr < s.VAddr+s.MemSz {
				return nil, fmt.Errorf("mapped segments %d and %d overlap", prev.Index, s.Index)
			}
		}
		if _, err := e.segmentOffset(s); err != nil {
			return nil, err
		}
		mapped = append(mapped, s)
		if end := s.VAddr + s.MemSz; end > img.Size {
			img.Size = end
		}
	}
	if img.Size == 0 {
		return nil, fmt.Errorf("empty guest image")
	}
	img.Data = make([]byte, img.Size)
	for _, s := range mapped {
		if s.FileSz == 0 {
			continue
		}
		off, _ := e.segmentOffset(s) // validated above
		copy(img.Data[s.VAddr:s.VAddr+s.FileSz], e.Data[off:off+s.FileSz])
	}
	if err := e.applyTable(img, dtSCERela, dtSCERelaSz, "reloc64"); err != nil {
		return nil, err
	}
	if err := e.applyTable(img, dtSCEJmpRel, dtSCEPltRelSz, "jmprel"); err != nil {
		return nil, err
	}
	return img, nil
}

// SCE table pointers are offsets inside PT_SCE_DYNLIBDATA. Bound the entire
// table rather than guessing from a sample of its contents.
func (e *Exec) relocationTable(ptr, size uint64) (uint64, error) {
	var found *Segment
	for i := range e.Segments {
		if e.Segments[i].Type == ptSCEDynlib {
			if found != nil {
				return 0, fmt.Errorf("multiple DYNLIBDATA segments")
			}
			found = &e.Segments[i]
		}
	}
	if found == nil || !fits(ptr, size, found.FileSz) {
		return 0, fmt.Errorf("relocation table outside DYNLIBDATA")
	}
	off, err := e.segmentOffset(*found)
	if err != nil {
		return 0, err
	}
	return off + ptr, nil
}

func (e *Exec) applyTable(img *Image, ptrTag, sizeTag int64, kind string) error {
	ptr, size := e.first(ptrTag), e.first(sizeTag)
	if size == 0 {
		if ptr != 0 {
			return fmt.Errorf("%s: missing relocation table size", kind)
		}
		return nil
	}
	if len(e.tags[ptrTag]) != 1 || len(e.tags[sizeTag]) != 1 || size%relEntry != 0 {
		return fmt.Errorf("%s: invalid relocation table tags or size", kind)
	}
	off, err := e.relocationTable(ptr, size)
	if err != nil {
		return fmt.Errorf("%s: %w", kind, err)
	}
	for at := uint64(0); at < size; at += relEntry {
		o := int(off + at)
		relOff, info := le64(e.Data, o), le64(e.Data, o+8)
		addend := int64(le64(e.Data, o+16))
		rtype, sym := uint32(info), uint32(info>>32)
		if kind == "reloc64" {
			img.RelaTotal++
		} else {
			img.JmpRelCount++
		}
		if rtype == relNone {
			continue
		}
		if !e.mappedRange(relOff, 8) {
			return fmt.Errorf("%s[%d]: target 0x%x is not mapped", kind, at/relEntry, relOff)
		}
		switch rtype {
		case relRelative:
			if sym != 0 {
				return fmt.Errorf("%s[%d]: RELATIVE has a symbol", kind, at/relEntry)
			}
			binary.LittleEndian.PutUint64(img.Data[relOff:], uint64(addend))
			img.RelativeCount++
		case rel64, relGlobDat, relJumpSlot:
			nid, shndx, value, ok := e.SymbolInfo(sym)
			if !ok {
				return fmt.Errorf("%s[%d]: invalid symbol %d", kind, at/relEntry, sym)
			}
			if shndx == 0 {
				if len(nid) != 11 || !isNID(nid) {
					return fmt.Errorf("%s[%d]: invalid imported NID %q", kind, at/relEntry, nid)
				}
				img.SymbolRelocs++
				name := e.nameAt(le32(e.Data, e.SymTab+int(sym)*symEntry))
				img.Slots = append(img.Slots, Slot{NID: nid, Name: name, VAddr: relOff, Kind: kind, Type: rtype, Symbol: sym, Addend: addend})
				continue
			}
			// SHN_ABS values are already absolute at base zero. COMMON and XINDEX
			// require allocation or extended metadata that this loader does not support.
			if shndx >= 0xff00 && shndx != 0xfff1 {
				return fmt.Errorf("unsupported symbol section 0x%x", shndx)
			}
			// GLOB_DAT and JUMP_SLOT use S; only R_X86_64_64 uses S+A.
			if rtype == rel64 {
				value += uint64(addend)
			}
			binary.LittleEndian.PutUint64(img.Data[relOff:], value)
			img.InternalRelocs++
		default:
			return fmt.Errorf("%s[%d]: unsupported relocation type %d at 0x%x", kind, at/relEntry, rtype, relOff)
		}
	}
	return nil
}
