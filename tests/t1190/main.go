package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"golang.org/x/arch/x86/x86asm"
	"os"
	"ps4-recomp/pkg/disasm"
	"ps4-recomp/pkg/elfloader"
	"sort"
	"strings"
)

type Operand struct {
	Kind  string
	Reg   string
	Imm   int64
	Base  string
	Index string
	Scale uint8
	Disp  int64
}

func operands(i x86asm.Inst) []Operand {
	var out []Operand
	for _, a := range i.Args {
		if a == nil {
			break
		}
		var o Operand
		switch v := a.(type) {
		case x86asm.Reg:
			o = Operand{Kind: "reg", Reg: v.String()}
		case x86asm.Imm:
			o = Operand{Kind: "imm", Imm: int64(v)}
		case x86asm.Rel:
			o = Operand{Kind: "rel", Imm: int64(v)}
		case x86asm.Mem:
			o = Operand{Kind: "mem", Base: v.Base.String(), Index: v.Index.String(), Scale: v.Scale, Disp: v.Disp}
		default:
			panic("unknown operand")
		}
		out = append(out, o)
	}
	return out
}

type Ins struct {
	Args      []Operand
	MemBytes  int
	SkipFlags bool
	PC        uint64
	End       uint64
	Text      string
	Op        string
	Reason    string
	Pure      bool
}
type Block struct {
	Start        uint64
	End          uint64
	Succs        []uint64
	Instructions []Ins
}

func classify(i x86asm.Inst) string {
	for _, p := range i.Prefix {
		if p == x86asm.PrefixLOCK || p == x86asm.PrefixREP || p == x86asm.PrefixREPN {
			return "atomic_or_repeat"
		}
	}
	for _, a := range i.Args {
		if _, ok := a.(x86asm.Mem); ok {
			return "memory_ownership_unproven"
		}
	}
	switch i.Op.String() {
	case "MOV", "MOVSXD", "ADD", "SUB", "XOR", "CMP", "TEST", "CMOVG", "JG", "JGE", "JLE", "JL", "JE", "JNE", "JMP", "NOP":
		return ""
	}
	return "unsupported_or_external_effect"
}

// DisasmFunction does not populate BasicBlock.Succs in the pinned decoder.
// Recover exact direct edges from the decoded final instruction and reject unknowns.
func successors(pc uint64, i x86asm.Inst) []uint64 {
	end := pc + uint64(i.Len)
	op := i.Op.String()
	if op == "RET" {
		return nil
	}
	if strings.HasPrefix(op, "J") {
		rel, ok := i.Args[0].(x86asm.Rel)
		if !ok {
			panic("indirect edge requires explicit target enumeration")
		}
		target := uint64(int64(end) + int64(rel))
		if op == "JMP" {
			return []uint64{target}
		}
		return []uint64{target, end}
	}
	if op == "CALL" {
		panic("call requires interprocedural boundary audit")
	}
	return []uint64{end}
}
func main() {
	if len(os.Args) != 3 {
		panic("usage: audit game.elf output.json")
	}
	l, e := elfloader.LoadELF(os.Args[1])
	if e != nil {
		panic(e)
	}
	d, e := disasm.NewDisassembler(l)
	if e != nil {
		panic(e)
	}
	f, _, e := d.DisasmFunction(0x604110)
	if e != nil {
		panic(e)
	}
	if f.EndAddr != 0x604299 || d.CapHits != 0 {
		panic(fmt.Sprintf("unexpected extent %#x caps %d", f.EndAddr, d.CapHits))
	}
	var blocks []Block
	keys := make([]uint64, 0, len(f.Blocks))
	for a := range f.Blocks {
		keys = append(keys, a)
	}
	sort.Slice(keys, func(i, j int) bool { return keys[i] < keys[j] })
	count := 0
	for _, a := range keys {
		b := f.Blocks[a]
		last := b.Insts[len(b.Insts)-1]
		o := Block{Start: a, End: b.EndAddr, Succs: successors(last.Address, last.Inst)}
		for _, i := range b.Insts {
			reason := classify(i.Inst)
			o.Instructions = append(o.Instructions, Ins{Args: operands(i.Inst), MemBytes: i.Inst.MemBytes, SkipFlags: i.SkipFlags, PC: i.Address, End: i.Address + uint64(i.Inst.Len), Text: i.Inst.String(), Op: i.Inst.Op.String(), Reason: reason, Pure: reason == ""})
			count++
		}
		blocks = append(blocks, o)
	}
	h := sha256.Sum256(l.MemoryImage[f.EntryAddr:f.EndAddr])
	sym := l.SymbolByAddr[f.EntryAddr]
	out := map[string]any{"task": "T1087", "decoder_revision": "4516e7a6b476ab149c8143f47bee4289a14f9aed", "entry": f.EntryAddr, "end": f.EndAddr, "symbol": sym, "blocks": blocks, "instructions": count, "code_sha256": hex.EncodeToString(h[:]), "supported_opcodes": []string{"MOV", "MOVSXD", "ADD", "SUB", "XOR", "CMP", "TEST", "CMOVG", "JG", "JGE", "JLE", "JL", "JE", "JNE", "JMP", "NOP"}, "policy": "CFG inventory; Pure is the conservative T1082 register-only filter, not a memory isolation verdict; no emitter"}
	// No code generation or execution of either guest implementation occurs here.
	raw, e := json.MarshalIndent(out, "", "  ")
	if e != nil {
		panic(e)
	}
	if e = os.WriteFile(os.Args[2], raw, 0644); e != nil {
		panic(e)
	}
	fmt.Println("CFG_OK", len(blocks), count)
}
