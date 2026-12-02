# NID → function map (ME1, PS4 CUSA19500)

Source: `me1-sw2\out\imports_ME1.json` · names: `me1-sw2\data\aerolib.csv` · **702/702 NIDs resolved** (0 unknown)

Grouping is by symbol prefix (Sony naming convention). The authoritative
per-library mapping lives in the executable's libstub (see Q-B).

| Module | Functions |
|---|---|
| `libc / libc++ / libm` | 162 |
| `libSceGnm` | 92 |
| `libSceNp*` | 56 |
| `libScePosix` | 50 |
| `libkernel` | 44 |
| `libSceHttp` | 40 |
| `libSceNet` | 36 |
| `libSceFios2` | 28 |
| `libScePosix / libc` | 24 |
| `libSceNpToolkit2 (C++)` | 21 |
| `libSceLibcInternal` | 15 |
| `libSceSaveData` | 12 |
| `libSceAudio3d` | 11 |
| `libSceVoice` | 11 |
| `libSceVideoOut` | 10 |
| `libSceIme` | 8 |
| `libSceSsl` | 8 |
| `libSceNgs2` | 8 |
| `libScePad` | 7 |
| `libScePlayGo` | 6 |
| `libSceNetCtl` | 6 |
| `libSceSystemService` | 6 |
| `libSceAppContent` | 6 |
| `libSceUserService` | 5 |
| `libSceMsgDialog` | 5 |
| `libSceAudioOut` | 5 |
| `libSceRtc` | 3 |
| `libSceGameLiveStreaming` | 3 |
| `libSceGnmDriver` | 3 |
| `libSceSharePlay` | 3 |
| `libSceSysmodule` | 3 |
| `libSceCoredump` | 2 |
| `libSceVideoRecording` | 1 |
| `libSceRandom` | 1 |
| `libSceCommonDialog` | 1 |

## `libSceAppContent` (6)

- `sceAppContentAppParamGetInt` — `99b82IKXpH4`
- `sceAppContentInitialize` — `R9lA82OraNs`
- `sceAppContentAddcontMount` — `VANhIWcqYak`
- `sceAppContentTemporaryDataFormat` — `a5N7lAG0y2Q`
- `sceAppContentTemporaryDataMount2` — `buYbeLOGWmA`
- `sceAppContentGetAddcontInfoList` — `xnd8BJzAxmk`

## `libSceAudio3d` (11)

- `sceAudio3dObjectUnreserve` — `1HXxo-+1qCw`
- `sceAudio3dObjectSetAttributes` — `4uyHN9q4ZeU`
- `sceAudio3dBedWrite` — `9tEwE0GV0qo`
- `sceAudio3dPortClose` — `OyVqOeVNtSk`
- `sceAudio3dInitialize` — `UmCvjSmuZIw`
- `sceAudio3dPortPush` — `VEVhZ9qd4ZY`
- `sceAudio3dTerminate` — `WW1TS2iz5yc`
- `sceAudio3dPortOpen` — `XeDDK0xJWQA`
- `sceAudio3dPortGetQueueLevel` — `YaaDbDwKpFM`
- `sceAudio3dObjectReserve` — `jO2tec4dJ2M`
- `sceAudio3dPortAdvance` — `lw0qrdSjZt8`

## `libSceAudioOut` (5)

- `sceAudioOutInit` — `JfEPXVxhFqA`
- `sceAudioOutOutput` — `QOQtbeDqsT4`
- `sceAudioOutSetVolume` — `b+uAV89IlxE`
- `sceAudioOutOpen` — `ekNvsT22rsY`
- `sceAudioOutClose` — `s1--uE9mBFw`

## `libSceCommonDialog` (1)

- `sceCommonDialogInitialize` — `uoUpLGNkygk`

## `libSceCoredump` (2)

- `sceCoredumpRegisterCoredumpHandler` — `8zLSfEfW5AU`
- `sceCoredumpWriteUserData` — `Dbbkj6YHWdo`

## `libSceFios2` (28)

- `sceFiosOpGetActualCount` — `+FRvKknUj1I`
- `sceFiosDHCloseSync` — `0-p4O8FINmU`
- `sceFiosFHPreadSync` — `2m9+Opco-hk`
- `sceFiosOpDelete` — `5cyEcilO-J0`
- `sceFiosIsValidHandle` — `8IGjwtnvYwI`
- `sceFiosFHCloseSync` — `AOujSGqU+ms`
- `sceFiosFHReadSync` — `Bn2ZF4ZjeuQ`
- `sceFiosRenameSync` — `G-39lsdSgXo`
- `sceFiosDHOpenSync` — `GGqucL9F+YI`
- `sceFiosFHWriteSync` — `Kl-TbrDU9YM`
- `sceFiosDeleteSync` — `KsVTc04kN9k`
- `sceFiosFileExistsSync` — `NwOHMRM2Ppw`
- `sceFiosIOFilterPsarcDearchiver` — `OIGbkgGOu6E`
- `sceFiosDirectoryExistsSync` — `OOuvHKTu4Oc`
- `sceFiosOpWait` — `SnoQQWnGK9I`
- `sceFiosArchiveGetMountBufferSizeSync` — `UUriaXy7G90`
- `sceFiosFHOpenSync` — `b44anV2D7K0`
- `sceFiosOpIsDone` — `bfgo2Otmqz0`
- `sceFiosStatSync` — `jayvY07C5dk`
- `sceFiosIOFilterAdd` — `lgITuBsRo2o`
- `sceFiosDirectoryCreateSync` — `nWuza0ZdfqA`
- `sceFiosDHReadSync` — `odjOGg8harg`
- `sceFiosDHOpen` — `uCkgJOrYUL4`
- `sceFiosInitialize` — `wAKZ-det+yo`
- `sceFiosFHSeek` — `xReSebwKApA`
- `sceFiosArchiveMountSync` — `xutLbQdqyb4`
- `sceFiosArchiveUnmountSync` — `yy6C7k7FPZY`
- `sceFiosFileGetSizeSync` — `zF8-CRvRXnM`

## `libSceGameLiveStreaming` (3)

- `sceGameLiveStreamingTerminate` — `9yK6Fk8mKOQ`
- `sceGameLiveStreamingEnableLiveStreaming` — `dWM80AX39o4`
- `sceGameLiveStreamingInitialize` — `kvYEw2lBndk`

## `libSceGnm` (92)

