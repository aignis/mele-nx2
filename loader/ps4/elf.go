// Package ps4 reads PlayStation 4 executables (SELF or plain ELF) and builds the guest
// memory image a loader needs: segments placed at their virtual addresses, relocations
// applied, and a table of import slots that the HLE has to fill at startup.
//
// It is a second, independent implementation of tools/ps4elf.py + tools/reloc_image.py.
// Both are kept on purpose: they cross-check each other on the real executable, and this
// one is the base the lifter (Go, forked from PS4Recomp) will use.
package ps4

import (
	"encoding/binary"
	"errors"
	"fmt"
	"os"
	"strings"
)

const (
	selfMagic   = 0x1D3D154F
	elfMagic    = 0x7F454C46
	blockTable  = 0x20
	blockSize   = 32
	dynEntry    = 16
	symEntry    = 24
	relEntry    = 24
	ptLoad      = 0x1
	ptDynamic   = 0x2
	ptSCEDynlib = 0x61000000
)

// Dynamic tags we care about.
const (
	dtSCEStrTab   = 0x61000035
	dtSCEStrSz    = 0x61000037
	dtSCESymTab   = 0x61000039
	dtSCESymEnt   = 0x6100003B
	dtSCESymTabSz = 0x6100003F
	dtSCERela     = 0x6100002F
	dtSCERelaSz   = 0x61000031
	dtSCEJmpRel   = 0x61000029
	dtSCEPltRelSz = 0x6100002D
	dtSCEModule   = 0x6100000D
	dtSCENeeded   = 0x6100000F
	dtSCEImport   = 0x61000015
	dtSCEExport   = 0x61000013
	dtNull        = 0
)

// Segment is a program header.
type Segment struct {
	Index  int
	Type   uint32
	Flags  uint32
	Offset uint64
	VAddr  uint64
	FileSz uint64
	MemSz  uint64
	Align  uint64
}

// Block is an entry of the SELF block table.
type Block struct {
	Index      int
	Flags      uint64
	FileOffset uint64
	FileSize   uint64
	MemSize    uint64
}

func (b Block) SegID() int { return int((b.Flags >> 20) & 0xFFF) }

// Module is one dynamic-table entry naming a module or library.
type Module struct {
	Name    string
	Version uint16
	ID      uint16
}

// Exec is a parsed PS4 executable.
type Exec struct {
	Path       string
	Data       []byte
	IsSELF     bool
	ELFOFF     int
	Entry      uint64
	EType      uint16
	EMachine   uint16
	Blocks     []Block
	Segments   []Segment
	DynOffset  int
	DynEntries int
	StrTab     int
	StrTabSize uint64
	SymTab     int
	SymTabSize uint64
	Needed     []Module
	Imports    []Module
	Exports    []Module
	tags       map[int64][]uint64
}

func le16(b []byte, off int) uint16 { return binary.LittleEndian.Uint16(b[off:]) }
func le32(b []byte, off int) uint32 { return binary.LittleEndian.Uint32(b[off:]) }
func le64(b []byte, off int) uint64 { return binary.LittleEndian.Uint64(b[off:]) }

// Open parses a PS4 executable from disk.
func Open(path string) (*Exec, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	e := &Exec{Path: path, Data: data, tags: map[int64][]uint64{}}
	if err := e.parse(); err != nil {
		return nil, err
	}
	return e, nil
}

