package lifter

import "ps4-recomp/pkg/disasm"
import "golang.org/x/arch/x86/x86asm"

func fpCompareExplain(fn *disasm.Function, pc uint64, trace func(bool, string)) (pf, af bool) {
	if fn == nil {
		return
	}
	prove := func(aux bool) bool {
		budget := 64
		var walk func(uint64) bool
		walk = func(pc uint64) bool {
			budget--
			if budget < 0 {
				trace(aux, "budget_or_cycle")
				return false
			} // cycles and large graphs fail closed
			var in *disasm.Instruction
			if b := fn.Blocks[pc]; b != nil && len(b.Insts) > 0 && b.Insts[0].Address == pc {
				in = &b.Insts[0]
			} else {
				for _, b := range fn.Blocks {
					if pc < b.StartAddr || pc >= b.EndAddr {
						continue
					}
					for i := range b.Insts {
						if b.Insts[i].Address == pc {
							in = &b.Insts[i]
							break
						}
					}
					if in != nil {
						break
					}
				}
			}
			if in == nil || in.Inst.Len <= 0 {
				trace(aux, "missing_instruction_or_edge")
				return false
			}
			inst := in.Inst
			if inst.MemBytes != 0 {
				trace(aux, "memory_may_fault")
				return false
			}
			for _, a := range inst.Args {
				if _, ok := a.(x86asm.Mem); ok {
					trace(aux, "unsupported_or_observer:"+inst.Op.String())
					return false
				}
				if r, ok := a.(x86asm.Reg); ok && !(r >= x86asm.AL && r <= x86asm.R15) {
					trace(aux, "unsupported_or_observer:"+inst.Op.String())
					return false
				}
			}
			for _, p := range inst.Prefix {
				if p != 0 && (byte(p) < 0x40 || byte(p) > 0x4f) {
					trace(aux, "unsupported_or_observer:"+inst.Op.String())
					return false
				}
			}
			next := pc + uint64(inst.Len)
			switch inst.Op {
			case x86asm.ADD, x86asm.SUB, x86asm.CMP, x86asm.NEG, x86asm.INC, x86asm.DEC:
				return true
			case x86asm.AND, x86asm.OR, x86asm.XOR, x86asm.TEST:
				if !aux {
					return true
				}
			case x86asm.MOV, x86asm.NOP:
			case x86asm.JA, x86asm.JAE, x86asm.JB, x86asm.JBE, x86asm.JE, x86asm.JNE,
				x86asm.JG, x86asm.JGE, x86asm.JL, x86asm.JLE, x86asm.JO, x86asm.JNO, x86asm.JS, x86asm.JNS:
				rel, ok := inst.Args[0].(x86asm.Rel)
				if !ok {
					trace(aux, "unsupported_or_observer:"+inst.Op.String())
					return false
				}
				return walk(next) && walk(uint64(int64(next)+int64(rel)))
			case x86asm.JMP:
				rel, ok := inst.Args[0].(x86asm.Rel)
				if !ok {
					trace(aux, "unsupported_or_observer:"+inst.Op.String())
					return false
				}
				return walk(uint64(int64(next) + int64(rel)))
			default:
				trace(aux, "unsupported_or_observer:"+inst.Op.String())
				return false
			}
			return walk(next)
		}
		return walk(pc)
	}
	return prove(false), prove(true)
}
