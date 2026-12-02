# AArch64 host lift harness

This harness links the complete lifted corpus, generated shim stubs, the
runtime dispatch support assembly, and the platform placeholders. It calls
`_fn_0xb3ded0` directly as an AArch64 Linux ELF; it does not use Switch APIs,
GPU services, or the Switch runtime target.

From the repository root, the reproducible one-line command is:

```sh
make -C runtime/host run
```

The command requires `aarch64-linux-gnu-gcc` and `qemu-aarch64-static`. A fault is
reported as `HOST_BLOCK_FAULT` with the signal and address. Placeholder HLE
calls report `LIFT_HLE_UNIMPL` once each.
