package ps4

import (
	"encoding/binary"
	"os"
	"path/filepath"
	"testing"
)

// Fixture layout mirrors tests/test_ps4elf.py: a synthetic SELF container with one
// PT_LOAD, one PT_SCE_DYNLIBDATA and one PT_DYNAMIC, plus strtab/symtab and a small
// RELA/JMPREL pair. No game data.
const (
	fxELFOff    = 0x60
	fxDynData   = 0x200
	fxDynSize   = 0x400
	fxDynOff    = 0x400
	fxCodeOff   = 0x1000
	fxStrtabOff = fxDynData + 0x18
	fxSymtabOff = fxDynData + 0x100
	fxRelaOff   = 0x500
	fxJmpRelOff = 0x540
)

func buildFixture(t *testing.T) []byte {
	t.Helper()
	buf := make([]byte, 0x1200)

	// SELF header + block table
	binary.LittleEndian.PutUint32(buf[0:], selfMagic)
	buf[4], buf[5], buf[6], buf[7] = 0, 1, 1, 18
	binary.LittleEndian.PutUint16(buf[12:], 0x480)
	binary.LittleEndian.PutUint16(buf[14:], 0x470)
	binary.LittleEndian.PutUint32(buf[16:], uint32(len(buf)))
	binary.LittleEndian.PutUint16(buf[24:], 2)
	binary.LittleEndian.PutUint16(buf[26:], 0x22)
	// block 0: PT_LOAD, block 1: DYNLIBDATA
	binary.LittleEndian.PutUint64(buf[0x20:], uint64(1<<20)|1)
	binary.LittleEndian.PutUint64(buf[0x28:], fxCodeOff)
	binary.LittleEndian.PutUint64(buf[0x30:], 0x100)
	binary.LittleEndian.PutUint64(buf[0x38:], 0x100)
	binary.LittleEndian.PutUint64(buf[0x40:], uint64(8<<20)|4)
	binary.LittleEndian.PutUint64(buf[0x48:], fxDynData)
	binary.LittleEndian.PutUint64(buf[0x50:], fxDynSize)
	binary.LittleEndian.PutUint64(buf[0x58:], 0)

	// string table
	strtab := []byte{0}
	offsets := map[string]int{}
	add := func(s string) int {
		offsets[s] = len(strtab)
		strtab = append(strtab, []byte(s)...)
		strtab = append(strtab, 0)
		return offsets[s]
	}
	mod1 := add("libSceGnm.prx")
	mod2 := add("libScePad.prx")
	nid1 := add("g5M6Yk9H0jA")
	_ = add("AbCdEfGhIjK")
	imp1 := add("g5M6Yk9H0jA#Z#a")
	imp2 := add("AbCdEfGhIjK#Z#a")
	copy(buf[fxStrtabOff:], strtab)

	// symbol table: null, 2 imports, 1 export
	putSym := func(idx int, stName uint32, shndx uint16) {
		o := fxSymtabOff + idx*symEntry
		binary.LittleEndian.PutUint32(buf[o:], stName)
		buf[o+4] = 0x12
		binary.LittleEndian.PutUint16(buf[o+6:], shndx)
	}
	putSym(0, 0, 0)
	putSym(1, uint32(imp1), 0)
	putSym(2, uint32(imp2), 0)
	putSym(3, uint32(nid1), 1)

	// relocations: one RELATIVE + one R_X86_64_64 (symbol 1), and one JUMP_SLOT (symbol 2)
	putRel := func(off int, relOff, info uint64, addend int64) {
		binary.LittleEndian.PutUint64(buf[off:], relOff)
		binary.LittleEndian.PutUint64(buf[off+8:], info)
		binary.LittleEndian.PutUint64(buf[off+16:], uint64(addend))
	}
	putRel(fxRelaOff, 0x10, relRelative, 0xDEADBEEF)
	putRel(fxRelaOff+relEntry, 0x20, uint64(1)<<32|rel64, 0)
	putRel(fxJmpRelOff, 0x30, uint64(2)<<32|relJumpSlow(), 0)

	// dynamic table
	entries := [][2]uint64{
		{dtSCEStrTab, 0x18},
		{dtSCEStrSz, uint64(len(strtab))},
		{dtSCESymTab, 0x100},
		{dtSCESymEnt, symEntry},
		{dtSCESymTabSz, uint64(4 * symEntry)},
		{dtSCERela, fxRelaOff - fxDynData},
		{dtSCERelaSz, 2 * relEntry},
		{dtSCEJmpRel, fxJmpRelOff - fxDynData},
		{dtSCEPltRelSz, relEntry},
		{dtSCENeeded, uint64(mod1) | uint64(1)<<32 | uint64(1)<<40 | uint64(1)<<48},
		{dtSCENeeded, uint64(mod2) | uint64(1)<<32 | uint64(1)<<40 | uint64(2)<<48},
		{dtSCEImport, uint64(mod1) | uint64(1)<<32 | uint64(3)<<48},
		{dtSCEImport, uint64(mod2) | uint64(1)<<32 | uint64(4)<<48},
		{dtNull, 0},
	}
	for i, e := range entries {
		binary.LittleEndian.PutUint64(buf[fxDynOff+i*dynEntry:], e[0])
		binary.LittleEndian.PutUint64(buf[fxDynOff+i*dynEntry+8:], e[1])
	}

	// ELF header + program headers
	el := buf[fxELFOff:]
	el[0], el[1], el[2], el[3] = 0x7F, 'E', 'L', 'F'
	el[4], el[5], el[6] = 2, 1, 1
	binary.LittleEndian.PutUint16(el[16:], 0xFE10)
	binary.LittleEndian.PutUint16(el[18:], 62)
	binary.LittleEndian.PutUint64(el[24:], 0x80)
	binary.LittleEndian.PutUint64(el[32:], 64)
	binary.LittleEndian.PutUint16(el[52:], 64)
	binary.LittleEndian.PutUint16(el[54:], 56)
	binary.LittleEndian.PutUint16(el[56:], 3)

	type ph struct {
		typ, flags             uint32
		off, vaddr, paddr, fsz uint64
		msz, align             uint64
	}
	phdrs := []ph{
		{ptLoad, 5, fxCodeOff, 0, 0, 0x100, 0x100, 0x1000},
		{ptSCEDynlib, 4, fxDynData, 0, 0, fxDynSize, 0, 0x10},
		{ptDynamic, 6, fxDynOff, 0, 0, uint64(13 * dynEntry), uint64(13 * dynEntry), 8},
	}
	for i, p := range phdrs {
		o := 64 + i*56
		binary.LittleEndian.PutUint32(el[o:], p.typ)
		binary.LittleEndian.PutUint32(el[o+4:], p.flags)
		binary.LittleEndian.PutUint64(el[o+8:], p.off)
		binary.LittleEndian.PutUint64(el[o+16:], p.vaddr)
		binary.LittleEndian.PutUint64(el[o+24:], p.paddr)
		binary.LittleEndian.PutUint64(el[o+32:], p.fsz)
		binary.LittleEndian.PutUint64(el[o+40:], p.msz)
		binary.LittleEndian.PutUint64(el[o+48:], p.align)
	}

	// code
	copy(buf[fxCodeOff:], []byte{0x55, 0x48, 0x89, 0xE5})
	return buf
}

