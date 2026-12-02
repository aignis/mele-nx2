package ps4

import (
	"bytes"
	"encoding/binary"
	"encoding/json"
	"strings"
	"testing"
)

func packageFixture(t *testing.T, canonical bool) *Exec {
	t.Helper()
	d := buildFixture(t)
	if canonical {
		copy(d, append([]byte{}, d[fxELFOff:fxELFOff+64+3*56]...))
	}
	e := &Exec{Data: d, tags: map[int64][]uint64{}}
	if err := e.parse(); err != nil {
		t.Fatal(err)
	}
	return e
}

func TestPackageMapsRELROAndBSS(t *testing.T) {
	e := packageFixture(t, true)
	e.Segments[0].MemSz = 0x180
	off := uint64(len(e.Data))
	e.Data = append(e.Data, bytes.Repeat([]byte{0xa5}, 0x20)...)
	e.Segments = append(e.Segments, Segment{Index: 3, Type: ptSCERelro, Flags: 4, Offset: off, VAddr: 0x200, FileSz: 0x20, MemSz: 0x30})
	p, err := e.BuildPackage()
	if err != nil {
		t.Fatal(err)
	}
	if len(p.Image) != 0x230 || !bytes.Equal(p.Image[0x200:0x220], bytes.Repeat([]byte{0xa5}, 0x20)) {
		t.Fatal("RELRO initializers missing")
	}
	for _, r := range [][2]int{{0x100, 0x180}, {0x180, 0x200}, {0x220, 0x230}} {
		if !bytes.Equal(p.Image[r[0]:r[1]], make([]byte, r[1]-r[0])) {
			t.Fatalf("nonzero BSS/gap: %x", r)
		}
	}
	if !bytes.Equal(p.Image[:4], []byte{0x55, 0x48, 0x89, 0xe5}) {
		t.Fatal("code initializers missing")
	}
	if binary.LittleEndian.Uint64(p.Image[0x10:]) != 0xdeadbeef {
		t.Fatal("relative relocation missing")
	}
	if len(p.Manifest.Segments) != 2 || p.Manifest.Image.SHA256 != digest(p.Image) {
		t.Fatal("incorrect manifest")
	}
	if p.Manifest.Relocations.PendingImports != 2 || len(p.Manifest.Imports) != 2 {
		t.Fatal("imports must remain pending")
	}
	if _, err := json.Marshal(p.Manifest); err != nil {
		t.Fatal(err)
	}
}

func TestPackageTLS(t *testing.T) {
	for _, fileSize := range []uint64{0, 4} {
		t.Run(string(rune('0'+fileSize)), func(t *testing.T) {
			e := packageFixture(t, true)
			copy(e.Data[fxCodeOff+0x40:], []byte{1, 2, 3, 4})
			e.Segments = append(e.Segments, Segment{Index: 3, Type: ptTLS, Offset: fxCodeOff + 0x40, VAddr: 0x40, FileSz: fileSize, MemSz: 0x20, Align: 16})
			p, err := e.BuildPackage()
			if err != nil {
				t.Fatal(err)
			}
			if uint64(len(p.TLS)) != fileSize || p.Manifest.TLS.MemorySize != 0x20 || p.Manifest.TLS.Alignment != 16 {
				t.Fatal("incorrect TLS layout")
			}
			if fileSize != 0 && !bytes.Equal(p.TLS, []byte{1, 2, 3, 4}) {
				t.Fatal("TLS template changed")
			}
			if p.Manifest.TLS.Artifact.SHA256 != digest(p.TLS) {
				t.Fatal("incorrect TLS digest")
			}
		})
	}
}

func TestPendingImportPreservesAddendAndNIDAlphabet(t *testing.T) {
	e := packageFixture(t, true)
	nameOff := binary.LittleEndian.Uint32(e.Data[fxSymtabOff+symEntry:])
	copy(e.Data[e.StrTab+int(nameOff):], []byte("+bCdEfGhIj-"))
	binary.LittleEndian.PutUint64(e.Data[fxRelaOff+relEntry+16:], ^uint64(6)) // -7
	p, err := e.BuildPackage()
	if err != nil {
		t.Fatal(err)
	}
	s := p.Manifest.Imports[0]
	if s.NID != "+bCdEfGhIj-" || s.Name != "+bCdEfGhIj-#Z#a" || s.Addend != -7 || s.Type != rel64 || s.Symbol != 1 || s.VAddr != 0x20 {
		t.Fatalf("lost import information: %+v", s)
	}
}

