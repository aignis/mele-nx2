// Command imagepack exports a canonical PS4 ELF for the ARM64 runtime.
// Usage: go run ./cmd/imagepack -out ../out/codex-guest ../out/ME1.canonical.elf
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"path/filepath"

	"me1sw2/loader/ps4"
)

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, "imagepack:", err)
		os.Exit(1)
	}
}

// Publish a new directory only after every artifact is written successfully.
// Refuse overwrites so an existing package stays usable after a failed build.
func run(args []string) error {
	flags := flag.NewFlagSet("imagepack", flag.ContinueOnError)
	out := flags.String("out", "", "new output directory (must not exist)")
	if err := flags.Parse(args); err != nil {
		return err
	}
	if flags.NArg() != 1 || *out == "" {
		return fmt.Errorf("usage: imagepack -out NEW_DIRECTORY CANONICAL_ELF")
	}
	e, err := ps4.Open(flags.Arg(0))
	if err != nil {
		return err
	}
	p, err := e.BuildPackage()
	if err != nil {
		return err
	}
	dst, err := filepath.Abs(*out)
	if err != nil {
		return err
	}
	if _, err := os.Stat(dst); err == nil {
		return fmt.Errorf("output already exists: %s", dst)
	} else if !os.IsNotExist(err) {
		return err
	}
	parent := filepath.Dir(dst)
	if err := os.MkdirAll(parent, 0o755); err != nil {
		return err
	}
	tmp, err := os.MkdirTemp(parent, ".imagepack-")
	if err != nil {
		return err
	}
	defer os.RemoveAll(tmp) // only the exact temporary directory created above
	manifest, err := json.MarshalIndent(p.Manifest, "", "  ")
	if err != nil {
		return err
	}
	for _, f := range []struct {
		name string
		data []byte
	}{
		{"image.bin", p.Image}, {"tls.bin", p.TLS}, {"manifest.json", append(manifest, '\n')},
	} {
		if err := os.WriteFile(filepath.Join(tmp, f.name), f.data, 0o644); err != nil {
			return err
		}
	}
	if err := os.Rename(tmp, dst); err != nil {
		return err
	}
	fmt.Printf("package: %s\nimage: %d bytes, %d mapped segments\nrelocations: %d relative + %d internal applied; %d imports pending\n", dst, len(p.Image), len(p.Manifest.Segments), p.Manifest.Relocations.RelativeApplied, p.Manifest.Relocations.InternalApplied, len(p.Manifest.Imports))
	return nil
}
