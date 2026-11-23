package main

import (
	"os"
	"path/filepath"
	"ps4-recomp/pkg/disasm"
	"strings"
	"testing"
)

func savedGateFixture() (map[uint64]*disasm.Function, map[uint64][]string) {
	inst, err := disasm.Decode([]byte{0xff, 0xe0})
	if err != nil {
		panic(err)
	}
	fn := &disasm.Function{EntryAddr: 0xfb10, EndAddr: 0x13480, Blocks: map[uint64]*disasm.BasicBlock{}}
	for i := uint64(0); i < 705; i++ {
		fn.Blocks[0x11000+i] = &disasm.BasicBlock{StartAddr: 0x11000 + i}
	}
	fn.Blocks[0xfe52] = &disasm.BasicBlock{StartAddr: 0xfe52, Insts: []disasm.Instruction{{Address: 0xfe52, Inst: inst}}}
	fn.Blocks[0xffad] = &disasm.BasicBlock{StartAddr: 0xffad}
	body := []string{"    // 0xfe52: JMP RAX", "    mrs x17, nzcv", "    msr nzcv, x17", "    cbz x16, L_fn_0xfb10_loc_0xffad", "L_fn_0xfb10_not_local_0xfe52:"}
	return map[uint64]*disasm.Function{0xfb10: fn}, map[uint64][]string{0xfb10: body}
}
func TestSavedJumpTablePreservesPerSiteAboveFallback(t *testing.T) {
	f, b := savedGateFixture()
	rows := recoverSavedJumpTables(f, b)
	if len(rows) != 1 || len(f[0xfb10].JumpTables[0xfe52]) != 1 || f[0xfb10].JumpTables[0xfe52][0] != 0xffad {
		t.Fatal(rows)
	}
}
func TestSavedJumpTableRejectsInvalidMetadata(t *testing.T) {
	for _, kind := range []string{"target", "site", "flags", "duplicate", "opcode"} {
		t.Run(kind, func(t *testing.T) {
			f, b := savedGateFixture()
			switch kind {
			case "target":
				delete(f[0xfb10].Blocks, 0xffad)
			case "site":
				b[0xfb10][4] = "L_fn_0xfb10_not_local_0xfe53:"
			case "flags":
				b[0xfb10][2] = "    nop"
			case "duplicate":
				b[0xfb10] = append(b[0xfb10], b[0xfb10]...)
			case "opcode":
				i, _ := disasm.Decode([]byte{0xc3})
				f[0xfb10].Blocks[0xfe52].Insts[0].Inst = i
			}
			defer func() {
				if recover() == nil {
					t.Fatal("invalid metadata accepted")
				}
			}()
			recoverSavedJumpTables(f, b)
		})
	}
}
func TestRealFB10Roundtrip(t *testing.T) {
	source, image := os.Getenv("ME1_JT_SOURCE"), os.Getenv("ME1_JT_IMAGE")
	if source == "" || image == "" {
		t.Skip("real corpus paths not supplied")
	}
	bytes, err := os.ReadFile(image)
	if err != nil {
		t.Fatal(err)
	}
	for _, off := range []bool{false, true} {
		out := t.TempDir()
		reemit(bytes, source, out, false, off)
		text, err := os.ReadFile(filepath.Join(out, "code_001.s"))
		if err != nil {
			t.Fatal(err)
		}
		start := strings.Index(string(text), "    // 0xfe52: JMP RAX")
		end := strings.Index(string(text)[start:], "    b _recomp_indirect_jump")
		gate := string(text)[start : start+end]
		if !strings.Contains(gate, "cbz x16, L_fn_0xfb10_loc_0xffad") || strings.Count(gate, "cbz x16, L_fn_0xfb10_loc_") != 14 {
			t.Fatal("lost actual per-site targets")
		}
	}
}
