package lifter

import (
	"golang.org/x/arch/x86/x86asm"
	"strings"
	"testing"
)

func TestT2575CallCaptureBeforePush(t *testing.T) {
	l := NewLifter(map[uint64]bool{0x105: true})
	for _, arg := range []x86asm.Arg{x86asm.RSP, x86asm.Mem{Base: x86asm.RSP, Disp: 8}, x86asm.Rel(0)} {
		lines, e := l.liftCall(arg, 8, 0x105)
		if e != nil {
			t.Fatal(e)
		}
		s := strings.Join(lines, "\n")
		cap := strings.Index(s, "uint64_t call_target = ")
		push := strings.Index(s, "ctx->rsp -= 8;")
		store := strings.Index(s, "MEM_U64(ctx->rsp) = 0x105ULL;")
		if cap < 0 || cap > push || push > store || strings.Count(s, "uint64_t call_target") != 1 {
			t.Fatal(s)
		}
		if _, ok := arg.(x86asm.Rel); ok {
			if !strings.Contains(s, "fn_0x105(ctx);") {
				t.Fatal(s)
			}
		} else if !strings.Contains(s, "recomp_dispatch(ctx, call_target);") {
			t.Fatal(s)
		}
		if strings.Contains(s, "recomp_dispatch(ctx, MEM_") {
			t.Fatal("reevaluated target", s)
		}
	}
}
