package main

import (
	"fmt"
	"golang.org/x/arch/x86/x86asm"
	"ps4-recomp/pkg/disasm"
	"regexp"
	"sort"
	"strings"
)

type savedJumpTable struct {
	Function string   `json:"function"`
	Site     string   `json:"site"`
	Targets  []string `json:"targets"`
}

// Preserve the existing emitted gate's per-site targets, not a guessed range or
// new CFG discovery. The lifter already consumes Function.JumpTables; this
// adapter had retained Blocks but dropped this part of the saved metadata.
func recoverSavedJumpTables(functions map[uint64]*disasm.Function, bodies map[uint64][]string) []savedJumpTable {
	instRE := regexp.MustCompile(`^    // 0x([0-9a-f]+): `)
	targetRE := regexp.MustCompile(`^    cbz x16, L_fn_0x([0-9a-f]+)_loc_0x([0-9a-f]+)$`)
	endRE := regexp.MustCompile(`^L_fn_0x([0-9a-f]+)_not_local_0x([0-9a-f]+):$`)
	var rows []savedJumpTable
	var entries []uint64
	for entry := range functions {
		entries = append(entries, entry)
	}
	sort.Slice(entries, func(i, j int) bool { return entries[i] < entries[j] })
	for _, entry := range entries {
		fn := functions[entry]
		fn.JumpTables = map[uint64][]uint64{}
		insts := map[uint64]disasm.Instruction{}
		for _, block := range fn.Blocks {
			for _, inst := range block.Insts {
				insts[inst.Address] = inst
			}
		}
		var site uint64
		var targets []uint64
		var gate []string
		for _, line := range bodies[entry] {
			if m := instRE.FindStringSubmatch(line); m != nil {
				site = address(m[1])
				targets = nil
				gate = nil
			}
			gate = append(gate, line)
			if m := targetRE.FindStringSubmatch(line); m != nil {
				target := address(m[2])
				if address(m[1]) != entry || fn.Blocks[target] == nil {
					panic(fmt.Sprintf("invalid saved jump target %s", line))
				}
				targets = append(targets, target)
			}
			if m := endRE.FindStringSubmatch(line); m != nil {
				inst, ok := insts[site]
				_, reg := inst.Inst.Args[0].(x86asm.Reg)
				_, mem := inst.Inst.Args[0].(x86asm.Mem)
				text := strings.Join(gate, "\n")
				if !ok || inst.Inst.Op != x86asm.JMP || (!reg && !mem) || address(m[1]) != entry || address(m[2]) != site || len(targets) == 0 || !strings.Contains(text, "    mrs x17, nzcv") || !strings.Contains(text, "    msr nzcv, x17") {
					panic(fmt.Sprintf("unverified saved jump gate function=%x site=%x", entry, site))
				}
				if _, exists := fn.JumpTables[site]; exists {
					panic("duplicate saved jump gate")
				}
				fn.JumpTables[site] = append([]uint64(nil), targets...)
				row := savedJumpTable{Function: fmt.Sprintf("0x%x", entry), Site: fmt.Sprintf("0x%x", site)}
				for _, target := range targets {
					row.Targets = append(row.Targets, fmt.Sprintf("0x%x", target))
				}
				rows = append(rows, row)
			}
		}
	}
	return rows
}
