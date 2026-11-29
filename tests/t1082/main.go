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
)

type Ins struct {
	PC     uint64
	End    uint64
	Text   string
	Op     string
	Reason string
	Pure   bool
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
	f, _, e := d.DisasmFunction(0x6da3a0)
	if e != nil {
		panic(e)
	}
	if f.EndAddr != 0x6da540 || d.CapHits != 0 {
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
		o := Block{Start: a, End: b.EndAddr, Succs: b.Succs}
		for _, i := range b.Insts {
			reason := classify(i.Inst)
			o.Instructions = append(o.Instructions, Ins{i.Address, i.Address + uint64(i.Inst.Len), i.Inst.String(), i.Inst.Op.String(), reason, reason == ""})
			count++
		}
		blocks = append(blocks, o)
	}
	h := sha256.Sum256(l.MemoryImage[f.EntryAddr:f.EndAddr])
	sym := l.SymbolByAddr[f.EntryAddr]
	out := map[string]any{"task": "T1082", "decoder_revision": "4516e7a6b476ab149c8143f47bee4289a14f9aed", "entry": f.EntryAddr, "end": f.EndAddr, "symbol": sym, "blocks": blocks, "instructions": count, "code_sha256": hex.EncodeToString(h[:]), "supported_opcodes": []string{"MOV", "MOVSXD", "ADD", "SUB", "XOR", "CMP", "TEST", "CMOVG", "JG", "JGE", "JLE", "JL", "JE", "JNE", "JMP", "NOP"}, "policy": "eligibility only, register/immediate operands; reject memory, stack, calls, returns, lock/repeat, FP and unknown opcodes; no emitter"}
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