- `sceGnmSetEmbeddedVsShader` — `+AFvOEXrKJk`
- `sceGnmSetupMipStatsReport` — `+xuDhxlWRPg`
- `sceGnmDispatchDirect` — `0BzLGljcwBo`
- `sceGnmInsertWaitFlipDone` — `1qXLHIpROPE`
- `sceGnmLogicalCuIndexToPhysicalCuIndex` — `26PM5Mzl8zc`
- `sceGnmMapComputeQueue` — `29oKvKXzEZo`
- `sceGnmDrawIndirect` — `4v+otIIdjqg`
- `sceGnmValidateGetDiagnostics` — `5SHGNwLXBV4`
- `sceGnmSetPsShader350` — `5uFKckiJYRM`
- `sceGnmCreateWorkloadStream` — `5udAm+6boVg`
- `sceGnmRequestFlipAndSubmitDoneForWorkload` — `6YRHhh5mHCs`
- `sceGnmInsertPopMarker` — `7qZVNgEu+SY`
- `sceGnmMapComputeQueueWithPriority` — `A+uGq+3KFtQ`
- `sceGnmUnmapComputeQueue` — `ArSg-TGinhk`
- `sceGnmValidateDisableDiagnostics2` — `BgM3t3LvcNk`
- `sceGnmDrawIndexIndirect` — `ED9-Fjr8Ta4`
- `sceGnmComputeWaitSemaphore` — `EJapNl2+pgU`
- `sceGnmGetOffChipTessellationBufferSize` — `FFVZcCu3zWU`
- `sceGnmSetEsShader` — `FUHG8sQ3R58`
- `sceGnmEndWorkload` — `Fa3x75OOLRA`
- `sceGnmGetGpuCoreClockFrequency` — `Fwvh++m9IQI`
- `sceGnmDrawIndexAuto` — `GGsn7jMTxw4`
- `sceGnmUpdateHsShader` — `GNlx+y7xPdE`
- `sceGnmSubmitAndFlipCommandBuffersForWorkload` — `Ga6r7H6Y0RI`
- `sceGnmGetEqTimeStamp` — `H7-fgvEutM0`
- `sceGnmDisableMipStatsReport` — `HHo1BAljZO8`
- `sceGnmDrawIndex` — `HlTPoZ-oY7Y`
- `sceGnmValidateGetVersion` — `HzMN7ANqYEc`
- `sceGnmLogicalTcaUnitToPhysical` — `Kl0Z3LH07QI`
- `sceGnmGetNumTcaUnits` — `KnldROUkWJY`
- `sceGnmSetCsShaderWithModifier` — `Kx-h-nWQJ8A`
- `sceGnmValidateResetState` — `MBMa6EFu4Ko`
- `sceGnmResetVgtControl` — `MYRtYhojKdA`
- `sceGnmInsertDingDongMarker` — `NfvOrNzy6sk`
- `sceGnmDeleteEqEvent` — `PVT+fuoS9gU`
- `sceGnmValidationRegisterMemoryCheckCallback` — `Q7t4VEYLafI`
- `sceGnmLogicalCuMaskToPhysicalCuMask` — `RU74kek-N0c`
- `sceGnmValidateGetDiagnosticInfo` — `RX7XCNSaL6I`
- `sceGnmValidateDisableDiagnostics` — `SXw4dZEkgpA`
- `sceGnmSetGsShader` — `UJwNuMBcUAk`
- `sceGnmGetEqEventType` — `UoYY0DWMC0U`
- `sceGnmDestroyWorkloadStream` — `UtObDRQiGbs`
- `sceGnmUpdateVsShader` — `V31V01UiScY`
- `sceGnmSetHsShader` — `VJNjFtqiF5w`
- `sceGnmInsertPushMarker` — `W1Etj-jlW7Y`
- `sceGnmSetEmbeddedPsShader` — `X9Omw9dwv5M`
- `sceGnmSetWaveLimitMultipliers` — `XiyzNZ9J4nQ`
- `sceGnmDispatchIndirect` — `Z43vKp5k7r0`
- `sceGnmInsertPushColorMarker` — `aPIZJTXC+cU`
- `sceGnmInsertSetColorMarker` — `aj3L-iaFmyk`
- `sceGnmAreSubmitsAllowed` — `b08AgtPlHPg`
- `sceGnmAddEqEvent` — `b0xyllnVY-I`
- `sceGnmDingDong` — `bX5IbRvECXk`
- `sceGnmDingDongForWorkload` — `byXlqupd8cE`
- `sceGnmSetVgtControl` — `cFCp0NX8wf0`
- `sceGnmDrawIndirectCountMulti` — `cUCo8OvArrw`
- `sceGnmGetPhysicalCounterFromVirtualized` — `dewXw5roLs0`
- `sceGnmRequestMipStatsReportAndReset` — `f85orjx7qts`
- `sceGnmComputeWaitOnAddress` — `ffrNQOshows`
- `sceGnmGetProtectionFaultTimeStamp` — `fzJdEihTFV4`
- `sceGnmSetVsShader` — `gAhCn6UiU4Y`
- `sceGnmRequestFlipAndSubmitDone` — `gObODli-OH8`
- `sceGnmValidateDrawCommandBuffers` — `hsZPf1lON7E`
- `sceGnmFlushGarlic` — `iBt3Oe00Kvc`
- `sceGnmGetLastWaitedAddress` — `iFirFzgYsvw`
- `sceGnmBeginWorkload` — `ihxrbsoSKWc`
- `sceGnmDrawInitToDefaultContextState400` — `im2ZuItabu4`
- `sceGnmDrawIndexMultiInstanced` — `jHdPvIzlpKc`
- `sceGnmSubmitCommandBuffersForWorkload` — `jRcI8VcgTz4`
- `sceGnmIsUserPaEnabled` — `jg33rEKLfVs`
- `sceGnmInsertSetMarker` — `jiItzS6+22g`
- `sceGnmSetGsRingSizes` — `jtkqXpAOY6w`
- `sceGnmGetShaderStatus` — `k7iGTvDQPLQ`
- `sceGnmGetTheTessellationFactorRingBufferBaseAddress` — `ln33zjBrfjk`
- `sceGnmUpdatePsShader350` — `mLVL7N7BVBg`
- `sceGnmGetShaderProgramBaseAddress` — `nEyFbYUloIM`
- `sceGnmDispatchInitDefaultHardwareState` — `nF6bFRUBRAU`
- `sceGnmUpdateGsShader` — `nLM2i2+65hA`
- `sceGnmGetGpuBlockStatus` — `oL4hGI1PMpw`
- `sceGnmDrawIndexOffset` — `oYM+YzfCm2Y`
- `sceGnmValidateDispatchCommandBuffers` — `qGP74T5OWJc`
- `sceGnmDebugHardwareStatus` — `qpGITzPE+Zc`
- `sceGnmValidateOnSubmitEnabled` — `rTIV11nMQuM`
- `sceGnmDrawOpaqueAuto` — `stDSYW2SBVM`
- `sceGnmGetGpuInfoStatus` — `tZCSL5ulnB4`
- `sceGnmDrawIndexIndirectCountMulti` — `thbPcG7E7qk`
- `sceGnmSetLsShader` — `vckdzbQ46SI`
- `sceGnmDispatchIndirectOnMec` — `wED4ZXCFJT0`
- `sceGnmSubmitAndFlipCommandBuffers` — `xbxNatawohc`
- `sceGnmDrawInitDefaultHardwareState350` — `yb2cRhagD1I`
- `sceGnmSubmitDone` — `yvZ73uQUqrk`
- `sceGnmSubmitCommandBuffers` — `zwY0YV91TTI`

