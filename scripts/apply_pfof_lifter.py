"""Apply the host GuestContext flag adaptation only to a prepared source copy."""
from pathlib import Path

def apply(stage, originals):
    root = Path(__file__).resolve().parents[1]
    def edit(name, old, new):
        rel='pkg/lifter/'+name; p=stage/rel; before=p.read_text(encoding='utf8')
        originals.setdefault(rel,before)
        if before.count(old)!=1:raise RuntimeError(f'{name}: expected one match: {old[:80]!r}')
        p.write_bytes(before.replace(old,new).encode())
    def function(name, fname, transform):
        rel='pkg/lifter/'+name;p=stage/rel;before=p.read_text(encoding='utf8');originals.setdefault(rel,before)
        start=before.index('func '+fname);end=before.find('\nfunc ',start+5)
        if end<0:end=len(before)
        part=before[start:end];changed=transform(part)
        if changed==part:raise RuntimeError('unchanged '+fname)
        p.write_bytes((before[:start]+changed+before[end:]).encode())
    (stage/'pkg/lifter/host_context_v2_test.go').write_bytes((root/'tools/lifter-cpu/host_context_v2_test.go.txt').read_bytes().removeprefix(bytes.fromhex('efbbbf')))
    (stage/'pkg/lifter/arm64_flags_host.go').write_bytes((root/'tools/lifter-cpu/arm64_flags_host.go.txt').read_bytes())
    function('arm64_lifter_mmx.go','(l *Arm64Lifter) emitLoadCtxPtr',lambda s:s[:s.index('{')+1]+'\n\treturn l.hostContext(reg)\n}\n')
    edit('arm64_lifter_fpu.go','''loadCtxPtr := func(reg string) []string {
		return []string{
			fmt.Sprintf("    add  %s, x27, #0x70", reg),
			fmt.Sprintf("    ldr  %s, [x28, %s]", reg, reg),
		}
	}''','loadCtxPtr := l.hostContext')
    edit('arm64_lifter_fp.go','return []string{"    cset w2, vs", "    axflag", "    rmif x2, #0, #1"}',
         '''code := []string{"    cset w2, vs", "    axflag"}
    code=append(code,l.hostContext("x6")...)
    return append(code,"    strb w2, [x6, #0x9c]","    strb wzr, [x6, #0x9d]")''')
    edit('arm64_lifter.go','case 0, 10: // O; P (V holds PF after FP compares)','case 0: // OF always lives in V')
    edit('arm64_lifter.go','case 1, 11:\n\t\treturn nil, "vc"', '''case 1:
        return nil, "vc"
    case 10,11:
        code:=l.hostContext("x16")
        code=append(code,"    ldrb w0, [x16, #0x9c]")
        if cc==10 { return code,"pf" }; return code,"npf"''')
    edit('arm64_lifter.go','func invertArm64Cond(cond string) string {\n\tswitch cond {','''func invertArm64Cond(cond string) string {
    switch cond {
    case "pf": return "npf"
    case "npf": return "pf"''')
    rel='pkg/lifter/arm64_lifter.go';p=stage/rel;s=p.read_text();s=s.replace('fmt.Sprintf("    b.%s %s", inv, skipLabel)','armFlagBranch(inv,skipLabel)').replace('fmt.Sprintf("    b.%s %s", cond, lbl)','armFlagBranch(cond,lbl)');s=s.replace('case x86asm.CALL:\n\t\tif rel,','case x86asm.CALL:\n        lines=append(lines,l.normalizeCarry()...)\n\t\tif rel,');s=s.replace('case x86asm.RET:\n\t\tlines','case x86asm.RET:\n        lines=append(lines,l.normalizeCarry()...)\n\t\tlines');p.write_bytes(s.encode())
    edit('arm64_lifter_control.go','lines = append(lines, fmt.Sprintf("    cset w16, %s", cond))','''if cond=="pf" || cond=="npf" {
        lines=append(lines,"    mov w16, w0")
        if cond=="npf" {lines=append(lines,"    eor w16, w16, #1")}
    } else {lines = append(lines, fmt.Sprintf("    cset w16, %s", cond))}''')
    # Materialize PF into temporary Z only around CSEL, then restore all canonical flags.
    # condFor loaded PF in w0; source loads do not clobber w0. x7 is scratch.
    function('arm64_lifter_control.go','(l *Arm64Lifter) liftCmovcc',lambda s:s.replace(
        '\tdstReg, okDst :=', '''    parity := cond=="pf" || cond=="npf"
    if parity { lines=append(lines,"    mrs x7, nzcv","    tst w0, w0"); if cond=="pf" {cond="ne"} else {cond="eq"} }
	dstReg, okDst :=''').replace('return lines, nil','if parity {lines=append(lines,"    msr nzcv, x7")}; return lines, nil'))
    # The x87 stack loaders use scratch w0; preserve PF in w7 across them.
    edit('arm64_lifter_fpu.go','lines = append(lines, pre...)\n\t\tlines = append(lines, loadFpuSt("d28", 0)...)','''lines = append(lines, pre...)
        parity:=cond=="pf" || cond=="npf"
        if parity {lines=append(lines,"    mov w7, w0")}
		lines = append(lines, loadFpuSt("d28", 0)...)''')
    edit('arm64_lifter_fpu.go','lines = append(lines, fmt.Sprintf("    fcsel d28, d29, d28, %s", cond))','''if parity {
        lines=append(lines,"    mrs x5, nzcv","    tst w7, w7")
        if cond=="pf" {cond="ne"} else {cond="eq"}
        lines=append(lines,fmt.Sprintf("    fcsel d28, d29, d28, %s",cond),"    msr nzcv, x5")
    } else {lines = append(lines, fmt.Sprintf("    fcsel d28, d29, d28, %s", cond))}''')
    # The rounding helper is also a context consumer; FS70 remains numeric guest TLS.
    rel='pkg/lifter/arm64_lifter_fpu.go';p=stage/rel;before=p.read_text();originals.setdefault(rel,before)
    before=before.replace('x87RoundBegin()', 'l.x87RoundBegin()').replace('func l.x87RoundBegin()', 'func (l *Arm64Lifter) x87RoundBegin()')
    before=before.replace('return []string{\n\t\t"    add  x5, x27, #0x70",\n\t\t"    ldr  x5, [x28, x5]",', 'code:=l.hostContext("x5")\n    return append(code,')
    at=before.index('func (l *Arm64Lifter) x87RoundBegin()');end=before.index('\nfunc ',at+5)
    part=before[at:end];part=part.replace('\n\t}\n}', '\n    )\n}')
    before=before[:at]+part+before[end:];p.write_bytes(before.encode())
    # Reuse the existing conservative per-block pass, retaining C-visible flags at CALL.
    rel='pkg/disasm/carry_liveness.go';p=stage/rel;before=p.read_text();originals.setdefault(rel,before)
    before=before.replace('case x86asm.ADC, x86asm.SBB, x86asm.RCL, x86asm.RCR, x86asm.CMC, x86asm.LAHF,', 'case x86asm.CALL, x86asm.ADC, x86asm.SBB, x86asm.RCL, x86asm.RCR, x86asm.CMC, x86asm.LAHF,')
    p.write_bytes(before.encode())
    (stage/'pkg/disasm/me1_host_liveness.go').write_text('package disasm\nfunc AnalyzeHostFlagLiveness(fn *Function) { d:=&Disassembler{}; d.analyzeBlockFlagLiveness(fn) }\n')
    (stage/'cmd/me1-cpu-check/abi.go').write_text('package main\nimport "ps4-recomp/pkg/disasm"\nconst reliftCPUABI = "ME1CPU2:NZCV_OF:PF_AF_DF_HOST:X87_F64:MMX_SEPARATE:MXCSR_RC_FTZ:CTX832"\nfunc analyzeHostFlags(fn *disasm.Function) {disasm.AnalyzeHostFlagLiveness(fn)}\n')
    # Compute arithmetic PF/AF at the original producer; no duplicate guest reads.
    def arith(s):
        s=s.replace('// res: where the result is computed', '''if flags && isAddSub {
        bw:="w"+b[1:]
        if imm,ok:=src.(x86asm.Imm);ok {lines=append(lines,loadImm32("w6",uint32(imm))...);bw="w6"}
        lines=append(lines,fmt.Sprintf("    eor w5, w%s, %s",a[1:],bw))
    }
    // res: where the result is computed''')
        s=s.replace('res = "wzr"','res = "w3"').replace('res = "xzr"','res = "x3"')
        s=s.replace('fmt.Sprintf("    tst %s, %s", a, b)','fmt.Sprintf("    ands %s, %s, %s", res,a,b)').replace('fmt.Sprintf("    cmp %s, %s", a, b)','fmt.Sprintf("    subs %s, %s, %s",res,a,b)')
        s=s.replace('if !compareOnly {\n\t\t\t\tlines = append(lines, fmt.Sprintf("    lsr w17, w17, #%d", sh))\n\t\t\t}', 'lines = append(lines, fmt.Sprintf("    lsr w17, w17, #%d", sh))')
        s=s.replace('\tif compareOnly {\n\t\treturn lines, nil\n\t}', '''    if flags { r:=res; if size<4 {r="w17"}; lines=append(lines,l.parityAux(r,isAddSub)...)}
	if compareOnly { return lines,nil }''')
        return s
    function('arm64_lifter_alu.go','(l *Arm64Lifter) liftArith',arith)
    def unary(s):
        s=s.replace('lines = append(lines, load...)','lines = append(lines, load...)\n    if !inst.SkipFlags {lines=append(lines,fmt.Sprintf("    eor w5, w%s, #1",val[1:]))}',1)
        s=s.replace('lines = append(lines, store("w3")...)','lines=append(lines,l.parityAux("w3",true)...)\n        lines = append(lines, store("w3")...)')
        needle='\t\tlines = append(lines, store(val)...)';pos=s.rfind(needle);s=s[:pos]+s[pos:].replace(needle,'        lines=append(lines,l.parityAux(val,true)...)\n'+needle,1)
        return s
    function('arm64_lifter_alu.go','(l *Arm64Lifter) liftIncDec',unary)
    def neg(s):
        needle='\tif size < 4 {\n\t\tsh :=';s=s.replace(needle,'    lines=append(lines,fmt.Sprintf("    mov w5, w%s",val[1:]))\n'+needle)
        s=s.replace('lines = append(lines, store("w3")...)','lines=append(lines,l.parityAux("w3",true)...)\n        lines = append(lines, store("w3")...)')
        needle='\t\tlines = append(lines, store(val)...)';pos=s.rfind(needle);s=s[:pos]+s[pos:].replace(needle,'        lines=append(lines,l.parityAux(val,true)...)\n'+needle,1);return s
    function('arm64_lifter_alu.go','(l *Arm64Lifter) liftNegNot',neg)
    # PUSHFQ/POPFQ preserve independent PF/AF and historical DF, without V aliasing.
    edit('arm64_lifter_ext.go','"    orr w0, w0, w3, lsl #11",','''"    orr w0, w0, w3, lsl #11",
        "    ldrb w1, [x4, #0x9c]", "    orr w0, w0, w1, lsl #2",
        "    ldrb w1, [x4, #0x9d]", "    orr w0, w0, w1, lsl #4",''')
    edit('arm64_lifter_ext.go','"    strb w1, [x4, #0x9e]", // df','''"    strb w1, [x4, #0x9e]", // df
        "    ubfx w1, w0, #2, #1", "    strb w1, [x4, #0x9c]",
        "    ubfx w1, w0, #4, #1", "    strb w1, [x4, #0x9d]",''')
    # Update stale model comments in the prepared source, keeping the upstream checkout intact.
    for name in ['arm64_lifter.go','arm64_lifter_fp.go','arm64_lifter_ext.go']:
        p=stage/'pkg/lifter'/name;s=p.read_text().replace('V = OF (PF after an FP compare, the only place PF\n// is modeled)','V = OF; PF and AF live in the host GuestContext prefix').replace('V = PF, N = 0','V = OF = 0, N = 0').replace('V is then set from the unordered result captured before.','PF is stored separately from the captured unordered result.').replace('DF from\n// GuestContext.df, IF and bit 1 set; AF and PF are not modeled.','PF/AF/DF from\n// the host GuestContext, IF and bit 1 set.');p.write_bytes(s.encode())

    def adc(s):
        pos='\tif size >= 4 {\n\t\tif bReg == ""'
        s=s.replace(pos,'    if flags { bw:="w0";if bReg!="" {bw="w"+bReg};lines=append(lines,fmt.Sprintf("    eor w5, w%s, %s",res[1:],bw)) }\n'+pos)
        s=s.replace('\tresX := "x" + res[1:]','    if flags {lines=append(lines,l.parityAux(res,true)...)}\n\tresX := "x" + res[1:]')
        return s
    function('arm64_lifter_alu.go','(l *Arm64Lifter) liftAdcSbb',adc)
    def shift(s):
        needle='lines = append(lines, fmt.Sprintf("    tst %s, %s", val, val))'
        s=s.replace(needle,needle+'\n            if !rotate {lines=append(lines,l.parityAux(val,false)...)}')
        needle='\t\tif skip != "" {\n\t\t\tlines = append(lines, skip+":")'
        assert s.count(needle)==1
        s=s.replace(needle,'        if !rotate {lines=append(lines,l.parityAux("w0",false)...)}\n'+needle)
        return s
    function('arm64_lifter_alu.go','(l *Arm64Lifter) liftShift',shift)
    function('arm64_lifter_alu.go','(l *Arm64Lifter) liftShldShrd',lambda s:s.replace('\t\tl.cpol = outPol','        lines=append(lines,l.parityAux("w5",false)...)\n\t\tl.cpol = outPol'))
    function('arm64_lifter_alu.go','(l *Arm64Lifter) liftXadd',lambda s:s.replace('\t\tl.cpol = carryAdd','        lines=append(lines,"    eor w5, w17, w2")\n        lines=append(lines,l.parityAux("w0",true)...)\n\t\tl.cpol = carryAdd'))
    function('arm64_lifter_alu.go','(l *Arm64Lifter) liftCmpxchg',lambda s:s.replace('\t\tswitch sz {','        lines=append(lines,fmt.Sprintf("    eor w5, w19, %s",dstDesc.W),fmt.Sprintf("    sub w3, w19, %s",dstDesc.W))\n        lines=append(lines,l.parityAux("w3",true)...)\n\t\tswitch sz {'))
    for method,arith in [('addFlags','add'),('subFlags','sub')]:
        function('arm64_lifter_locked.go','(l *Arm64Lifter) '+method,lambda s,arith=arith:'func (l *Arm64Lifter) METHOD(size int, old, b string) []string {\n        code:=[]string{fmt.Sprintf("    eor w5, w%s, w%s",old[1:],b[1:])}\n        if size>=4 {code=append(code,fmt.Sprintf("    OPs %s, %s, %s",sizedReg(size,3),old,b))\n        } else {sh:=32-8*size; code=append(code,fmt.Sprintf("    lsl w3, %s, #%d",old,sh),fmt.Sprintf("    OPs w3, w3, %s, lsl #%d",b,sh),fmt.Sprintf("    lsr w3, w3, #%d",sh))}\n        l.cpol=POL\n        return append(code,l.parityAux("w3",true)...)\n    }\n'.replace('METHOD',method).replace('OP',arith).replace('POL','carryAdd' if arith=='add' else 'carrySub'))
    function('arm64_lifter_locked.go','(l *Arm64Lifter) logicFlags',lambda s:'func (l *Arm64Lifter) logicFlags(size int, armOp, old, b string) []string {\n        code:=[]string{fmt.Sprintf("    %s %s, %s, %s",armOp,sizedReg(size,3),old,b)}\n        if size>=4 {code=append(code,fmt.Sprintf("    tst %s, %s",sizedReg(size,3),sizedReg(size,3)))\n        } else {sh:=32-8*size;code=append(code,fmt.Sprintf("    lsl w4, w3, #%d",sh),"    tst w4, w4")}\n        l.cpol=carryClear\n        return append(code,l.parityAux("w3",false)...)\n    }\n')
    def lockedadc(s):
        needle='\tif size >= 4 {\n\t\tlines = append'
        assert s.count(needle)==1
        s=s.replace(needle,'    lines=append(lines,fmt.Sprintf("    eor w5, w17, w%s",b[1:]))\n'+needle)
        s=s.replace('\t\treturn lines\n\t}\n\text, setf', '        return append(lines,l.parityAux("w3",true)...)\n\t}\n\text, setf')
        s=s.replace('return append(lines, "    rmif x6, #63, #2")','return append(append(lines, "    rmif x6, #63, #2"),l.parityAux("w3",true)...)')
        return s
    function('arm64_lifter_locked.go','(l *Arm64Lifter) liftLockedAdcSbb',lockedadc)
    function('arm64_lifter_locked.go','(l *Arm64Lifter) liftAtomicCmpxchg',lambda s:s.replace('\tswitch size {\n\tcase 8:\n\t\tlines = append(lines, "    cmp', '    lines=append(lines,"    eor w5, w19, w0","    sub w3, w19, w0")\n    lines=append(lines,l.parityAux("w3",true)...)\n\tswitch size {\n\tcase 8:\n\t\tlines = append(lines, "    cmp'))
    def locked(s):
        needle='\t\treturn lines, true\n\n\tcase x86asm.NOT:'
        s=s.replace(needle,'        if flags { ar:="add";if op==x86asm.DEC {ar="sub"};lines=append(lines,"    eor w5, w17, #1",fmt.Sprintf("    %s w3, w17, #1",ar));lines=append(lines,l.parityAux("w3",true)...) }\n'+needle)
        needle='\t\tl.cpol = carrySub\n\t\t}'
        s=s.replace(needle,'            lines=append(lines,"    mov w5, w17","    neg w3, w17")\n            lines=append(lines,l.parityAux("w3",true)...)\n'+needle)
        return s
    function('arm64_lifter_locked.go','(l *Arm64Lifter) liftLocked',locked)
    # String comparisons retain their loaded values and REP count/step; no duplicate reads.
    function('arm64_lifter_string.go','strCompare',lambda s:'func (l *Arm64Lifter) strCompare(width int, lhs, rhs string) []string {\n        code:=[]string{fmt.Sprintf("    eor w5, w%s, w%s",lhs[1:],rhs[1:])}\n        if width>=4 {code=append(code,fmt.Sprintf("    subs %s3, %s%s, %s%s",map[bool]string{true:"x",false:"w"}[width==8],map[bool]string{true:"x",false:"w"}[width==8],lhs[1:],map[bool]string{true:"x",false:"w"}[width==8],rhs[1:]))\n        } else {sh:=32-width*8;code=append(code,fmt.Sprintf("    lsl w3, w%s, #%d",lhs[1:],sh),fmt.Sprintf("    subs w3, w3, w%s, lsl #%d",rhs[1:],sh),fmt.Sprintf("    lsr w3, w3, #%d",sh))}\n        return append(code,l.parityAux("w3",true)...)\n    }\n')
    rel='pkg/lifter/arm64_lifter_string.go';p=stage/rel;s=p.read_text().replace('strCompare(width,','l.strCompare(width,');p.write_bytes(s.encode())
    def flagsop(s):
        needle='\t\tlines = append(lines,\n\t\t\t"    cset w0, mi",'
        s=s.replace(needle,'        lines=append(lines,l.hostContext("x6")...)\n'+needle)
        s=s.replace('"    orr w0, w0, #2",','"    ldrb w1, [x6, #0x9c]", "    orr w0, w0, w1, lsl #2",\n            "    ldrb w1, [x6, #0x9d]", "    orr w0, w0, w1, lsl #4",\n            "    orr w0, w0, #2",')
        needle='\t\tl.cpol = carryAdd\n\t}'
        s=s.replace(needle,'        lines=append(lines,l.hostContext("x6")...)\n        lines=append(lines,"    ubfx w1, w0, #2, #1","    strb w1, [x6, #0x9c]","    ubfx w1, w0, #4, #1","    strb w1, [x6, #0x9d]")\n'+needle)
        return s
    function('arm64_lifter_alu.go','(l *Arm64Lifter) liftFlagsOp',flagsop)
    function('arm64_lifter_alu.go','(l *Arm64Lifter) liftPopcnt',lambda s:s.replace('\t\tl.cpol = carryClear','        lines=append(lines,l.clearParityAux()...)\n\t\tl.cpol = carryClear'))
    function('arm64_lifter_simd.go','(l *Arm64Lifter) liftPtest',lambda s:s.replace('\tl.cpol = carrySub','    lines=append(lines,l.clearParityAux()...)\n\tl.cpol = carrySub'))
    # Structural expectations updated for the reviewed ABI/representation, not the comparators.
    rel='pkg/lifter/arm64_lifter_test.go';p=stage/rel;before=p.read_text();originals.setdefault(rel,before)
    p.write_bytes(before.replace('"cmp x19, x20"','"subs x3, x19, x20"').replace('"add  x16, x27, #0x70", "ldr  x16, [x28, x16]"','"bl _recomp_guest_context_v2"').encode())
    rel='pkg/lifter/arm64_regress_test.go';p=stage/rel;before=p.read_text();originals.setdefault(rel,before)
    p.write_bytes(before.replace('"axflag", "rmif x2, #0, #1"','"axflag", "strb w2, [x6, #0x9c]"').encode())

    rel='pkg/lifter/arm64_lifter_test.go';p=stage/rel;s=p.read_text().replace('"add  x16, x27, #0x70"','"bl _recomp_guest_context_v2"').replace('"ldr  x16, [x28, x16]",','').replace('"cmp w16, w17"','"subs w3, w16, w17"');p.write_bytes(s.encode())
    rel='pkg/lifter/arm64_regress_test.go';p=stage/rel;s=p.read_text().replace('"cmn w3, w2, lsl #24"','"adds w3, w3, w2, lsl #24"');p.write_bytes(s.encode())
