# Conditional videocore link flags

`LINK_GC_FLAG` selects `-Wl,--gc-sections` only for `GFX=1`,
`GFX_BACKEND=videocore`, `CEILING_SINK=0`. Other configurations retain
`-Wl,--no-gc-sections`. The six-case make-variable matrix is checked by
`bash tests/e2_videocore_bridge/test_link_flags.sh`.

The direct Makefile build against the accepted no-drain archive
`c1a5eb18d01b7c2f58b963b1a59083c9b2249d96e76b39b4addd2d84414b630e`
produced a local 182411320-byte NRO with SHA-256
`0bd97ea70a3f7219b42efbf880c5e82f36d4787655bde60a51bc99cdf05a8c91`.
`check_nro.py` passed; all six `lift_vc_*` symbols are strong, all 75320
guest functions are present and the executable sections contain none of
axflag, xaflag, cntvct_el0, gcspr_el0 or tpidr2_el0. The link audit also
checked 130 ordered init-array inputs, OUN0/platform 2 and all 75320 table
addresses against the generated source and ELF symbols.

CEILING (`GFX_BACKEND=replay`, `CEILING_SINK=1`, `MEMTRACE=0`) and replay
(`CEILING_SINK=0`, `MEMTRACE=1`) each compiled and linked in an isolated
copy and passed `check_nro.py`. These are link checks, not console tests.
The copy retained the earlier GCN build artifacts while overlaying the
current runtime sources and Makefile; it did not modify the original build.

Reproduce in WSL with new output directories:

```
python3 scripts/e2_t8b_switch_verify.py /home/icasula/e2-t8b-direct-gc-20261123
python3 scripts/e2_t8b_link_audit.py /home/icasula/e2-t8b-nodrain-nogc-audit /home/icasula/e2-t8b-direct-gc-20261123 /home/icasula/e2-t8b-direct-gc-20261123/link-audit.json
python3 scripts/e2_t8b_other_links.py /home/icasula/e2-t8b-other-links-20261123
```

Commands, hashes and local artifact locations are in the adjacent JSON files
and the output directories. No binaries were published or transferred.