## `libSceGnmDriver` (3)

- `sceGnmDriverTraceInProgress` — `R6z1xM3pW-w`
- `sceGnmDriverCaptureInProgress` — `TLV4mswiZ4A`
- `sceGnmDriverTriggerCapture` — `d88anrgNoKY`

## `libSceHttp` (40)

- `sceHttpSetEpoll` — `-xm7kZQNpHI`
- `sceHttpSetConnectTimeOut` — `0S9tTH0uqTU`
- `sceHttpGetStatusCode` — `0a2TBNfE3BU`
- `sceHttpCreateTemplate` — `0gYjPTR-6cY`
- `sceHttpGetLastErrno` — `0onIrKx9NIE`
- `sceHttpSendRequest` — `1e2BNwI-XzE`
- `sceHttpDeleteTemplate` — `4I8vEpuEhZ8`
- `sceHttpUnsetEpoll` — `59tL1AQBb8U`
- `sceHttpCreateEpoll` — `6381dWF+xsQ`
- `sceHttpsFreeCaList` — `7WcNoAI9Zcw`
- `sceHttpInit` — `A9cVMUtEp4Y`
- `sceHttpCreateRequestWithURL` — `Aeu5wVKkF9w`
- `sceHttpCreateRequestWithURL2` — `Cnp77podkCU`
- `sceHttpsLoadCert` — `DK+GoXCNT04`
- `sceHttpAddRequestHeader` — `EY28T2bkN7k`
- `sceHttpTerm` — `Ik-KpLTlf7Q`
- `sceHttpsGetSslError` — `JBN6N-EY+3M`
- `sceHttpSetResolveRetry` — `K1d1LqZRQHQ`
- `sceHttpSetCookieRecvCallback` — `Kh6bS2HQKbo`
- `sceHttpReadData` — `P5pdoykPYTk`
- `sceHttpDeleteConnection` — `P6A3ytpsiYc`
- `sceHttpSetChunkedTransferEnabled` — `PDxS48xGQLs`
- `sceHttpSetResolveTimeOut` — `Tc-hAYDKtQc`
- `sceHttpsSetSslVersion` — `U5ExQGyyx9s`
- `sceHttpGetAllResponseHeaders` — `aCYPMSUIaP8`
- `sceHttpsEnableOption` — `f42K37mm5RM`
- `sceHttpsGetCaList` — `gcUjwU3fa0M`
- `sceHttpSetRedirectCallback` — `h9wmFZX4i-4`
- `sceHttpAbortRequest` — `hvG6GfBMXg8`
- `sceHttpSetInflateGZIPEnabled` — `i9mhafzkEi8`
- `sceHttpsDisableOption` — `mSQCxzWTwVI`
- `sceHttpWaitRequest` — `qISjDHrxONc`
- `sceHttpDeleteRequest` — `qe7oZ+v4PWA`
- `sceHttpCreateConnectionWithURL` — `qgxDBjorUxs`
- `sceHttpSetNonblock` — `s2-NPIvz+iA`
- `sceHttpDestroyEpoll` — `wYhXVfS2Et4`
- `sceHttpSetSendTimeOut` — `xegFfZKBVlw`
- `sceHttpSetRecvTimeOut` — `yigr4V0-HTM`
- `sceHttpGetResponseContentLength` — `yuO2H2Uvnos`
- `sceHttpsUnloadCert` — `zXqcE0fizz0`

## `libSceIme` (8)

- `sceImeUpdate` — `-4GCfYdNF1s`
- `sceImeDialogGetStatus` — `IADmD4tScBY`
- `sceImeDialogInit` — `NUeBrN7hzf0`
- `sceImeKeyboardClose` — `PMVehSlfZ94`
- `sceImeKeyboardOpen` — `eaFXjfJv3xs`
- `sceImeDialogTerm` — `gyTyVn+bXMw`
- `sceImeDialogAbort` — `oBmw4xrmfKs`
- `sceImeDialogGetResult` — `x01jxu+vxlc`

## `libSceLibcInternal` (15)

- `sceLibcMspaceCreate` — `-hn1tcVHq5Q`
- `sceLibcMspaceCalloc` — `LYo3GhIlB38`
- `sceLibcMspaceMalloc` — `OJjm-QOIHlI`
- `Need_sceLibc` — `P330P3dFF68`
- `sceLibcMspaceFree` — `Vla-Z+eXlxo`
- `sceLibcMspaceDestroy` — `W6SiVSiCDtI`
- `sceRazorIsLoaded` — `f33OrruQYbM`
- `sceLibcMspaceMallocUsableSize` — `fEoW6BJsPt4`
- `sceLibcMspaceRealloc` — `gigoVHZvVPE`
- `sceLibcMspaceMemalign` — `iF1iQHzxBJU`
- `sceLibcMspaceMallocStatsFast` — `k04jLXu3+Ic`
- `sceLibcMspaceMallocStats` — `mfHdJTIvhuo`
- `sceLibcMspaceReallocalign` — `p6lrRW8-MLY`
- `sceLibcMspacePosixMemalign` — `qWESlyXMI3E`
- `sceRazorCaptureImmediate` — `u9YKpRRHe-M`

## `libSceMsgDialog` (5)

- `sceMsgDialogUpdateStatus` — `6fIC3XKt2k0`
- `sceMsgDialogGetResult` — `Lr8ovHH9l6A`
- `sceMsgDialogOpen` — `b06Hh0DPEaE`
- `sceMsgDialogTerminate` — `ePw-kqZmelo`
- `sceMsgDialogInitialize` — `lDqxaY1UbEo`

## `libSceNet` (36)

