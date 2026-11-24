# Profile generation isolation: provisional, graphical gate blocked

Source change: persistent shader/profile/vkpc data now shares a build/profile-specific family, with bounded numbered generations. An existing generation is adopted only after bounded envelope read and exact profile equality. A missing, corrupt or mismatched profile leaves that generation untouched and creates a new one, whose profile is synchronously published before returning. Failed publication leaves an orphan generation, never populated. WarmUp no longer republishes a profile over unknown keys. Portable SRT serialization methods remain byte-identical to ce269d67.

Unit test against actual generated SelectProfile passes lost/corrupt profile, repeated reopen, valid profile change and fsync publication failure. Shared file I/O negatives now also inject fflush/fsync errors, preserving old valid data.

Actual overlay build: ~/e3-t8b-cache-profile-v1-20261124. Cold/warm/corrupt-key boots pass with preloads 0/45/44. Build mismatch boot selects generation-1, reports Preloaded 0 and recompiles all shader programs: no old generation was adopted. However strict first-present RGB parity fails (2073511 pixels, delta 255). submit-0.rgba and present-2.rgba are byte-identical; present-1.rgba differs. This reproduces a discrepancy already recorded in the preceding hardening work. No cause is declared fixed.

Static candidate for investigation: Context::drain calls SubmitDone/WaitGpuIdle, but Liverpool::WaitGpuIdle only waits num_submits==0; the CP decrements/notifies before OnSubmit/Flush and submit_done=false. Therefore main-thread Rasterizer::Finish/output_buffer can overlap the CP scheduler tail. Runtime evidence is required before attributing the observed image difference to this race.

Validation stopped at boot 4. Planned real two-boot lost/corrupt profile and valid-profile-change tests (5..10), final Switch archive and ARM audit remain pending. Existing dist archive is still ce269d67 and must NOT be described as implementing this profile correction. No integration/NRO.
