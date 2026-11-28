"""Conservative, deletion-only PF template pass. Unknown instructions are observations.

All GPRs and context PF participate in backwards CFG liveness. Calls/exits are
observations of all state. Only exact writer macros kill PF; arbitrary stores
never do. Loads outside the stack may alias the context and read PF. No guest
opcode is assumed to define PF. AF, NZCV and barriers are never deleted.
"""
import re
from collections import defaultdict
PF = 1 << 32
ALL = (1 << 33) - 1
REG = re.compile(r"\b(?:[wx](\d+)|(?P<sp>sp))\b")
def regs(s):
    return sum(1 << n for n in {31 if m.group('sp') else int(m.group(1)) for m in REG.finditer(s)})
PARITY = ['eor w4, w3, w3, lsr #4', 'eor w4, w4, w4, lsr #2',
          'eor w4, w4, w4, lsr #1', 'eor w4, w4, #1', 'and w4, w4, #1']
AF = ['eor w5, w5, w3', 'ubfx w5, w5, #4, #1']
HELPER = ['stp x16, x30, [sp, #-16]!', 'bl _recomp_guest_context_v2',
          'mov x6, x16', 'ldp x16, x30, [sp], #16']
STORE = 'strb w4, [x6, #0x9c]'
AFSTORE = 'strb w5, [x6, #0x9d]'
# Deliberately explicit: a new opcode defaults to observing every tracked bit.
DEST = set('mov movz movn adr adrp add sub adds subs and ands orr orn eor eon bic bics mvn neg negs adc adcs sbc sbcs lsl lsr asr ror lslv lsrv asrv rorv ubfx sbfx uxtb uxth uxtw sxtb sxth sxtw cset csetm csel csinc csinv csneg clz cls rbit rev rev16 rev32 mul mneg madd msub umulh smulh mrs extr'.split())
NO_DEST = set('cmp cmn tst ccmp ccmn msr dmb dsb isb nop yield'.split())
LOAD = set('ldr ldrb ldrh ldrsb ldrsh ldrsw ldur ldurb ldurh ldursb ldursh ldursw ldar ldarb ldarh ldapr ldaprb ldaprh ldp ldnp ldpsw'.split())
STORES = set('str strb strh stur sturb sturh stlr stlrb stlrh stp stnp'.split())

def rewrite_pf(text):
    # Expansion syntax can hide instructions and labels outside the visible CFG.
    if re.search(r'(?im)^\s*\.(?:macro|endm|rept|endr|irp|irpc|if\w*|else\w*|endif|include)\b', text) or any(x in text for x in ('/*','*/','\\')):
        return text, []
    lines = text.splitlines(keepends=True)
    # Keep original lines for byte-exact deletion output; local/numeric labels resolved below.
    code=[]; labels=defaultdict(list)
    for i,line in enumerate(lines):
        s=line.split('//')[0].strip()
        while True:
            m=re.match(r'^([A-Za-z_.$][\w.$]*|[0-9]+):\s*(.*)$',s)
            if not m: break
            labels[m[1]].append(len(code));s=m[2]
            if m[1].startswith('_fn_'):code.append((i,'__function_boundary__'))
        if not s:continue
        op=s.split()[0]
        if op in ('.globl','.global','.type','.size') and ';' not in s:continue
        # Keep all emission, section, unknown and preprocessor directives as observations.
        code.append((i,'__opaque__' if s.startswith(('.', '#')) or ';' in s else s))
    label_positions={j for js in labels.values() for j in js}
    nodes=[]; i=0
    while i<len(code):
        start=i; seq=[s for _,s in code[i:i+14]]
        af=seq[:7]==PARITY+AF
        pattern=PARITY+(AF if af else [])+HELPER+[STORE]+([AFSTORE] if af else [])
        # No labels may target the interior of an atomic template.
        if seq[:len(pattern)]==pattern and not any(j in label_positions for j in range(i+1,i+len(pattern))):
            i+=len(pattern)
            uses=regs('x3'+(' x5' if af else ''))
            defs=PF|regs('x4 x6'+(' x5' if af else ''))
            nodes.append((start,i,'macro',uses,defs,None,af));continue
        s=code[i][1]; op,_,rest=s.partition(' '); args=[x.strip() for x in rest.split(',')];op=op.lower()
        uses=regs(rest);defs=0;kind='seq';target=None
        if op=='b' or op.startswith('b.') or op in ('cbz','cbnz','tbz','tbnz'):
            kind='jump' if op=='b' else 'cond';target=args[-1]
        elif op in ('ret','br','bl','blr'): uses=ALL;kind='exit' if op in ('ret','br') else 'seq'
        elif op in DEST:
            defs=regs(args[0]);uses=regs(','.join(args[1:]))
        elif op in ('bfi','bfxil','movk'): defs=regs(args[0])
        elif op in LOAD:
            n=2 if op in ('ldp','ldnp','ldpsw') else 1
            defs=regs(','.join(args[:n]));uses=regs(','.join(args[n:]))
            if not re.search(r'\[sp(?:,|\])',rest): uses|=PF
            if '!' in rest or '],' in rest: defs|=regs('sp') if '[sp' in rest else 0
        elif op in STORES or op in NO_DEST: pass
        else: uses=ALL
        # Vector and writeback forms outside the exact stack templates are retained conservatively.
        if re.search(r'\b[vqdsbh]\d+\b',rest) or ('!' in rest or '],' in rest) and '[sp' not in rest: uses=ALL;defs=0
        nodes.append((i,i+1,kind,uses,defs,target,False));i+=1
    index={k:n for n,node in enumerate(nodes) for k in range(node[0],node[1])}
    succ=[]; boundary=[]
    for n,(start,end,kind,uses,defs,target,af) in enumerate(nodes):
        nexts=[]; live=0
        if kind in ('seq','macro','cond'):
            if n+1<len(nodes):nexts.append(n+1)
            else:live=ALL
        if kind in ('jump','cond'):
            positions=labels.get(target,[])
            m=re.fullmatch(r'(\d+)([fb])',target or '')
            if m:
                options=[j for j in labels.get(m[1],[]) if (j>start if m[2]=='f' else j<=start)]
                positions=options[:1] if m[2]=='f' else options[-1:]
            if (target or '').startswith('_fn_'):live=ALL
            elif len(positions)==1 and positions[0] in index:nexts.append(index[positions[0]])
            else:live=ALL
        if kind=='exit': live=ALL
        succ.append(nexts);boundary.append(live)
    inn=[0]*len(nodes);out=inn.copy();changed=True
    while changed:
        changed=False
        for n in range(len(nodes)-1,-1,-1):
            o=boundary[n]
            for j in succ[n]:o|=inn[j]
            v=nodes[n][3]|(o & ~nodes[n][4])
            if v!=inn[n] or o!=out[n]:inn[n]=v;out[n]=o;changed=True
    deleted=set();audit=[]
    for n,(start,end,kind,uses,defs,target,af) in enumerate(nodes):
        if kind!='macro' or out[n] & (PF|regs('x4 x6 x16')):continue
        removed=list(range(start,start+5))+[start+5+(2 if af else 0)+4]
        if not af: removed+=list(range(start+5,start+9))
        line_ids=[code[k][0] for k in removed]
        deleted.update(line_ids)
        audit.append({'line':code[start][0]+1,'af_preserved':af,'live_out':out[n],
                      'deleted_lines':[k+1 for k in sorted(line_ids)]})
    return ''.join(line for i,line in enumerate(lines) if i not in deleted),audit
