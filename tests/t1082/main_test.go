package main

import (
	"ps4-recomp/pkg/disasm"
	"testing"
)

func TestEligibilityRejectsLiveEffects(t *testing.T) {
	tests := []struct {
		name string
		code []byte
		pure bool
	}{
		{"add_reg", []byte{0x01, 0xc8}, true},
		{"mov_reg", []byte{0x48, 0x89, 0xf8}, true},
		{"cmp_reg", []byte{0x39, 0xc8}, true},
		{"branch_flags_live_in", []byte{0x7f, 0x02}, true},
		{"shared_load", []byte{0x8b, 0x03}, false},
		{"shared_store", []byte{0x89, 0x03}, false},
		{"call", []byte{0xe8, 0, 0, 0, 0}, false},
		{"indirect_call", []byte{0xff, 0x10}, false},
		{"push", []byte{0x50}, false},
		{"pop", []byte{0x58}, false},
		{"ret", []byte{0xc3}, false},
		{"atomic", []byte{0xf0, 0x0f, 0xc1, 0x03}, false},
		{"repeat", []byte{0xf3, 0xa4}, false},
		{"fp", []byte{0xf2, 0x0f, 0x58, 0xc1}, false},
		{"unsupported_integer", []byte{0x21, 0xc8}, false},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			i, e := disasm.Decode(tt.code)
			if e != nil {
				t.Fatal(e)
			}
			if (classify(i) == "") != tt.pure {
				t.Fatalf("%s classified %q", i.String(), classify(i))
			}
		})
	}
}
