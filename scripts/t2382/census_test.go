package lifter

import (
	"encoding/csv"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"ps4-recomp/pkg/disasm"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"testing"
)

func TestT2382Census(t *testing.T) {
	root := os.Getenv("T2382_ROOT")
	if root == "" {
		t.Skip("explicit read-only census")
	}
	image, e := os.ReadFile(os.Getenv("T2382_IMAGE"))
	if e != nil {
		t.Fatal(e)
	}
	f, e := os.Open(os.Getenv("T2382_REASONS"))
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	rr, e := csv.NewReader(f).ReadAll()
	if e != nil {
		t.Fatal(e)
	}
	reasons := map[string][2]bool{}
	causes := map[string][2]string{}
	for _, r := range rr[1:] {
		causes[strings.Join(r[:3], ",")] = [2]string{r[3], r[4]}
		reasons[strings.Join(r[:3], ",")] = [2]bool{r[5] == "true", r[6] == "true"}
	}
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
	counts := map[string]int{}
	var selected []map[string]interface{}
	var sites []map[string]interface{}
	files, e := filepath.Glob(filepath.Join(root, "sources/code_*.s"))
	if e != nil {
		t.Fatal(e)
	}
	for _, p := range files {
		raw, e := os.ReadFile(p)
		if e != nil {
			t.Fatal(e)
		}
		unit := strings.TrimSuffix(filepath.Base(p), ".s")
		fns := map[uint64]*disasm.Function{}
		var fn *disasm.Function
		var b *disasm.BasicBlock
		var pc uint64
		candidates := map[[2]uint64]bool{}
		for _, line := range strings.Split(string(raw), "\n") {
			if m := fnRE.FindStringSubmatch(line); m != nil {
				v := addr(m[1])
				fn = &disasm.Function{EntryAddr: v, Blocks: map[uint64]*disasm.BasicBlock{}}
				fns[v] = fn
				b = nil
			} else if m := blRE.FindStringSubmatch(line); m != nil {
				v := addr(m[1])
				b = &disasm.BasicBlock{StartAddr: v}
				fn.Blocks[v] = b
			} else if m := inRE.FindStringSubmatch(line); m != nil {
				pc = addr(m[1])
				in, e := disasm.Decode(image[pc:])
				if e != nil {
					t.Fatal(e)
				}
				if b == nil {
					t.Fatal("no block")
				}
				b.Insts = append(b.Insts, disasm.Instruction{Address: pc, Inst: in})
				b.EndAddr = pc + uint64(in.Len)
			} else if strings.TrimSpace(line) == "strb w2, [x6, #0x9c]" {
				candidates[[2]uint64{fn.EntryAddr, pc}] = true
			}
		}
		for key := range candidates {
			fn := fns[key[0]]
			var in disasm.Instruction
			for _, b := range fn.Blocks {
				for _, i := range b.Insts {
					if i.Address == key[1] {
						in = i
					}
				}
			}
			op := in.Inst.Op.String()
			counts["original_"+op]++
			if !strings.Contains(op, "COMIS") {
				counts["x87_conserved"]++
				continue
			}
			r, ok := reasons[fmt.Sprintf("%s,%x,%x", unit, key[0], key[1])]
			if !ok {
				t.Fatal("missing reason", key)
			}
			pf, af := fpCompareOverwrite(fn, key[1]+uint64(in.Inst.Len))
			why := [2]string{"authorized", "authorized"}
			ep, ea := fpCompareExplain(fn, key[1]+uint64(in.Inst.Len), func(aux bool, s string) {
				n := 0
				if aux {
					n = 1
				}
				why[n] = s
			})
			if ep != pf || ea != af {
				t.Fatal("diagnostic diverges")
			}
			if !r[0] {
				why[0] = "conservative_liveness_live"
			}
			if !r[1] {
				why[1] = "conservative_liveness_live"
			}
			if !pf && r[0] {
				counts["reject_pf_"+why[0]]++
			}
			if !af && r[1] {
				counts["reject_af_"+why[1]]++
			}
			pf = pf && r[0]
			af = af && r[1]
			counts["compare_sites"]++
			sites = append(sites, map[string]interface{}{"unit": unit, "function": key[0], "pc": key[1], "opcode": op, "liveness_cause_masks": causes[fmt.Sprintf("%s,%x,%x", unit, key[0], key[1])], "pf_authorized": pf, "af_authorized": af, "pf_reason": why[0], "af_reason": why[1], "application": "pending_not_regenerated"})
			if r[0] {
				counts["liveness_pf_dead"]++
			}
			if r[1] {
				counts["liveness_af_dead"]++
			}
			if pf {
				counts["pf_stores_removed"]++
				counts["cset_removed"]++
			}
			if af {
				counts["af_stores_removed"]++
			}
			if pf && af {
				counts["both_removed"]++
			}
			if pf || af {
				counts["affected_sites"]++
				selected = append(selected, map[string]interface{}{"unit": unit, "function": key[0], "pc": key[1], "pf_removed": pf, "af_removed": af})
			}
		}
	}
	sort.Slice(selected, func(i, j int) bool {
		a, b := selected[i], selected[j]
		if a["unit"] != b["unit"] {
			return a["unit"].(string) < b["unit"].(string)
		}
		if a["function"] != b["function"] {
			return a["function"].(uint64) < b["function"].(uint64)
		}
		return a["pc"].(uint64) < b["pc"].(uint64)
	})
	sort.Slice(sites, func(i, j int) bool {
		return fmt.Sprint(sites[i]["unit"], sites[i]["function"], sites[i]["pc"]) < fmt.Sprint(sites[j]["unit"], sites[j]["function"], sites[j]["pc"])
	})
	out := map[string]interface{}{"counts": counts, "selected": selected, "sites": sites, "scope": "Read-only frozen AF source/guest bytes and T2360 annotations; bounded overwrite witness, no corpus regenerated"}
	data, e := json.MarshalIndent(out, "", "  ")
	if e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile(os.Getenv("T2382_CENSUS"), data, 0644); e != nil {
		t.Fatal(e)
	}
	t.Log(counts)
}