// relJumpSlow keeps the constant readable in the fixture; same value as relJumpSlot.
func relJumpSlow() uint64 { return relJumpSlot }

func TestParseFixture(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "fixture.self")
	if err := os.WriteFile(path, buildFixture(t), 0o644); err != nil {
		t.Fatal(err)
	}
	e, err := Open(path)
	if err != nil {
		t.Fatalf("open: %v", err)
	}
	if !e.IsSELF || len(e.Blocks) != 2 {
		t.Fatalf("SELF parse: isSelf=%v blocks=%d", e.IsSELF, len(e.Blocks))
	}
	if e.EType != 0xFE10 || e.Entry != 0x80 {
		t.Fatalf("elf header: type=0x%x entry=0x%x", e.EType, e.Entry)
	}
	if len(e.Needed) != 2 || e.Needed[0].Name != "libSceGnm.prx" {
		t.Fatalf("needed: %+v", e.Needed)
	}
	if len(e.Imports) != 2 {
		t.Fatalf("imports: %+v", e.Imports)
	}
	if got := e.SymbolNID(1); got != "g5M6Yk9H0jA" {
		t.Fatalf("nid(1)=%q", got)
	}
	if e.DynEntries != 14 {
		t.Fatalf("dyn entries=%d", e.DynEntries)
	}
}

func TestBuildImageFixture(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "fixture.self")
	if err := os.WriteFile(path, buildFixture(t), 0o644); err != nil {
		t.Fatal(err)
	}
	e, err := Open(path)
	if err != nil {
		t.Fatal(err)
	}
	img, err := e.BuildImage()
	if err != nil {
		t.Fatal(err)
	}
	if img.Size != 0x100 {
		t.Fatalf("image size=0x%x", img.Size)
	}
	if img.RelaTotal != 2 || img.JmpRelCount != 1 {
		t.Fatalf("relocations: rela=%d jmprel=%d", img.RelaTotal, img.JmpRelCount)
	}
	if img.RelativeCount != 1 {
		t.Fatalf("relative=%d", img.RelativeCount)
	}
	if got := binary.LittleEndian.Uint64(img.Data[0x10:]); got != 0xDEADBEEF {
		t.Fatalf("relative relocation not applied: 0x%x", got)
	}
	if img.SymbolRelocs != 2 || len(img.Slots) != 2 {
		t.Fatalf("slots: relocs=%d slots=%d", img.SymbolRelocs, len(img.Slots))
	}
	if img.Slots[0].NID != "g5M6Yk9H0jA" || img.Slots[1].NID != "AbCdEfGhIjK" {
		t.Fatalf("slot NIDs: %+v", img.Slots)
	}
}
