"""Independent forward certificate verifier; does not import the optimizer."""
import re
SAFE=frozenset("mov movz movn movk adr adrp add sub and orr orn eor eon bic mvn neg lsl lsr asr ror lslv lsrv asrv rorv ubfx sbfx bfi bfxil extr uxtb uxth uxtw sxtb sxth sxtw clz cls rbit rev rev16 rev32 mul mneg madd msub umulh smulh nop dmb dsb isb yield str strb strh stur sturb sturh stp stnp stlr stlrb stlrh ldr ldrb ldrh ldrsb ldrsh ldrsw ldur ldurb ldurh ldursb ldursh ldursw ldp ldnp ldpsw ldar ldarb ldarh ldapr ldaprb ldaprh".split())
WRITERS=frozenset("adds subs cmp cmn ands bics tst negs fcmp fcmpe".split())
def verify(before,after,audit):
    lines=before.splitlines(keepends=True);gone={a['line']-1 for a in audit}
    assert len(gone)==len(audit)
    assert ''.join(s for i,s in enumerate(lines) if i not in gone)==after
    for i in gone:assert lines[i].split('//')[0].strip()=='cfinv'
    # Independent lexer, no optimizer imports. Any expansion syntax excludes the unit.
    if re.search(r'(?im)^\s*\.(?:macro|endm|rept|endr|irp|irpc|if\w*|else\w*|endif|include)\b',before) or any(t in before for t in ('/*','*/','\\')):
        assert not gone,'deletion in unexpanded source';return 0
    code=[];labels={}
    for ln,raw in enumerate(lines):
        s=raw.partition('//')[0].strip()
        while ':' in s:
            head,_,tail=s.partition(':')
            if not re.fullmatch(r'[A-Za-z_.$][\w.$]*|[0-9]+',head):break
            labels.setdefault(head,[]).append(len(code));s=tail.strip()
        if not s:continue
        if s.split()[0] in ('.global','.globl','.size','.type') and ';' not in s:continue
        code.append((ln,s))
    byline={ln:i for i,(ln,_) in enumerate(code)}
    starts={v for k,vs in labels.items() if k.startswith('_fn_') for v in vs}
    def destination(target,i):
        if target.startswith('_fn_'):return None
        candidates=labels.get(target,[])
        if re.fullmatch(r'[0-9]+[fb]',target):
            candidates=labels.get(target[:-1],[])
            if target[-1]=='f':candidates=[v for v in candidates if v>i][:1]
            else:candidates=[v for v in candidates if v<=i][-1:]
        return candidates[0] if len(candidates)==1 else None
    memo={};visiting=set()
    def walk(i):
        if i in memo:return memo[i]
        if i>=len(code) or i in visiting or i in starts:return False
        visiting.add(i);s=code[i][1];op=s.split()[0];args=s[len(op):].strip();ok=False
        if ';' in s or s.startswith(('.', '#')):ok=False
        elif op in WRITERS or (op=='msr' and re.fullmatch(r'nzcv,\s*(?:x(?:[0-9]|[12][0-9]|30)|xzr)',args)):ok=True
        elif op=='b':
            target=destination(args,i);ok=target is not None and walk(target)
        elif op in ('cbz','cbnz','tbz','tbnz'):
            target=destination(args.split(',')[-1].strip(),i);ok=target is not None and walk(i+1) and walk(target)
        elif op in SAFE:ok=walk(i+1)
        visiting.remove(i);memo[i]=ok;return ok
    for ln in gone:
        assert walk(byline[ln]+1),('unproved deletion',ln+1)
    return len(gone)
