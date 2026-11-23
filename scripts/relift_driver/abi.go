package main

import "ps4-recomp/pkg/disasm"

const reliftCPUABI = "ME1CPU2:NZCV_OF:PF_AF_DF_HOST:X87_F64:MMX_SEPARATE:MXCSR_RC_FTZ:CTX832"

func analyzeHostFlags(fn *disasm.Function) { disasm.AnalyzeHostFlagLiveness(fn) }