- `sceNetSetsockopt` — `2mKX2Spso7I`
- `sceNetRecvfrom` — `304ooNZxWDY`
- `sceNetSocketClose` — `45ggEzakPJQ`
- `sceNetGetMacAddress` — `6Oc0bLsIYe0`
- `sceNetInetPton` — `8Kcp5d-q1Uo`
- `sceNetRecv` — `9wO9XrMsNhc`
- `sceNetResolverAbort` — `AzqoBha7js4`
- `sceNetResolverCreate` — `C4UgDHHPvdw`
- `sceNetErrnoLoc` — `HQOwnfMGipQ`
- `sceNetEpollDestroy` — `Inp1lfL+Jdw`
- `sceNetResolverGetError` — `J5i3hiLJMPk`
- `sceNetPoolDestroy` — `K7RlrTkI-mw`
- `sceNetResolverStartNtoa` — `Nd91WaWmG2w`
- `sceNetInit` — `Nlev7Lg8k3A`
- `sceNetConnect` — `OXXX4mUk3uk`
- `sceNetAccept` — `PIWqhn9oSxc`
- `sceNetSocket` — `Q4qBuN-c0ZM`
- `sceNetEpollCreate` — `SF47kB2MNTo`
- `sceNetGetpeername` — `TCkRD0DWNLg`
- `sceNetShutdown` — `TSM6whtekok`
- `sceNetShowNetstat` — `WxislcDAW5I`
- `sceNetEpollControl` — `ZVw46bsasAk`
- `sceNetBind` — `bErx49PgxyY`
- `sceNetSend` — `beRjXBn-z+o`
- `sceNetTerm` — `cTGkc6-TBlI`
- `sceNetPoolCreate` — `dgJBaeJnGpo`
- `sceNetEpollWait` — `drjIbDbA7UQ`
- `sceNetSendto` — `gvD1greCu0A`
- `sceNetGetSockInfo` — `hLuXdjHnhiI`
- `sceNetGetsockname` — `hoOAofhhRvE`
- `sceNetHtons` — `iWQWrwiSt8A`
- `sceNetShowIfconfig` — `k1V1djYpk7k`
- `sceNetResolverDestroy` — `kJlYH5uMAWI`
- `sceNetListen` — `kOj1HiAGE54`
- `sceNetEtherNtostr` — `v6M4txecCuo`
- `sceNetGetsockopt` — `xphrZusl78E`

## `libSceNetCtl` (6)

- `sceNetCtlGetResult` — `0cBgduPRR+M`
- `sceNetCtlUnregisterCallback` — `Rqm2OnZMCz0`
- `sceNetCtlRegisterCallback` — `UJ+Z7Q+4ck0`
- `sceNetCtlCheckCallback` — `iQw3iQPhvUQ`
- `sceNetCtlGetInfo` — `obuxdTiwkF8`
- `sceNetCtlGetState` — `uBPlr0lbuiI`

## `libSceNgs2` (8)

- `sceNgs2RackGetVoiceHandle` — `MwmHz8pAdAo`
- `sceNgs2RackCreateWithAllocator` — `U546k6orxQo`
- `sceNgs2SystemRender` — `i0VnXM-C9fc`
- `sceNgs2RackDestroy` — `lCqD7oycmIM`
- `sceNgs2SystemCreateWithAllocator` — `mPYgU4oYpuY`
- `sceNgs2VoiceGetStateFlags` — `rEh728kXk3w`
- `sceNgs2SystemDestroy` — `u-WrYDaJA3k`
- `sceNgs2VoiceControl` — `uu94irFOGpA`

## `libSceNp*` (56)

- `sceNpInGameMessageDeleteHandle` — `+anuSx2avHQ`
- `sceNpCommerceDialogInitialize` — `0aR2aWmQal4`
- `sceNpTusCreateNpTitleCtxA` — `1n-dGukBgnY`
- `sceNpTrophyUnlockTrophy` — `28xmRUFao68`
- `sceNpTusGetMultiSlotVariableAAsync` — `2BnPSY1Oxd8`
- `sceNpTusAbortRequest` — `2eq1bMwgZYo`
- `sceNpCheckCallback` — `3Zl8BePTh9Y`
- `sceNpTusCreateRequest` — `3bh2aBvvmvM`
- `sceNpTusSetDataAAsync` — `4u58d6g6uwU`
- `sceNpAuthCreateRequest` — `6bwFkosYRQg`
- `sceNpCheckNpAvailabilityA` — `8Z2Jc5GvGDI`
- `sceNpTusDeleteRequest` — `CcIH40dYS88`
- `sceNpCommerceShowPsStoreIcon` — `DHmwsa6S8Tc`
- `sceNpTssGetDataAsync` — `DS2yu3Sjj1o`
- `sceNpCommerceDialogOpen` — `DfSCDRA3EjY`
- `sceNpTrophyDestroyContext` — `E1Wrwd07Lr8`
- `sceNpSetNpTitleId` — `Ec63y59l9tw`
- `sceNpInGameMessageInitialize` — `GFhVUpRmbHE`
- `sceNpTrophyDestroyHandle` — `GNcF4oidY0Y`
- `sceNpTusDeleteNpTitleCtx` — `H3uq7x0sZOI`
- `sceNpAuthDeleteRequest` — `H8wG9Bk-nPc`
- `sceNpInGameMessagePrepareA` — `IkL62FMpIpo`
- `sceNpGetAccountCountryA` — `JT+t00a3TxA`
- `sceNpTrophyGetTrophyUnlockState` — `LHuSmO3SLd8`
- `sceNpCommerceDialogUpdateStatus` — `LR5cwFMMCVE`
- `sceNpUnregisterStateCallbackA` — `M3wFXbYQtAA`
- `sceNpAuthCreateAsyncRequest` — `N+mr7GjTvr8`
- `sceNpCommerceDialogClose` — `NU3ckGHMFXo`
- `sceNpAbortRequest` — `OzKvTvg3ZYU`
- `sceNpInGameMessageSendDataA` — `PQDFxcnqxtw`
- `sceNpDeleteRequest` — `S7QTn72PrDw`
- `sceNpTrophyRegisterContext` — `TJCAxto9SEU`
- `sceNpGetOnlineId` — `XDncXQIJUSk`
- `sceNpTrophyCreateContext` — `XbkjbobZlCY`
- `sceNpTrophyAbortHandle` — `aTnHs7W-9Uk`
- `sceNpInGameMessageTerminate` — `bMG3cVmUmuk`
- `sceNpAuthAbortRequest` — `cE7wIsqXdZ8`
- `sceNpCommerceHidePsStoreIcon` — `dsqCVsNM0Zg`
- `sceNpGetState` — `eQH7nWPcAgc`
- `sceNpCreateAsyncRequest` — `eiqMCt9UshI`
- `sceNpAuthPollAsync` — `gjSyfzSsDcE`
- `sceNpTssCreateNpTitleCtxA` — `lBtrk+7lk14`
- `sceNpCommerceDialogTerminate` — `m-I92Ab50W8`
- `sceNpGetParentalControlInfoA` — `m9L3O6yst-U`
- `sceNpGetNpId` — `p-o74CnoNzY`
- `sceNpTrophyCreateHandle` — `q7U6tEAQf7c`
- `sceNpAuthGetAuthorizationCodeA` — `qAUXQ9GdWp8`
- `sceNpRegisterStateCallbackA` — `qQJfO8HAiaY`
- `sceNpCommerceDialogGetResult` — `r42bWcQbtZY`
- `sceNpCheckPlus` — `r6MyYJkryz8`
- `sceNpGetAccountIdA` — `rbknaUjpqWo`
- `sceNpInGameMessageCreateHandle` — `s4UEa5iBJdc`
- `sceNpTusPollAsync` — `t7b6dmpQNiI`
- `sceNpPollAsync` — `uqcPJLWL08M`
- `sceNpTusGetDataAAsync` — `xzG8mG9YlKY`
- `sceNpTusSetMultiSlotVariableAAsync` — `ypMObSwfcns`