func (e *Exec) parse() error {
	d := e.Data
	if len(d) < 0x200 {
		return errors.New("file too small")
	}
	if le32(d, 0) == selfMagic {
		e.IsSELF = true
		segCount := int(le16(d, 24))
		for i := 0; i < segCount; i++ {
			o := blockTable + i*blockSize
			if o+blockSize > len(d) {
				return errors.New("truncated SELF block table")
			}
			e.Blocks = append(e.Blocks, Block{
				Index:      i,
				Flags:      le64(d, o),
				FileOffset: le64(d, o+8),
				FileSize:   le64(d, o+16),
				MemSize:    le64(d, o+24),
			})
		}
	}
	off := indexOf(d, []byte{0x7F, 'E', 'L', 'F'})
	if off < 0 {
		return errors.New("no embedded ELF header")
	}
	e.ELFOFF = off
	el := d[off:]
	if len(el) < 64 || el[4] != 2 || el[5] != 1 {
		return errors.New("not a ELF64 little-endian image")
	}
	e.EType = le16(el, 16)
	e.EMachine = le16(el, 18)
	e.Entry = le64(el, 24)
	phoff := le64(el, 32)
	phentsize := int(le16(el, 54))
	phnum := int(le16(el, 56))
	for i := 0; i < phnum; i++ {
		o := int(phoff) + i*phentsize
		if o+56 > len(el) {
			return errors.New("truncated program header table")
		}
		e.Segments = append(e.Segments, Segment{
			Index:  i,
			Type:   le32(el, o),
			Flags:  le32(el, o+4),
			Offset: le64(el, o+8),
			VAddr:  le64(el, o+16),
			FileSz: le64(el, o+32),
			MemSz:  le64(el, o+40),
			Align:  le64(el, o+48),
		})
	}
	e.locateDynamic()
	if e.DynOffset == 0 {
		return errors.New("SCE dynamic table not found")
	}
	e.parseEntries()
	return nil
}

func indexOf(haystack, needle []byte) int {
	for i := 0; i+len(needle) <= len(haystack); i++ {
		match := true
		for j := range needle {
			if haystack[i+j] != needle[j] {
				match = false
				break
			}
		}
		if match {
			return i
		}
	}
	return -1
}

func plausibleTag(tag int64) bool {
	return (tag >= 0 && tag <= 0x40) || (tag >= 0x60000000 && tag <= 0x7FFFFFFF)
}

// locateDynamic finds the SCE dynamic table by scoring candidate positions reachable from
// the DT_SCE_STRTAB tag (the same heuristic the Python reference uses).
func (e *Exec) locateDynamic() {
	d := e.Data
	var needle [8]byte
	binary.LittleEndian.PutUint64(needle[:], uint64(dtSCEStrTab))

	bestScore, bestOff, bestN := -1, 0, 0
	search := 0
	for {
		idx := indexOf(d[search:], needle[:])
		if idx < 0 {
			break
		}
		tagPos := search + idx
		for back := 0; back <= 0x1400; back += dynEntry {
			start := tagPos - back
			if start < 0 {
				break
			}
			score, n := e.scoreTable(start)
			if score > bestScore {
				bestScore, bestOff, bestN = score, start, n
			}
		}
		search = tagPos + 1
	}
	if bestScore >= 0 {
		e.DynOffset = bestOff
		e.DynEntries = bestN
	}
}

func (e *Exec) scoreTable(start int) (int, int) {
	d := e.Data
	seen := map[string]bool{}
	n := 0
	o := start
	for o+dynEntry <= len(d) && n < 512 {
		tag := int64(le64(d, o))
		if tag == dtNull {
			n++
			break
		}
		if !plausibleTag(tag) {
			return -1, 0
		}
		seen[tagName(tag)] = true
		n++
		o += dynEntry
	}
	if !seen["STRTAB"] || !seen["STRSZ"] || !seen["SYMTAB"] || !seen["SYMTABSZ"] {
		return -1, 0
	}
	score := 0
	for name := range seen {
		switch name {
		case "NEEDED", "NEEDED_MODULE":
			score += 10
		case "IMPORT_LIB", "IMPORT_LIB_ATTR":
			score += 5
		}
	}
	score += 3 * (n / 32)
	score += 2 * len(seen)
	return score, n
}

