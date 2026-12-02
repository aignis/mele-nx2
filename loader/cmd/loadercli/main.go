// Command loadercli inspects a PS4 executable and builds its guest image.
//
//	go run ./cmd/loadercli inspect <game.elf>
//	go run ./cmd/loadercli image   <game.elf> --dump out/image.bin --json out/image.json --slots out/slots.csv
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"me1sw2/loader/ps4"
)

func main() {
	if len(os.Args) < 3 {
		fmt.Println("usage: loadercli <inspect|image> <exe> [--dump f] [--json f] [--slots f]")
		os.Exit(2)
	}
	cmd, path := os.Args[1], os.Args[2]
	flags := map[string]string{}
	for i := 3; i+1 < len(os.Args); i += 2 {
		flags[strings.TrimPrefix(os.Args[i], "--")] = os.Args[i+1]
	}

	exe, err := ps4.Open(path)
	if err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(1)
	}

	switch cmd {
	case "inspect":
		inspect(exe)
	case "image":
		image(exe, flags)
	default:
		fmt.Fprintf(os.Stderr, "unknown command %q\n", cmd)
		os.Exit(2)
	}
}

func inspect(e *ps4.Exec) {
	fmt.Printf("path        : %s\n", e.Path)
	fmt.Printf("SELF        : %v (ELF @0x%x, blocks=%d)\n", e.IsSELF, e.ELFOFF, len(e.Blocks))
	fmt.Printf("e_type      : 0x%x  e_machine=%d  entry=0x%x\n", e.EType, e.EMachine, e.Entry)
	fmt.Printf("segments    : %d\n", len(e.Segments))
	for _, s := range e.Segments {
		fmt.Printf("  [%2d] type=0x%-9x vaddr=0x%-9x filesz=0x%-8x memsz=0x%x\n",
			s.Index, s.Type, s.VAddr, s.FileSz, s.MemSz)
	}
	fmt.Printf("dynamic     : @0x%x (%d entries)\n", e.DynOffset, e.DynEntries)
	fmt.Printf("strtab      : @0x%x (%d bytes)\n", e.StrTab, e.StrTabSize)
	fmt.Printf("symtab      : @0x%x (%d bytes)\n", e.SymTab, e.SymTabSize)
	fmt.Printf("needed      : %d   imports: %d\n", len(e.Needed), len(e.Imports))
}

func image(e *ps4.Exec, flags map[string]string) {
	img, err := e.BuildImage()
	if err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(1)
	}
	byNID := map[string]int{}
	for _, s := range img.Slots {
		byNID[s.NID]++
	}
	type kv struct {
		K string
		V int
	}
	var top []kv
	for k, v := range byNID {
		top = append(top, kv{k, v})
	}
	sort.Slice(top, func(i, j int) bool { return top[i].V > top[j].V })

	fmt.Printf("image size  : %d bytes (%.1f MB)\n", img.Size, float64(img.Size)/1e6)
	fmt.Printf("relocations : %d RELA + %d JUMPREL\n", img.RelaTotal, img.JmpRelCount)
	fmt.Printf("  relative  : %d applied offline\n", img.RelativeCount)
	fmt.Printf("  imports   : %d slots (%d distinct NIDs)\n", img.SymbolRelocs, len(byNID))
	fmt.Printf("  internal  : %d relocations to own code (no HLE)\n", img.InternalRelocs)
	for i, t := range top {
		if i >= 10 {
			break
		}
		fmt.Printf("    %-12s %d\n", t.K, t.V)
	}

	if f, ok := flags["dump"]; ok {
		must(os.WriteFile(f, img.Data, 0o644))
		fmt.Printf("dumped image: %s\n", f)
	}
	if f, ok := flags["slots"]; ok {
		var sb strings.Builder
		sb.WriteString("nid,vaddr,kind\n")
		for _, s := range img.Slots {
			fmt.Fprintf(&sb, "%s,0x%x,%s\n", s.NID, s.VAddr, s.Kind)
		}
		must(os.WriteFile(f, []byte(sb.String()), 0o644))
		fmt.Printf("dumped slots: %s\n", f)
	}
	if f, ok := flags["json"]; ok {
		rep := map[string]any{
			"path":          e.Path,
			"image_size":    img.Size,
			"rela_total":    img.RelaTotal,
			"relative":      img.RelativeCount,
			"symbol_relocs": img.SymbolRelocs,
			"jmprel":        img.JmpRelCount,
			"distinct_nids": len(byNID),
			"slots_per_nid": byNID,
			"stats":         img.Stats,
		}
		b, _ := json.MarshalIndent(rep, "", "  ")
		must(os.WriteFile(filepath.Clean(f), b, 0o644))
		fmt.Printf("wrote json   : %s\n", f)
	}
}

func must(err error) {
	if err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(1)
	}
}