## `libSceNpToolkit2 (C++)` (21)

- `_ZN3sce7Toolkit2NP2V24Core7Request10InitParamsD1Ev` — `-bAjEe-hdCg`
- `_ZN3sce4Json12MemAllocatorC2Ev` — `-hJRce8wn1U`
- `_ZN3sce7Toolkit2NP2V24Core8ResponseINS3_5EmptyEED1Ev` — `30Zxe35LtBg`
- `_ZN3sce7Toolkit2NP2V24Core12ResponseBase13getReturnCodeEv` — `5-UHpg8s00I`
- `_ZN3sce7Toolkit2NP2V24Core23getFunctionTypeAsStringENS3_12FunctionTypeERNS3_15StringifyResultE` — `7IHg-sW3Ez8`
- `_ZN3sce7Toolkit2NP2V24Core15StringifyResultD1Ev` — `BNYc2zKvxyM`
- `_ZN3sce4Json11Initializer10initializeEPKNS0_13InitParameterE` — `Cxwy7wHq4J0`
- `_ZN3sce7Toolkit2NP2V28Presence7Request11SetPresenceC1Ev` — `H8cQuFAzgU4`
- `_ZN3sce7Toolkit2NP2V28Presence7Request11SetPresenceD1Ev` — `HeDIXZsguvA`
- `_ZN3sce7Toolkit2NP2V24Core4initERKNS3_7Request10InitParamsE` — `LLdnqVnnNBQ`
- `_ZN3sce4Json12MemAllocatorD2Ev` — `OcAgPxcq5Vk`
- `_ZN3sce4Json11InitializerD1Ev` — `RujUxbr3haM`
- `_ZN3sce4Json11InitializerC1Ev` — `cK6bYHf-Q5E`
- `_ZN3sce4Json12MemAllocator11notifyErrorEimPv` — `i-XwZjw0OOY`
- `_ZN3sce7Toolkit2NP2V24Core12ResponseBase14getServerErrorEv` — `kxzokJHZ2nY`
- `_ZN3sce7Toolkit2NP2V28Presence7Request19LocalizedGameStatusC1Ev` — `s5o2MRVhjkA`
- `_ZN3sce7Toolkit2NP2V24Core15StringifyResultC1Ev` — `sZ8FuTrbhUc`
- `_ZN3sce7Toolkit2NP2V24Core8ResponseINS3_5EmptyEEC1Ev` — `tlpXm5KLgqk`
- `_ZN3sce7Toolkit2NP2V24Core7Request10InitParamsC1Ev` — `vbh-MWtjMh4`
- `_ZN3sce7Toolkit2NP2V28Presence11setPresenceERKNS3_7Request11SetPresenceEPNS2_4Core8ResponseINS8_5EmptyEEE` — `xCg+igDBo3Q`
- `_ZN3sce7Toolkit2NP2V24Core20getErrorCodeAsStringEiRNS3_15StringifyResultE` — `xJIUb8Mfpqc`

## `libScePad` (7)

- `scePadClose` — `6ncge5+l5Qs`
- `scePadSetLightBar` — `RR4novUEENY`
- `scePadReadState` — `YndgXqQVV7c`
- `scePadGetControllerInformation` — `gjP9-KQzoUk`
- `scePadInit` — `hv1luiJrqQM`
- `scePadOpen` — `xk0AcarP3V4`
- `scePadSetVibration` — `yFVnOdGxvZY`

## `libScePlayGo` (6)

- `scePlayGoPrefetch` — `-Q1-u1a7p0g`
- `scePlayGoSetInstallSpeed` — `4AAcTU9R3XM`
- `scePlayGoOpen` — `M1Gma1ocrGE`
- `scePlayGoTerminate` — `MPe0EeBGM-E`
- `scePlayGoInitialize` — `ts6GlZOKRrE`
- `scePlayGoGetLocus` — `uWIYLFkkwqk`

## `libScePosix` (50)

- `scePthreadSetspecific` — `+BzXYkqYeLE`
- `scePthreadAttrSetdetachstate` — `-Wreprtu0Qs`
- `scePthreadAttrGetstack` — `-quPa4SEJUw`
- `scePthreadGetprio` — `1tKyG7RlMJo`
- `scePthreadMutexDestroy` — `2Of0f+3mhhE`
- `scePthreadCondInit` — `2Tb92quprl0`
- `scePthreadEqual` — `3PtV6p3QNX4`
- `scePthreadExit` — `3kg7rT0NQIs`
- `scePthreadAttrSetaffinity` — `3qxgM4ezETA`
- `scePthreadAttrSetschedpolicy` — `4+h9EzwKF4I`
- `scePthreadDetach` — `4qGrR6eoP9Y`
- `scePthreadAttrDestroy` — `62KCwEMmzcM`
- `scePthreadCreate` — `6UgtwV+0zb4`
- `scePthreadMutexLock` — `9UK1vLZQft4`
- `scePthreadCondTimedwait` — `BmMjYxmew1w`
- `scePthreadAttrSetstack` — `Bvn74vj6oLo`
- `scePthreadAttrSetschedparam` — `DzES9hQF4f4`
- `scePthreadGetthreadid` — `EI-5-jlq2dE`
- `scePthreadMutexattrInit` — `F8bUHwAG284`
- `scePthreadRename` — `GBUY7ywdULE`
- `scePthreadMutexTimedlock` — `IafI2PxcPnQ`
- `scePthreadCondBroadcast` — `JGgj7Uvrl+A`
- `scePthreadSetcancelstate` — `OAmWq+OHSjw`
- `scePthreadGetschedparam` — `P41kTWUS3EI`
- `scePthreadKeyDelete` — `PrdHuuDekhY`
- `scePthreadAttrGetstackaddr` — `Ru36fiTtJzA`
- `scePthreadYield` — `T72hz6ffq08`
- `scePthreadAttrSetstacksize` — `UTXzJbWhhTE`
- `scePthreadSetprio` — `W0Hpm2X0uPE`
- `scePthreadCondWait` — `WKAXJ4XBPQ4`
- `scePthreadSelf` — `aI+OeCz8xrQ`
- `scePthreadSetaffinity` — `bt3CTBKmGyI`
- `scePthreadMutexInit` — `cmo1RIYva9o`
- `scePthreadAttrSetinheritsched` — `eXbUSpEaTsA`
- `scePthreadGetspecific` — `eoht7mQOCmo`
- `scePthreadCondDestroy` — `g+PZd2hiacg`
- `scePthreadKeyCreate` — `geDaqgH9lTg`
- `scePthreadMutexattrSettype` — `iMp8QpE+XO4`
- `scePthreadCondSignal` — `kDh-NfxgMtE`
- `scePthreadCondattrInit` — `m5-2bsNfv7s`
- `scePthreadAttrInit` — `nsYoNRywwNg`
- `scePthreadSetschedparam` — `oIRFTjoILbg`
- `scePthreadJoin` — `onNY9Byn-W8`
- `scePthreadCancel` — `qBDmpCyGssE`
- `scePthreadGetaffinity` — `rcrVFJsQWRY`
- `scePthreadMutexattrDestroy` — `smWEktiyyG0`
- `scePthreadMutexUnlock` — `tn3VlD0hG60`
- `scePthreadMutexTrylock` — `upoVrzMHFeE`
- `scePthreadCondattrDestroy` — `waPcxYiR3WA`
- `scePthreadAttrGet` — `x1X76arYMxU`