func tagName(tag int64) string {
	switch tag {
	case dtSCEStrTab:
		return "STRTAB"
	case dtSCEStrSz:
		return "STRSZ"
	case dtSCESymTab:
		return "SYMTAB"
	case dtSCESymTabSz:
		return "SYMTABSZ"
	case dtSCERela:
		return "RELA"
	case dtSCERelaSz:
		return "RELASZ"
	case dtSCEJmpRel:
		return "JMPREL"
	case dtSCEPltRelSz:
		return "PLTRELSZ"
	case dtSCENeeded:
		return "NEEDED_MODULE"
	case dtSCEImport:
		return "IMPORT_LIB"
	case dtSCEExport:
		return "EXPORT_LIB"
	case dtSCEModule:
		return "MODULE_INFO"
	case 0x1:
		return "NEEDED"
	default:
		return fmt.Sprintf("0x%x", tag)
	}
}

func (e *Exec) parseEntries() {
	d := e.Data
	o := e.DynOffset
	for i := 0; i < e.DynEntries; i++ {
		if o+dynEntry > len(d) {
			break
		}
		tag := int64(le64(d, o))
		if tag == dtNull {
			break
		}
		e.tags[tag] = append(e.tags[tag], le64(d, o+8))
		o += dynEntry
	}

	strTabVal, strSz := e.first(dtSCEStrTab), e.first(dtSCEStrSz)
	if strTabVal != 0 && strSz != 0 {
		if off := e.resolve(strTabVal, strSz, e.validStrTab); off >= 0 {
			e.StrTab, e.StrTabSize = off, strSz
		}
	}
	symTabVal, symSz := e.first(dtSCESymTab), e.first(dtSCESymTabSz)
	if symTabVal != 0 && symSz != 0 {
		if off := e.resolve(symTabVal, symSz, e.validSymTab); off >= 0 {
			e.SymTab, e.SymTabSize = off, symSz
		}
	}
	for _, v := range e.tags[1] { // DT_NEEDED: plain name offsets, same table
		name := e.nameAt(uint32(v))
		dup := false
		for _, m := range e.Needed {
			if m.Name == name {
				dup = true
				break
			}
		}
		if name != "" && !dup {
			e.Needed = append(e.Needed, Module{Name: name})
		}
	}
	for _, v := range e.tags[dtSCENeeded] {
		e.Needed = append(e.Needed, Module{
			Name:    e.nameAt(uint32(v)),
			Version: uint16(v>>32) & 0xFF,
			ID:      uint16(v >> 48),
		})
	}
	for _, v := range e.tags[dtSCEImport] {
		e.Imports = append(e.Imports, Module{
			Name:    e.nameAt(uint32(v)),
			Version: uint16(v >> 32),
			ID:      uint16(v >> 48),
		})
	}
	for _, v := range e.tags[dtSCEExport] {
		e.Exports = append(e.Exports, Module{
			Name:    e.nameAt(uint32(v)),
			Version: uint16(v >> 32),
			ID:      uint16(v >> 48),
		})
	}
}

func (e *Exec) first(tag int64) uint64 {
	if v, ok := e.tags[tag]; ok && len(v) > 0 {
		return v[0]
	}
	return 0
}

func (e *Exec) nameAt(off uint32) string {
	if e.StrTab == 0 {
		return ""
	}
	return e.cstr(e.StrTab + int(off))
}

func (e *Exec) cstr(off int) string {
	if off <= 0 || off >= len(e.Data) {
		return ""
	}
	end := off
	for end < len(e.Data) && end-off < 256 && e.Data[end] != 0 {
		end++
	}
	s := string(e.Data[off:end])
	for _, r := range s {
		if r < 0x20 || r > 0x7E {
			return ""
		}
	}
	return s
}

// resolve tries every plausible interpretation of a table pointer (SELF blocks, segments,
// plain offsets) and returns the first that the validator accepts.
func (e *Exec) resolve(value, size uint64, valid func(off int, size uint64) bool) int {
	cands := []uint64{value, value + uint64(e.ELFOFF)}
	for _, b := range e.Blocks {
		if b.FileSize == size {
			cands = append(cands, b.FileOffset)
		}
		if b.FileSize != 0 && value < b.FileSize {
			cands = append(cands, b.FileOffset+value)
		}
	}
	for _, s := range e.Segments {
		if s.FileSz != 0 && value < s.FileSz {
			cands = append(cands, s.Offset+value)
		}
		if s.FileSz != 0 && value >= s.Offset && value < s.Offset+s.FileSz {
			cands = append(cands, value)
		}
	}
	seen := map[uint64]bool{}
	for _, c := range cands {
		if seen[c] || c+8 > uint64(len(e.Data)) {
			continue
		}
		seen[c] = true
		if valid(int(c), size) {
			return int(c)
		}
	}
	return -1
}