func TestDefinedSymbolRelocations(t *testing.T) {
	e := packageFixture(t, true)
	binary.LittleEndian.PutUint64(e.Data[fxRelaOff+relEntry+8:], uint64(3)<<32|rel64)
	binary.LittleEndian.PutUint64(e.Data[fxRelaOff+relEntry+16:], ^uint64(6))
	binary.LittleEndian.PutUint64(e.Data[fxSymtabOff+3*symEntry+8:], 0x80)
	p, err := e.BuildPackage()
	if err != nil {
		t.Fatal(err)
	}
	if binary.LittleEndian.Uint64(p.Image[0x20:]) != 0x79 || p.Manifest.Relocations.InternalApplied != 1 || len(p.Manifest.Imports) != 1 {
		t.Fatal("internal symbol relocation not applied")
	}
}

func TestGlobalAndJumpSlotsIgnoreAddend(t *testing.T) {
	for _, rtype := range []uint64{relGlobDat, relJumpSlot} {
		e := packageFixture(t, true)
		binary.LittleEndian.PutUint64(e.Data[fxRelaOff+relEntry+8:], uint64(3)<<32|rtype)
		binary.LittleEndian.PutUint64(e.Data[fxRelaOff+relEntry+16:], 7)
		binary.LittleEndian.PutUint64(e.Data[fxSymtabOff+3*symEntry+8:], 0x80)
		p, err := e.BuildPackage()
		if err != nil {
			t.Fatal(err)
		}
		if binary.LittleEndian.Uint64(p.Image[0x20:]) != 0x80 {
			t.Fatal("GLOB_DAT/JUMP_SLOT incorrectly added A")
		}
	}
}

func TestTLSTemplateIncludesOfflineRelocations(t *testing.T) {
	e := packageFixture(t, true)
	e.Segments = append(e.Segments, Segment{Type: ptTLS, Offset: fxCodeOff + 0x10, VAddr: 0x10, FileSz: 8, MemSz: 16, Align: 8})
	p, err := e.BuildPackage()
	if err != nil {
		t.Fatal(err)
	}
	if binary.LittleEndian.Uint64(p.TLS) != 0xdeadbeef {
		t.Fatal("TLS used unrelocated file bytes")
	}
}

func TestZeroFillDoesNotRequireFileBytes(t *testing.T) {
	e := packageFixture(t, true)
	e.Segments = append(e.Segments, Segment{Index: 3, Type: ptLoad, Offset: ^uint64(0), VAddr: 0x200, MemSz: 16})
	if _, err := e.BuildPackage(); err != nil {
		t.Fatal(err)
	}
}

func TestSELFUsesBackingBlockRatherThanNominalOffset(t *testing.T) {
	e := packageFixture(t, false)
	copy(e.Data[0x1100:0x1200], e.Data[fxCodeOff:fxCodeOff+0x100])
	clear(e.Data[fxCodeOff : fxCodeOff+0x100])
	e.Blocks[0].FileOffset = 0x1100
	img, err := e.BuildImage()
	if err != nil {
		t.Fatal(err)
	}
	if !bytes.Equal(img.Data[:4], []byte{0x55, 0x48, 0x89, 0xe5}) {
		t.Fatal("read nominal SELF offset instead of block")
	}
	if _, err := e.BuildPackage(); err == nil {
		t.Fatal("package must require explicit canonicalization")
	}
}

