package main

import (
	"encoding/json"
	"fmt"
	"golang.org/x/arch/x86/x86asm"
	"os"
	"ps4-recomp/pkg/disasm"
	"ps4-recomp/pkg/emitter"
	"ps4-recomp/pkg/lifter"
)

type Input struct {
	PC   uint64
	Text string
}

func main() {
	var pcs []Input
	raw, e := os.ReadFile(os.Args[2])
	if e != nil {
		panic(e)
	}
	if e = json.Unmarshal(raw, &pcs); e != nil {
		panic(e)
	}
	image, e := os.ReadFile(os.Args[1])
	if e != nil {
		panic(e)
	}
	fn := &disasm.Function{EntryAddr: pcs[0].PC, Blocks: map[uint64]*disasm.BasicBlock{}}
	for _, p := range pcs {
		i, e := x86asm.Decode(image[p.PC:], 64)
		if e != nil || i.String() != p.Text {
			panic(fmt.Sprintf("decode mismatch %x %v %v", p.PC, i, e))
		}
		fn.Blocks[p.PC] = &disasm.BasicBlock{StartAddr: p.PC, EndAddr: p.PC + uint64(i.Len), Insts: []disasm.Instruction{{Address: p.PC, Inst: i}}}
		fn.BlockOrder = append(fn.BlockOrder, p.PC)
		fn.EndAddr = p.PC + uint64(i.Len)
	}
	original, e := emitter.Selected(fn)
	if e != nil {
		panic(e)
	}
	if e = os.WriteFile(os.Args[3]+"/historical.c", []byte(original), 0644); e != nil {
		panic(e)
	}
	known := map[uint64]bool{}
	if len(os.Args) > 4 {
		var addresses []uint64
		raw, e := os.ReadFile(os.Args[4])
		if e != nil {
			panic(e)
		}
		if e = json.Unmarshal(raw, &addresses); e != nil {
			panic(e)
		}
		for _, p := range addresses {
			known[p] = true
		}
	}
	l := lifter.NewLifter(known)
	out := []map[string]any{}
	for _, p := range pcs {
		i := fn.Blocks[p.PC].Insts[0]
		lines, e := l.LiftInstruction(i, p.PC+uint64(i.Inst.Len), fn)
		if e != nil {
			panic(e)
		}
		out = append(out, map[string]any{"PC": p.PC, "End": p.PC + uint64(i.Inst.Len), "Op": i.Inst.Op.String(), "Text": i.Inst.String(), "Lines": lines, "SkipFlags": false})
	}
	raw, e = json.MarshalIndent(out, "", "  ")
	if e != nil {
		panic(e)
	}
	if e = os.WriteFile(os.Args[3]+"/instructions.json", raw, 0644); e != nil {
		panic(e)
	}
}