## `libScePosix / libc` (24)

- `pthread_cond_init` — `0TyVk4MSLt0`
- `pthread_cond_timedwait` — `27bAgiJmOh0`
- `pthread_cond_signal` — `2MOy+rUfuhQ`
- `pthread_attr_setstacksize` — `2Q0z6rnBrTE`
- `pthread_mutex_unlock` — `2Z+PpY6CaJg`
- `pthread_mutex_lock` — `7H0iTOciTLo`
- `pthread_attr_setdetachstate` — `E+tyo3lp5Lw`
- `pthread_self` — `EotR8a3ASf4`
- `pthread_getschedparam` — `FIs3-UQT9sg`
- `pthread_exit` — `FJrT5LuUBAU`
- `pthread_mutex_trylock` — `K-jXhbt2gn4`
- `pthread_cond_wait` — `Op8TBGY5KHg`
- `pthread_create` — `OxhIB8LB-PQ`
- `pthread_cond_destroy` — `RXXqi4CtF8w`
- `pthread_setschedparam` — `Xs9hdiD7sAA`
- `pthread_mutexattr_init` — `dQHWEsJtoE4`
- `pthread_attr_setschedparam` — `euKRgm0Vn2M`
- `pthread_mutex_destroy` — `ltCfaGr2JGE`
- `pthread_mutexattr_settype` — `mDmgMOGVUqg`
- `pthread_cond_broadcast` — `mkx2fVhNMsg`
- `gettimeofday` — `n88vx3C5nW8`
- `pthread_mutex_init` — `ttHNfU+qDBU`
- `pthread_attr_init` — `wtkt-teR1so`
- `pthread_attr_destroy` — `zHchY8ft5pk`

## `libSceRandom` (1)

- `sceRandomGetRandomNumber` — `PI7jIZj4pcE`

## `libSceRtc` (3)

- `sceRtcGetCurrentClock` — `8lfvnRMqwEM`
- `sceRtcGetDayOfWeek` — `CyIK-i4XdgQ`
- `sceRtcGetCurrentClockLocalTime` — `ZPD1YOKI+Kw`

## `libSceSaveData` (12)

- `sceSaveDataMount2` — `0z45PIH+SNI`
- `sceSaveDataDialogOpen` — `4tPhsP6FpDI`
- `sceSaveDataSetParam` — `85zul--eGXs`
- `sceSaveDataUmount` — `BMR4F-Uek3E`
- `sceSaveDataDialogUpdateStatus` — `KK3Bdg1RWK0`
- `sceSaveDataDelete` — `S1GkePI17zQ`
- `sceSaveDataInitialize3` — `TywrFKCoLGY`
- `sceSaveDataDialogTerminate` — `YuH2FA7azqQ`
- `sceSaveDataSaveIcon` — `c88Yy54Mx0w`
- `sceSaveDataDirNameSearch` — `dyIhnXq-0SM`
- `sceSaveDataDialogInitialize` — `s9e3+YpRnzw`
- `sceSaveDataDialogGetResult` — `yEiJ-qqr6Cg`

## `libSceSharePlay` (3)

- `sceSharePlayTerminate` — `UaLjloJinow`
- `sceSharePlaySetProhibition` — `co2NCj--pnc`
- `sceSharePlayInitialize` — `isruqthpYcw`

## `libSceSsl` (8)

- `sceSslTerm` — `0K1yQ6Lv-Yc`
- `sceSslGetNameEntryInfo` — `7RBSTKGrmDA`
- `sceSslGetIssuerName` — `7whYpYfHP74`
- `sceSslGetSerialNumber` — `DOwXL+FQMEY`
- `sceSslGetNameEntryCount` — `R1ePzopYPYM`
- `sceSslFreeSslCertName` — `RwXD8grHZHM`
- `sceSslGetSubjectName` — `dQReuBX9sD8`
- `sceSslInit` — `hdpVEUDFW3s`

## `libSceSysmodule` (3)

- `sceSysmoduleUnloadModule` — `eR2bZFAAU0Q`
- `sceSysmoduleIsLoaded` — `fMP5NHUOaMk`
- `sceSysmoduleLoadModule` — `g8cM39EUZ6o`

## `libSceSystemService` (6)

- `sceSystemServiceGetDisplaySafeAreaInfo` — `1n37q1Bvc5Y`
- `sceSystemServiceReceiveEvent` — `656LMQSrg6U`
- `sceSystemServiceLoadExec` — `JoBqSQt1yyA`
- `sceSystemServiceHideSplashScreen` — `Vo5V8KAwCmk`
- `sceSystemServiceParamGetInt` — `fZo48un7LK4`
- `sceSystemServiceGetStatus` — `rPo6tV8D9bM`

## `libSceUserService` (5)

- `sceUserServiceGetUserName` — `1xxcMiGu2fo`
- `sceUserServiceGetInitialUser` — `CdWp0oHWGr0`
- `sceUserServiceTerminate` — `bwFjS+bX9mA`
- `sceUserServiceInitialize` — `j3YMu1MVNNo`
- `sceUserServiceGetEvent` — `yH17Q6NWtVg`

## `libSceVideoOut` (10)

- `sceVideoOutSetFlipRate` — `CBiu4mCE1DA`
- `sceVideoOutAddFlipEvent` — `HXzjK9yI30k`
- `sceVideoOutSubmitChangeBufferAttribute` — `IOdgHlCGU-k`
- `sceVideoOutConfigureOutputMode_` — `N1bEoJ4SRw4`
- `sceVideoOutSubmitFlip` — `U46NwOiJpys`
- `sceVideoOutOpen` — `Up36PTk687E`
- `sceVideoOutSetBufferAttribute` — `i6-sR91Wt-4`
- `sceVideoOutGetDeviceCapabilityInfo_` — `kGVLc3htQE8`
- `sceVideoOutModeSetAny_` — `pjkDsgxli6c`
- `sceVideoOutRegisterBuffers` — `w3BY+tAEiQY`

