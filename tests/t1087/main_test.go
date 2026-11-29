package main

import (
	"golang.org/x/arch/x86/x86asm"
	"reflect"
	"testing"
)

func TestSuccessors(t *testing.T) {
	cases := []struct {
		bytes []byte
		want  []uint64
	}{
		{[]byte{0x75, 0xfc}, []uint64{0xffe, 0x1002}},
		{[]byte{0xeb, 0x02}, []uint64{0x1004}},
		{[]byte{0x90}, []uint64{0x1001}},
		{[]byte{0xc3}, nil},
	}
	for _, c := range cases {
		i, e := x86asm.Decode(c.bytes, 64)
		if e != nil {
			t.Fatal(e)
		}
		if got := successors(0x1000, i); !reflect.DeepEqual(got, c.want) {
			t.Fatalf("%v != %v", got, c.want)
		}
	}
}
func TestRejectIndirect(t *testing.T) {
	defer func() {
		if recover() == nil {
			t.Fatal("indirect edge accepted")
		}
	}()
	i, e := x86asm.Decode([]byte{0xff, 0xe0}, 64)
	if e != nil {
		t.Fatal(e)
	}
	successors(0x1000, i)
}