func TestImageRejectsIncompleteOrInvalidInputs(t *testing.T) {
	cases := []struct {
		name, want string
		edit       func(*Exec)
	}{
		{"filesz", "filesz exceeds", func(e *Exec) { e.Segments[0].MemSz = 1 }},
		{"overflow", "implausible", func(e *Exec) { e.Segments[0].VAddr = ^uint64(3) }},
		{"truncated_segment", "truncated", func(e *Exec) { e.Segments[0].Offset = uint64(len(e.Data) - 1) }},
		{"overlap", "overlap", func(e *Exec) { e.Segments = append(e.Segments, e.Segments[0]) }},
		{"unaligned_table", "tags or size", func(e *Exec) { e.tags[dtSCERelaSz] = []uint64{25} }},
		{"missing_table_pointer", "tags or size", func(e *Exec) { delete(e.tags, dtSCERela) }},
		{"missing_table_size", "missing", func(e *Exec) { delete(e.tags, dtSCERelaSz) }},
		{"table_outside", "outside DYNLIBDATA", func(e *Exec) { e.tags[dtSCERela] = []uint64{0x3ff} }},
		{"truncated_table", "truncated", func(e *Exec) { e.Data = e.Data[:0x550] }},
		{"target_overflow", "not mapped", func(e *Exec) { binary.LittleEndian.PutUint64(e.Data[fxRelaOff:], ^uint64(3)) }},
		{"target_crosses_end", "not mapped", func(e *Exec) { binary.LittleEndian.PutUint64(e.Data[fxRelaOff:], 0xfc) }},
		{"target_in_hole", "not mapped", func(e *Exec) {
			e.Segments = append(e.Segments, Segment{Index: 3, Type: ptSCERelro, VAddr: 0x200, MemSz: 0x20})
			binary.LittleEndian.PutUint64(e.Data[fxRelaOff:], 0x180)
		}},
		{"unsupported_type", "unsupported relocation", func(e *Exec) { binary.LittleEndian.PutUint64(e.Data[fxRelaOff+8:], 18) }},
		{"relative_with_symbol", "RELATIVE has a symbol", func(e *Exec) { binary.LittleEndian.PutUint64(e.Data[fxRelaOff+8:], uint64(1)<<32|relRelative) }},
		{"symbol_outside_table", "invalid symbol", func(e *Exec) { binary.LittleEndian.PutUint64(e.Data[fxRelaOff+relEntry+8:], uint64(4)<<32|rel64) }},
		{"bad_string_offset", "invalid symbol", func(e *Exec) { binary.LittleEndian.PutUint32(e.Data[fxSymtabOff+symEntry:], uint32(e.StrTabSize)) }},
		{"bad_nid", "invalid imported NID", func(e *Exec) {
			o := e.StrTab + int(binary.LittleEndian.Uint32(e.Data[fxSymtabOff+symEntry:]))
			e.Data[o] = '!'
		}},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			e := packageFixture(t, true)
			tc.edit(e)
			if _, err := e.BuildImage(); err == nil || !strings.Contains(err.Error(), tc.want) {
				t.Fatalf("want %q, got %v", tc.want, err)
			}
		})
	}
}

func TestPackageRejectsInvalidEntryOrTLS(t *testing.T) {
	for _, tc := range []struct {
		name string
		edit func(*Exec)
	}{
		{"non_executable_entry", func(e *Exec) { e.Segments[0].Flags = 4 }},
		{"unmapped_entry", func(e *Exec) { e.Entry = 0x1000 }},
		{"wrong_architecture", func(e *Exec) { e.EMachine = 183 }},
		{"tls_alignment", func(e *Exec) {
			e.Segments = append(e.Segments, Segment{Type: ptTLS, VAddr: 0x40, MemSz: 0x20, Align: 3})
		}},
		{"tls_unmapped", func(e *Exec) { e.Segments = append(e.Segments, Segment{Type: ptTLS, VAddr: 0x1000, MemSz: 0x20}) }},
		{"tls_truncated", func(e *Exec) {
			e.Segments = append(e.Segments, Segment{Type: ptTLS, Offset: uint64(len(e.Data)), VAddr: 0x40, FileSz: 4, MemSz: 0x20})
		}},
		{"multiple_tls", func(e *Exec) { e.Segments = append(e.Segments, Segment{Type: ptTLS}, Segment{Type: ptTLS}) }},
	} {
		t.Run(tc.name, func(t *testing.T) {
			e := packageFixture(t, true)
			tc.edit(e)
			if _, err := e.BuildPackage(); err == nil {
				t.Fatal("invalid package accepted")
			}
		})
	}
}