## `libSceVideoRecording` (1)

- `sceVideoRecordingSetInfo` — `Fc8qxlKINYQ`

## `libSceVoice` (11)

- `sceVoiceStart` — `54phPH2LZls`
- `sceVoiceInit` — `9TrhuGzberQ`
- `sceVoiceStop` — `Ao2YNSA7-Qo`
- `sceVoiceGetPortInfo` — `CrLqDwWLoXM`
- `sceVoiceSetVolume` — `QBFoAIjJoXQ`
- `sceVoiceWriteToIPort` — `YeJl6yDlhW0`
- `sceVoiceDisconnectIPortFromOPort` — `ajVj3QG2um4`
- `sceVoiceDeletePort` — `b7kJI+nx2hg`
- `sceVoiceSetMuteFlag` — `gwUynkEgNFY`
- `sceVoiceCreatePort` — `nXpje5yNpaE`
- `sceVoiceConnectIPortToOPort` — `oV9GAdJ23Gw`

## `libc / libc++ / libm` (162)

- `memmove` — `+P6FRGH4LfA`
- `ungetc` — `-LFO7jhD5CE`
- `cosf` — `-P6FNMzk2Kc`
- `strspn` — `-kU6bB4M-+k`
- `modf` — `0WMHDb5Dt94`
- `localeconv` — `0hlfW1O4Aa4`
- `wcsncpy` — `0nV21JjYCH8`
- `sleep` — `0wu33hunNdE`
- `powf` — `1D0H2KNjshE`
- `sscanf` — `1Pk0qZQGeWo`
- `_Stdin` — `1TDo-ImqkJc`
- `gmtime` — `1mecP7RgI2A`
- `_Getptolower` — `1uJgoVq3bQU`
- `cos` — `2WE3BTYVwKM`
- `calloc` — `2X5agFjKxMc`
- `_Stdout` — `2sWzhYqFH4E`
- `strtod` — `2vDqwBlpF-o`
- `__cxa_guard_acquire` — `3GPpjQdAMTw`
- `rewind` — `3QIPIh-GDjw`
- `accept` — `3e+4Iv7IJ8U`
- `_Mtx_destroy` — `5Lf51jvohTQ`
- `strtoull` — `5OqszGpy7Mg`
- `strncpy` — `6sJWiWSRuqk`
- `wcstod` — `7-a7sBHeUQ8`
- `asin` — `7Ly52zaL44Q`
- `fmodf` — `88Vv-AzHVj8`
- `atexit` — `8G2LB+A3rzg`
- `vsnwprintf_s` — `8SKVXgeK1wY`
- `wcstok` — `8ngzWNZzFJU`
- `memchr` — `8u8lPzUEq+U`
- `memset` — `8zTFvBIAIN8`
- `expf` — `8zsu04XNsZ4`
- `__error` — `9BcDykPmo1I`
- `pow` — `9LCjpWyQ5Zc`
- `__cxa_guard_release` — `9rAeANT2tyE`
- `strrchr` — `9yDWMxEFdJU`
- `qsort` — `AEJdIVZTEmo`
- `fgetc` — `AEuF3F2f8TA`
- `ferror` — `AHxyhN96dy4`
- `strcasecmp` — `AV6ipCNa4Rw`
- `_Iswctype` — `CyXs2l-1kNA`
- `roundf` — `DDHG1a6+3q0`
- `_Towctrans` — `DbEnA+MnVIw`
- `memcmp` — `DfivPArhucg`
- `_ZSt13_Execute_onceRSt9once_flagPFiPvS1_PS1_ES1_` — `DiGVep5yB5w`
- `stat` — `E6ao34wPw+U`
- `wcsncmp` — `E8wCoUEbfzk`
- `atan2f` — `EH-x713A99c`
- `perror` — `EMutwaQ34Jo`
- `recv` — `Ez8xjo9UF4E`
- `wcschr` — `Ezzq78ZgHPs`
- `wcscpy` — `FM5NPnLqBc8`
- `asinf` — `GZWjF-YIFFk`
- `_Stderr` — `H8AprKeZtNg`
- `sin` — `H8ya2H00jbI`
- `swscanf` — `HNnWdT43ues`
- `atan2` — `HUbZmOnT-Dg`
- `getpid` — `HoLVWNanBBc`
- `acos` — `JBcgYuW8lPU`
- `_WStoul` — `JhVR7D4Ax6Y`
- `ldexp` — `JrwFIMzKNr0`
- `wcscat` — `KZm8HUIX2Rw`
- `malloc_stats_fast` — `KuOuD58hqn4`
- `abort` — `L1SBTkC+Cvw`
- `strcat` — `Ls4tzzhimqQ`
- `feof` — `LxcEU+ICu8U`
- `__cxa_decrement_exception_refcount` — `MQFPAqQPt1s`
- `fflush` — `MUjC4lbHrK4`
- `fwrite` — `MpxhMh8QFro`
- `exp` — `NVadfnzQhHQ`
- `wprintf` — `OGVdXU3E-xg`
- `atan` — `OXmauLdQ8kY`
- `__stack_chk_fail` — `Ou3iL1abvng`
- `strcmp` — `Ovb2dSJOAuE`
- `__cxa_increment_exception_refcount` — `PsrRUg671K0`
- `vsnprintf` — `Q2V+iqvjgC0`
- `memcpy` — `Q3VBxCXhUHs`
- `sinf` — `Q4rRL34CEeE`
- `__isfinitef` — `Q8pvJimUWis`
- `acosf` — `QI-x0SL8jhw`
- `clock` — `QZP6I9ZZxpE`
- `ftell` — `Qazy8LmXTvw`
- `usleep` — `QcteRwbsnV0`
- `fputs` — `QrZZdJ8XsX0`
- `logf` — `RQXLbdT2lc4`
- `atof` — `SRI6S9B+-a4`
- `strlcpy` — `SfQIZcqvvms`
- `tan` — `T7uyNqP7vQA`
- `memalign` — `Ujf3KzMvRmI`
- `strtoll` — `VOBg+iNwB-4`
- `srand` — `VPbJwTCgME0`
- `wcsstr` — `WDpobjImAb4`
- `wcslen` — `WkkeywLJcgU`
- `log10` — `WuMbPBKN1TU`
- `catchReturnFromMain` — `XKRegsFpEpk`
- `realloc` — `Y7aJ1uydPMo`
- `puts` — `YQ0navp+YIc`
- `_Mtx_init` — `YaHc3GS7y7g`
- `abs` — `Ye20uNnlglA`
- `tanf` — `ZE6RNL+eLbk`
- `fputc` — `aZK8lNei-Qw`
- `frexpf` — `aaDMGGkXFxo`
- `strncmp` — `aesyjrHVWy4`
- `_ZSt14_Throw_C_errori` — `bRujIheWlB0`
- `_init_env` — `bzQExy189ZI`
- `rand` — `cpCOXWMgha0`
- `snprintf` — `eLdDw6l0-bU`
- `_ZSt11_Xbad_allocv` — `eT2UsmTewbU`
- `localtime` — `efhK-YSUYYQ`
- `strtok_r` — `enqPGLfmVNU`
- `__stack_chk_guard` — `f7uOxY9mM1U`
- `fprintf` — `fffwELXNVFA`
- `localtime_s` — `fiiNDnNBKVY`
- `wcsrchr` — `g3ShSirD50I`
- `malloc` — `gQX+4GDQjpM`
- `printf` — `hcuQgD53UxM`
- `_Mtx_lock` — `iS4aWbUonl0`
- `strlen` — `j4ViWNHEgww`
- `sincos` — `jMB7EFyu30Y`
- `vsprintf` — `jbz9I9vkqkk`
- `frexp` — `kA-TdiOCsaY`
- `strcpy` — `kiZSXIWd9vg`
- `ldexpf` — `kn0yiYeExgA`
- `__isnanf` — `lA94ZgT+vMM`
- `fread` — `lbB+UlZqVG0`
- `log10f` — `lhpd6Wk6ccs`
- `strtol` — `mXlxhmLNMPg`
- `_FDtest` — `mnufPlYbnN0`
- `mktime` — `n7AepwR0s34`
- `_Wctob` — `oK6C1fys3dU`
- `strchr` — `ob5xAW4ln-0`
- `_ZSt14_Xout_of_rangePKc` — `ozMAr28BwSY`
- `fmod` — `pKwslsMUmSk`
- `wcscmp` — `pNtJdE3x49E`
- `strncasecmp` — `pXvbDfchu6k`
- `sincosf` — `pztV4AF18iI`
- `_Stoull` — `q+9E0X3aWpU`
- `strcspn` — `q0F6yS-rCms`
- `__cxa_rethrow_primary_exception` — `qKQiNX91IGo`
- `_ZSt9terminatev` — `qYhnoevd9bI`
- `fseek` — `rQFVBXp-Cxg`
- `vsnprintf_s` — `rWSuTWY2JN0`
- `_Getptoupper` — `rcQCUr0EaRU`
- `log` — `rtV7-jWC6Yg`
- `_Getpctype` — `sUP1hBaouOw`
- `free` — `tIhsqj0qsFE`
- `_ZSt14_Xlength_errorPKc` — `tQIo+GIPklo`
- `sprintf` — `tcVi5SivF7Q`
- `__cxa_atexit` — `tsvEmnenz48`
- `exit` — `uMei1W9uyNo`
- `fclose` — `uodLYyUip20`
- `__tls_get_addr` — `vNe1w4diLCs`
- `strstr` — `viiwFMaNamA`
- `fwide` — `w6Aq68dFoP4`
- `time` — `wLlFkwG9UcQ`
- `atanf` — `weDug8QD-lE`
- `exp2f` — `wuAQt-j+p4o`
- `sprintf_s` — `xEszJVGpybs`
- `fopen` — `xeYO4u7uyJ0`
- `labs` — `xzZiQgReRGE`
- `_Stoul` — `zlfEH8FmyUA`
- `__cxa_pure_virtual` — `zr094EQ39Ww`

