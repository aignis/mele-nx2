package disasm

// Read-only census over the frozen AF assembly/guest bytes. No emission.
import (
	"bufio"
	"encoding/json"
	"fmt"
	"golang.org/x/arch/x86/x86asm"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"testing"
)

func TestT2360Census(t *testing.T) {
	root := os.Getenv("T2360_ROOT")
	if root == "" {
		t.Skip("explicit census only")
	}
	image, e := os.ReadFile(os.Getenv("T2360_IMAGE"))
	if e != nil {
		t.Fatal(e)
	}
	out, e := os.Create(os.Getenv("T2360_REASONS"))
	if e != nil {
		t.Fatal(e)
	}
	defer out.Close()
	w := bufio.NewWriter(out)
	defer w.Flush()
	fmt.Fprintln(w, "unit,function,pc,pf_mask,af_mask,pf_dead,af_dead")
	fnRE := regexp.MustCompile(`^_fn_0x([0-9a-f]+):$`)
	blRE := regexp.MustCompile(`^L_fn_0x[0-9a-f]+_loc_0x([0-9a-f]+):$`)
	inRE := regexp.MustCompile(`^    // 0x([0-9a-f]+): `)
	addr := func(s string) uint64 {
		v, e := strconv.ParseUint(s, 16, 64)
		if e != nil {
			t.Fatal(e)
		}
		return v
	}
	files, e := filepath.Glob(filepath.Join(root, "sources/code_*.s"))
	if e != nil {
		t.Fatal(e)
	}
	total := 0
	for _, p := range files {
		raw, e := os.ReadFile(p)
		if e != nil {
			t.Fatal(e)
		}
		fns := map[uint64]*Function{}
		var fn *Function
		var block *BasicBlock
		sites := map[[2]uint64]int{}
		var pc uint64
		for _, line := range strings.Split(string(raw), "\n") {
			if m := fnRE.FindStringSubmatch(line); m != nil {
				v := addr(m[1])
				fn = &Function{EntryAddr: v, Blocks: map[uint64]*BasicBlock{}}
				fns[v] = fn
				block = nil
			} else if m := blRE.FindStringSubmatch(line); m != nil {
				v := addr(m[1])
				block = &BasicBlock{StartAddr: v}
				fn.Blocks[v] = block
				fn.BlockOrder = append(fn.BlockOrder, v)
			} else if m := inRE.FindStringSubmatch(line); m != nil {
				pc = addr(m[1])
				in, e := Decode(image[pc:])
				if e != nil {
					t.Fatal(e)
				}
				if block == nil {
					t.Fatal("no block")
				}
				block.Insts = append(block.Insts, Instruction{Address: pc, Inst: in})
				block.EndAddr = pc + uint64(in.Len)
			} else if strings.TrimSpace(line) == "bl _recomp_guest_context_v2" {
				sites[[2]uint64{fn.EntryAddr, pc}]++
			}
		}
		unit := strings.TrimSuffix(filepath.Base(p), ".s")
		var meta struct {
			Tables []struct {
				Function uint64   `json:"function"`
				Site     uint64   `json:"site"`
				Targets  []uint64 `json:"targets"`
			} `json:"jump_tables"`
		}
		b, e := os.ReadFile(filepath.Join(root, "emitted", unit, "relift.json"))
		if e == nil {
			if e = json.Unmarshal(b, &meta); e != nil {
				t.Fatal(e)
			}
			for _, r := range meta.Tables {
				f := fns[r.Function]
				if f.JumpTables == nil {
					f.JumpTables = map[uint64][]uint64{}
				}
				f.JumpTables[r.Site] = r.Targets
			}
		}
		for _, f := range fns {
			AnalyzeParityLiveness(f, nil)
			// Reason bits: CALL1, RET2, mixed4, external8, architectural-reader16,
			// unknown-instruction32, terminal64. Multiple reasons are preserved.
			type pair [2]uint16
			ins := map[uint64]pair{}
			after := map[uint64]pair{}
			for changed := true; changed; {
				changed = false
				for bi := len(f.BlockOrder) - 1; bi >= 0; bi-- {
					bl := f.Blocks[f.BlockOrder[bi]]
					ss, ext := blockSuccessors(f, bl, nil)
					var live pair
					if len(ss) == 0 || ext {
						seed := uint16(8)
						op := bl.Insts[len(bl.Insts)-1].Inst.Op
						if op == x86asm.RET || op == x86asm.LRET {
							seed = 2
						} else if ext && len(ss) > 0 {
							seed = 4
						} else if op == x86asm.UD2 || op == x86asm.HLT || op == x86asm.INT {
							seed = 64
						}
						live = pair{seed, seed}
					}
					for _, s := range ss {
						v := ins[s]
						live[0] |= v[0]
						live[1] |= v[1]
					}
					for k := len(bl.Insts) - 1; k >= 0; k-- {
						i := bl.Insts[k]
						after[i.Address] = live
						pr, pk := parityEffect(i.Inst)
						ar, ak := auxiliaryEffect(i.Inst)
						reads := [2]uint8{pr, ar}
						kills := [2]uint8{pk, ak}
						flags := [2]uint8{flagPF, flagAF}
						for j := 0; j < 2; j++ {
							if kills[j]&flags[j] != 0 {
								live[j] = 0
							}
							if reads[j]&flags[j] != 0 {
								seed := uint16(16)
								if i.Inst.Op == x86asm.CALL {
									seed = 1
								} else if _, _, known := knownCarryOverflowEffect(i.Inst); !known {
									seed = 32
								}
								live[j] |= seed
							}
						}
					}
					if live != ins[bl.StartAddr] {
						ins[bl.StartAddr] = live
						changed = true
					}
				}
			}
			for _, bl := range f.Blocks {
				for _, i := range bl.Insts {
					r := after[i.Address]
					if (r[0] == 0) != i.ParityDead || (r[1] == 0) != i.AuxiliaryDead {
						t.Fatalf("reason/solver mismatch %s %x", unit, i.Address)
					}
					if n := sites[[2]uint64{f.EntryAddr, i.Address}]; n > 0 {
						for j := 0; j < n; j++ {
							fmt.Fprintf(w, "%s,%x,%x,%d,%d,%t,%t\n", unit, f.EntryAddr, i.Address, r[0], r[1], i.ParityDead, i.AuxiliaryDead)
							total++
						}
					}
				}
			}
		}
	}
	if total != 538620 {
		t.Fatalf("context sites %d", total)
	}
	t.Logf("PASS %d actual emitted context calls, reason masks equal production liveness", total)
}
