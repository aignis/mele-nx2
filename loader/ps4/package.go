package ps4

import (
	"crypto/sha256"
	"encoding/hex"
	"fmt"
)

// Package is a host-side artifact. It does not allocate a guest stack, per-thread
// TLS/TCB, heap or GuestContext, and it does not bind HLE imports.
type Package struct {
	Image    []byte
	TLS      []byte
	Manifest Manifest
}

type Artifact struct {
	File   string `json:"file"`
	Size   uint64 `json:"size"`
	SHA256 string `json:"sha256"`
}

type MappedSegment struct {
	Index      int    `json:"index"`
	Type       uint32 `json:"type"`
	Flags      uint32 `json:"flags"`
	VAddr      uint64 `json:"vaddr"`
	FileSize   uint64 `json:"file_size"`
	MemorySize uint64 `json:"memory_size"`
}

// TLSInfo describes the initialization template, not a live FS base. The runtime
// must create an ABI-compatible TLS/TCB for every thread separately.
type TLSInfo struct {
	Artifact   Artifact `json:"template"`
	VAddr      uint64   `json:"vaddr"`
	MemorySize uint64   `json:"memory_size"`
	Alignment  uint64   `json:"alignment"`
}

type RelocationSummary struct {
	Rela            int `json:"rela"`
	JumpRel         int `json:"jmprel"`
	RelativeApplied int `json:"relative_applied"`
	InternalApplied int `json:"internal_applied"`
	PendingImports  int `json:"pending_imports"`
}

type Manifest struct {
	Format       string            `json:"format"`
	Version      int               `json:"version"`
	SourceSHA256 string            `json:"source_sha256"`
	Addressing   string            `json:"addressing"`
	GuestBase    uint64            `json:"guest_base"`
	Entry        uint64            `json:"entry"`
	Image        Artifact          `json:"image"`
	Segments     []MappedSegment   `json:"segments"`
	TLS          *TLSInfo          `json:"tls"`
	Relocations  RelocationSummary `json:"relocations"`
	Imports      []Slot            `json:"imports"`
}

func digest(b []byte) string {
	h := sha256.Sum256(b)
	return hex.EncodeToString(h[:])
}

// BuildPackage consumes a canonical PS4 x86-64 ELF. Keeping canonicalization as
// an explicit earlier step avoids silently selecting ambiguous SELF blocks.
func (e *Exec) BuildPackage() (*Package, error) {
	if e.IsSELF || e.ELFOFF != 0 {
		return nil, fmt.Errorf("imagepack requires a canonical ELF; run tools/extract_self.py first")
	}
	if e.EMachine != 62 || (e.EType != 0xfe10 && e.EType != 0xfe18 && e.EType != 2 && e.EType != 3) {
		return nil, fmt.Errorf("unsupported ELF architecture/type: machine %d type 0x%x", e.EMachine, e.EType)
	}
	entryOK := false
	for _, s := range e.Segments {
		if mappedSegment(s) && s.Flags&1 != 0 && e.Entry >= s.VAddr && fits(e.Entry-s.VAddr, 1, s.MemSz) {
			entryOK = true
		}
	}
	if !entryOK {
		return nil, fmt.Errorf("entry 0x%x is not in an executable mapped segment", e.Entry)
	}
	img, err := e.BuildImage()
	if err != nil {
		return nil, err
	}
	p := &Package{Image: img.Data, TLS: []byte{}}
	p.Manifest = Manifest{
		Format: "me1-sw2.guest-image", Version: 1, SourceSHA256: digest(e.Data),
		Addressing: "guest-offset", GuestBase: 0, Entry: e.Entry,
		Image:       Artifact{File: "image.bin", Size: img.Size, SHA256: digest(img.Data)},
		Imports:     append([]Slot{}, img.Slots...),
		Relocations: RelocationSummary{Rela: img.RelaTotal, JumpRel: img.JmpRelCount, RelativeApplied: img.RelativeCount, InternalApplied: img.InternalRelocs, PendingImports: img.SymbolRelocs},
	}
	for _, s := range e.Segments {
		if mappedSegment(s) && s.MemSz != 0 {
			p.Manifest.Segments = append(p.Manifest.Segments, MappedSegment{Index: s.Index, Type: s.Type, Flags: s.Flags, VAddr: s.VAddr, FileSize: s.FileSz, MemorySize: s.MemSz})
		}
		if s.Type != ptTLS {
			continue
		}
		if p.Manifest.TLS != nil {
			return nil, fmt.Errorf("multiple PT_TLS templates")
		}
		if s.FileSz > s.MemSz || s.MemSz > maxImageSize || (s.Align > 1 && s.Align&(s.Align-1) != 0) {
			return nil, fmt.Errorf("invalid PT_TLS sizes/alignment")
		}
		if s.MemSz != 0 && !e.mappedRange(s.VAddr, s.MemSz) {
			return nil, fmt.Errorf("PT_TLS is outside mapped memory")
		}
		_, err := e.segmentOffset(s)
		if err != nil {
			return nil, err
		}
		// Copy the mapped template so offline relocations inside TLS are included.
		// Imports in TLS are still pending and must be bound before thread setup.
		if s.FileSz != 0 {
			p.TLS = append(p.TLS, img.Data[s.VAddr:s.VAddr+s.FileSz]...)
		}
		align := s.Align
		if align == 0 {
			align = 1
		}
		p.Manifest.TLS = &TLSInfo{Artifact: Artifact{File: "tls.bin", Size: s.FileSz, SHA256: digest(p.TLS)}, VAddr: s.VAddr, MemorySize: s.MemSz, Alignment: align}
	}
	return p, nil
}
