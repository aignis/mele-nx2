// Re-emit a saved chunk from the original guest bytes and saved block boundaries.
// This intentionally preserves the replay corpus as a reference, including its CFG.
package main

import (
	"bufio"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"

	"golang.org/x/arch/x86/x86asm"
	"ps4-recomp/pkg/disasm"
	"ps4-recomp/pkg/elfloader"
	"ps4-recomp/pkg/emitter"
	"ps4-recomp/pkg/lifter"
)

func must(err error) {
	if err != nil {
		panic(err)
	}
}
func address(s string) uint64 { v, err := strconv.ParseUint(s, 16, 64); must(err); return v }

func main() {
	if len(os.Args) != 4 {
		panic("usage: me1-cpu-check guest_image.bin old/code_012.s output-dir")
	}
	image, err := os.ReadFile(os.Args[1])
	must(err)
	file, err := os.Open(os.Args[2])
	must(err)
	defer file.Close()
	functions := map[uint64]*disasm.Function{}
	known := map[uint64]bool{}
	var funcs []disasm.ReachableFunc
	var fn *disasm.Function
	var block *disasm.BasicBlock
	fnRE := regexp.MustCompile(`^_fn_0x([0-9a-f]+):$`)
	blockRE := regexp.MustCompile(`^L_fn_0x[0-9a-f]+_loc_0x([0-9a-f]+):$`)
	instRE := regexp.MustCompile(`^    // 0x([0-9a-f]+): `)
	refRE := regexp.MustCompile(`_fn_0x([0-9a-f]+)`)
	scanner := bufio.NewScanner(file)
	count := 0
	for scanner.Scan() {
		line := scanner.Text()
		for _, ref := range refRE.FindAllStringSubmatch(line, -1) {
			known[address(ref[1])] = true
		}
		if m := fnRE.FindStringSubmatch(line); m != nil {
			pc := address(m[1])
			fn = &disasm.Function{EntryAddr: pc, Name: fmt.Sprintf("fn_%x", pc), Blocks: map[uint64]*disasm.BasicBlock{}}
			functions[pc] = fn
			funcs = append(funcs, disasm.ReachableFunc{Addr: pc})
			block = nil
		} else if m := blockRE.FindStringSubmatch(line); m != nil {
			pc := address(m[1])
			block = &disasm.BasicBlock{StartAddr: pc}
			fn.Blocks[pc] = block
			fn.BlockOrder = append(fn.BlockOrder, pc)
		} else if m := instRE.FindStringSubmatch(line); m != nil {
			pc := address(m[1])
			if pc >= uint64(len(image)) {
				panic("instruction outside guest image")
			}
			inst, err := x86asm.Decode(image[pc:], 64)
			must(err)
			if block == nil {
				panic("instruction outside saved basic block")
			}
			block.Insts = append(block.Insts, disasm.Instruction{Address: pc, Inst: inst})
			block.EndAddr = pc + uint64(inst.Len)
			if block.EndAddr > fn.EndAddr {
				fn.EndAddr = block.EndAddr
			}
			for _, a := range inst.Args {
				if r, ok := a.(x86asm.Reg); ok && r >= x86asm.Y0 && r <= x86asm.Y15 {
					fn.UsesYmm = true
				}
			}
			count++
		}
	}
	must(scanner.Err())
	// Successor boundaries and instructions originate in the existing emitted CFG.
	// Dead flag elision is disabled here: all flags are conservatively live.
	l := lifter.NewArm64Lifter(known)
	d := &disasm.Disassembler{Functions: functions}
	e := emitter.NewAsmEmitter(&elfloader.LoadedELF{}, d, l)
	e.Funcs = funcs
	e.ChunkSize = len(funcs)
	e.Workers = 1
	must(os.MkdirAll(os.Args[3], 0755))
	_, err = e.EmitChunkedAsm(os.Args[3], 1<<30)
	must(err)
	p := filepath.Join(os.Args[3], "code_000.s")
	b, err := os.ReadFile(p)
	must(err)
	if strings.Contains(string(b), "_recomp_unsupported_instruction") {
		panic("unsupported helper remains in re-lifted chunk")
	}
	target := filepath.Join(os.Args[3], filepath.Base(os.Args[2]))
	must(os.Rename(p, target))
	fmt.Printf("RELIFT_PASS functions=%d instructions=%d unsupported_references=0 output=%s\n", len(funcs), count, target)
}