func (e *Exec) validStrTab(off int, size uint64) bool {
	blob := e.Data[off:min(off+min(int(size), 8192), len(e.Data))]
	if len(blob) < 32 {
		return false
	}
	printable := 0
	for _, b := range blob {
		if (b >= 0x20 && b <= 0x7E) || b == 0 {
			printable++
		}
	}
	s := string(blob)
	hits := strings.Count(s, "lib") + strings.Count(s, ".prx") + strings.Count(s, "#")
	ratio := float64(printable) / float64(len(blob))
	return ratio > 0.95 && hits >= 2
}

func (e *Exec) validSymTab(off int, size uint64) bool {
	if size < symEntry*4 {
		return false
	}
	n := int(size / symEntry)
	if n > 16 {
		n = 16
	}
	ok := 0
	for i := 0; i < n; i++ {
		o := off + i*symEntry
		if o+symEntry > len(e.Data) {
			return false
		}
		name := e.nameAt(le32(e.Data, o))
		if len(name) >= 11 && isNID(name[:11]) {
			ok++
		}
	}
	return float64(ok)/float64(n) > 0.4
}

func isNID(s string) bool {
	for _, r := range s {
		if !((r >= '0' && r <= '9') || (r >= 'a' && r <= 'z') || (r >= 'A' && r <= 'Z') || r == '+' || r == '-') {
			return false
		}
	}
	return true
}

// SymbolInfo returns the NID, section index and value of a symbol table entry.
// shndx == 0 means the symbol is imported (undefined); otherwise it lives inside this
// executable and a relocation to it is resolved with its own address.
func (e *Exec) SymbolInfo(index uint32) (nid string, shndx uint16, value uint64, ok bool) {
	if e.SymTab == 0 || e.SymTabSize == 0 {
		return "", 0, 0, false
	}
	if uint64(index) >= e.SymTabSize/symEntry {
		return "", 0, 0, false
	}
	o := e.SymTab + int(index)*symEntry
	if o+symEntry > len(e.Data) {
		return "", 0, 0, false
	}
	nameOff := le32(e.Data, o)
	if e.StrTab <= 0 || !fits(uint64(nameOff), 1, e.StrTabSize) || !fits(uint64(e.StrTab), e.StrTabSize, uint64(len(e.Data))) {
		return "", 0, 0, false
	}
	name := e.nameAt(nameOff)
	if uint64(len(name))+uint64(nameOff) >= e.StrTabSize {
		return "", 0, 0, false
	}
	if len(name) >= 11 {
		name = name[:11]
	}
	return name, le16(e.Data, o+6), le64(e.Data, o+8), true
}

// SymbolNID returns the 11-character NID of imported symbol index.
func (e *Exec) SymbolNID(index uint32) string {
	nid, _, _, ok := e.SymbolInfo(index)
	if !ok {
		return ""
	}
	return nid
}

// Symbols returns (nid, shndx) for every symbol table entry.
func (e *Exec) Symbols() [][2]uint32 {
	var out [][2]uint32
	if e.SymTab == 0 || e.SymTabSize == 0 {
		return out
	}
	for i := 0; i < int(e.SymTabSize/symEntry); i++ {
		o := e.SymTab + i*symEntry
		if o+symEntry > len(e.Data) {
			break
		}
		_ = le32(e.Data, o)
		out = append(out, [2]uint32{le32(e.Data, o), uint32(le16(e.Data, o+6))})
	}
	return out
}

func min(a, b int) int {
	if a < b {
		return a
	}
	return b
}