## `libkernel` (44)

- `sceKernelReadTsc` — `-2IRUCO--PM`
- `sceKernelUtimes` — `0Cq8ipKr9n0`
- `sceKernelPollSema` — `12wOHk8ywb0`
- `sceKernelCreateSema` — `188x57JYp0g`
- `sceKernelOpen` — `1G3lF1Gg1k8`
- `sceKernelGetTscFrequency` — `1j3S3n-tTW4`
- `sceKernelUsleep` — `1jfXLRVzisc`
- `sceKernelCancelSema` — `4DM06U2BNEY`
- `sceKernelGetProcessTime` — `4J2sUJmuHZQ`
- `sceKernelSignalSema` — `4czppHBiriw`
- `sceKernelWrite` — `4wSze92BhLI`
- `sceKernelClearEventFlag` — `7uhBFWRAS60`
- `sceKernelDeleteEventFlag` — `8mql9OcQnd4`
- `sceKernelUnlink` — `AUXVxWeJU-A`
- `sceKernelGetProcessTimeCounterFrequency` — `BNowx2l588E`
- `sceKernelCreateEventFlag` — `BpFoboUJoZU`
- `sceKernelRead` — `Cg4srZ6TKbU`
- `sceKernelCreateEqueue` — `D0OdFMjp46I`
- `sceKernelSetVirtualRangeName` — `DGMG3JshrZU`
- `sceKernelSetEventFlag` — `IOnSvHzqu6A`
- `sceKernelWaitEventFlag` — `JTvBflhYazQ`
- `sceKernelMapDirectMemory` — `L-Q3LEjIbgA`
- `sceKernelReleaseDirectMemory` — `MBuItvba6z8`
- `sceKernelMapNamedDirectMemory` — `NcaWUxfMNIQ`
- `sceKernelClockGettime` — `QBi7HCK03hw`
- `sceKernelNanosleep` — `QvsZxomvUHs`
- `sceKernelDeleteSema` — `R1Jvn8bSCW8`
- `sceKernelAddHRTimerEvent` — `R74tt43xP6k`
- `sceKernelFcntl` — `SoZkxZkCHaw`
- `sceKernelClose` — `UK2Tl2DWUns`
- `sceKernelGetCpumode` — `VOx8NGmHXTs`
- `sceKernelQueryMemoryProtection` — `WFcfL2lzido`
- `sceKernelIsNeoMode` — `WslcK1FQcGI`
- `sceKernelWaitSema` — `Zxa0VhQVTsk`
- `sceKernelStat` — `eV9wAD2riIA`
- `sceKernelGettimeofday` — `ejekcaNQNq0`
- `sceKernelGetProcessTimeCounter` — `fgxnMeTNUtY`
- `sceKernelWaitEqueue` — `fzyMKs9kim0`
- `sceKernelGetCurrentCpu` — `g0VTBxfJyu0`
- `sceKernelDeleteEqueue` — `jpFjmgAC5AE`
- `sceKernelIsProspero` — `mpxAdqW7dKY`
- `sceKernelGetDirectMemorySize` — `pO96TwzOm5E`
- `sceKernelAllocateDirectMemory` — `rTXw65xmLIA`
- `sceKernelVirtualQuery` — `rVjRvHJ0X6c`
