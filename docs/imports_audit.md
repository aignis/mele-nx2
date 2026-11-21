# Auditoría de imports del guest (ME1)

697 imports (`out/pd3-gen/import_names.c`). Generado por `tools/audit_imports.py`. «sitios» = sitios de llamada estáticos (`bl/b _fn_0x<site>`) en `out/lift/code_*.s`; «log» = líneas HOST_HLE_CALL/HOST_SYNC_HLE/INIT_HLE de `out/padtest/long1.log` (solo muestrea, no es un histograma completo).

Resumen: implementado: 309, sin handler: 237, stub fijo: 116, fuera de libc_shims: 35

| import | estado | dónde | sitios | llamador principal (sitios) | log |
|---|---|---|---|---|---|
| sceHttpDeleteTemplate | sin handler | unimpl_import() en libc_shims.c | 15 | _fn_0x7c60 (13) | 0 |
| sceHttpDeleteRequest | sin handler | unimpl_import() en libc_shims.c | 11 | _fn_0x7c60 (3) | 0 |
| sceHttpDeleteConnection | sin handler | unimpl_import() en libc_shims.c | 10 | _fn_0x7c60 (4) | 0 |
| sceHttpUnsetEpoll | sin handler | unimpl_import() en libc_shims.c | 10 | _fn_0x9e00 (3) | 0 |
| sceAudio3dObjectUnreserve | sin handler | unimpl_import() en libc_shims.c | 8 | _fn_0x6a1180 (4) | 0 |
| sceHttpDestroyEpoll | sin handler | unimpl_import() en libc_shims.c | 8 | _fn_0x7c60 (6) | 0 |
| sceHttpGetLastErrno | sin handler | unimpl_import() en libc_shims.c | 8 | _fn_0x9e00 (4) | 0 |
| sceHttpsGetSslError | sin handler | unimpl_import() en libc_shims.c | 8 | _fn_0x9e00 (4) | 0 |
| sceHttpsLoadCert | sin handler | unimpl_import() en libc_shims.c | 4 | _fn_0x7c60 (4) | 0 |
| sceNgs2RackDestroy | sin handler | unimpl_import() en libc_shims.c | 4 | _fn_0x16185e0 (2) | 0 |
| sceHttpTerm | sin handler | unimpl_import() en libc_shims.c | 3 | _fn_0x3cc0 (2) | 0 |
| sceHttpsEnableOption | sin handler | unimpl_import() en libc_shims.c | 3 | _fn_0x7c60 (2) | 0 |
| sceMsgDialogTerminate | sin handler | unimpl_import() en libc_shims.c | 3 | _fn_0x1624c10 (3) | 0 |
| scePthreadExit | sin handler | unimpl_import() en libc_shims.c | 3 | _fn_0x205170 (1) | 0 |
| _ZN3sce4Json12MemAllocatorD2Ev | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x162ce00 (1) | 0 |
| _ZN3sce7Toolkit2NP2V24Core12ResponseBase13getReturnCodeEv | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x1625670 (2) | 0 |
| _ZN3sce7Toolkit2NP2V24Core15StringifyResultC1Ev | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x1625670 (2) | 0 |
| _ZN3sce7Toolkit2NP2V24Core15StringifyResultD1Ev | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x1625670 (2) | 0 |
| _ZSt14_Xlength_errorPKc | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x16248a0 (1) | 0 |
| sceAudio3dPortClose | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x6a22a0 (1) | 0 |
| sceAudio3dTerminate | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x6a10a0 (2) | 0 |
| sceGameLiveStreamingEnableLiveStreaming | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x1618450 (1) | 0 |
| sceHttpGetAllResponseHeaders | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x9e00 (1) | 0 |
| sceHttpSetChunkedTransferEnabled | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x7c60 (2) | 0 |
| sceHttpSetConnectTimeOut | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x7c60 (1) | 0 |
| sceHttpSetRecvTimeOut | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x7c60 (1) | 0 |
| sceHttpSetResolveRetry | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x7c60 (1) | 0 |
| sceHttpSetResolveTimeOut | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x7c60 (1) | 0 |
| sceHttpSetSendTimeOut | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x7c60 (1) | 0 |
| sceHttpsDisableOption | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x7c60 (1) | 0 |
| sceHttpsSetSslVersion | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x7c60 (1) | 0 |
| sceImeKeyboardClose | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x15f9c50 (1) | 0 |
| sceNgs2SystemDestroy | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x16185e0 (1) | 0 |
| sceSharePlaySetProhibition | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x1618450 (1) | 0 |
| sceVideoOutConfigureOutputMode_ | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0xa77370 (2) | 0 |
| sceVideoOutModeSetAny_ | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0xa77370 (2) | 0 |
| sceVideoRecordingSetInfo | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x1618450 (1) | 0 |
| sscanf | sin handler | unimpl_import() en libc_shims.c | 2 | _fn_0x119270 (2) | 0 |
| _Mtx_destroy | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x611250 (1) | 0 |
| _ZN3sce4Json11Initializer10initializeEPKNS0_13InitParameterE | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7610a0 (1) | 0 |
| _ZN3sce4Json11InitializerC1Ev | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7610a0 (1) | 0 |
| _ZN3sce4Json12MemAllocatorC2Ev | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7610a0 (1) | 0 |
| _ZN3sce7Toolkit2NP2V24Core12ResponseBase14getServerErrorEv | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1625670 (1) | 0 |
| _ZN3sce7Toolkit2NP2V24Core20getErrorCodeAsStringEiRNS3_15StringifyResultE | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1625670 (1) | 0 |
| _ZN3sce7Toolkit2NP2V24Core23getFunctionTypeAsStringENS3_12FunctionTypeERNS3_15StringifyResultE | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1625670 (1) | 0 |
| _ZN3sce7Toolkit2NP2V24Core4initERKNS3_7Request10InitParamsE | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1648010 (1) | 0 |
| _ZN3sce7Toolkit2NP2V24Core7Request10InitParamsC1Ev | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1648010 (1) | 0 |
| _ZN3sce7Toolkit2NP2V24Core7Request10InitParamsD1Ev | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1648010 (1) | 0 |
| _ZN3sce7Toolkit2NP2V24Core8ResponseINS3_5EmptyEEC1Ev | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x15f92c0 (1) | 0 |
| _ZN3sce7Toolkit2NP2V24Core8ResponseINS3_5EmptyEED1Ev | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1625670 (1) | 0 |
| _ZN3sce7Toolkit2NP2V28Presence11setPresenceERKNS3_7Request11SetPresenceEPNS2_4Core8ResponseINS8_5EmptyEEE | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x15f92c0 (1) | 0 |
| _ZN3sce7Toolkit2NP2V28Presence7Request11SetPresenceC1Ev | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x15f92c0 (1) | 0 |
| _ZN3sce7Toolkit2NP2V28Presence7Request11SetPresenceD1Ev | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x15f92c0 (1) | 0 |
| _ZN3sce7Toolkit2NP2V28Presence7Request19LocalizedGameStatusC1Ev | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x15f92c0 (1) | 0 |
| _ZSt11_Xbad_allocv | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x16248a0 (1) | 0 |
| _ZSt14_Xout_of_rangePKc | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x16248a0 (1) | 0 |
| _ZSt9terminatev | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1648e60 (1) | 0 |
| __cxa_decrement_exception_refcount | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1648010 (1) | 0 |
| __cxa_increment_exception_refcount | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1648010 (1) | 0 |
| __cxa_rethrow_primary_exception | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1648e60 (1) | 0 |
| _init_env | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x80 (1) | 1 |
| accept | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x163dfa0 (1) | 0 |
| catchReturnFromMain | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x80 (1) | 0 |
| recv | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x163e340 (1) | 0 |
| sceAppContentAddcontMount | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x162e2a0 (1) | 0 |
| sceAppContentAppParamGetInt | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1520 (1) | 0 |
| sceAudio3dBedWrite | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x6a1180 (1) | 0 |
| sceAudio3dInitialize | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x64d410 (1) | 0 |
| sceAudio3dObjectReserve | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x6a1180 (1) | 0 |
| sceAudio3dObjectSetAttributes | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x6a1180 (1) | 0 |
| sceAudio3dPortAdvance | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x6a1180 (1) | 0 |
| sceAudio3dPortGetQueueLevel | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x6a1180 (1) | 0 |
| sceAudio3dPortOpen | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x64d410 (1) | 0 |
| sceAudio3dPortPush | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x6a1180 (1) | 0 |
| sceCommonDialogInitialize | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x162e2a0 (1) | 0 |
| sceCoredumpRegisterCoredumpHandler | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x164bc50 (1) | 0 |
| sceCoredumpWriteUserData | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1623aa0 (1) | 0 |
| sceGameLiveStreamingInitialize | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x162e2a0 (1) | 0 |
| sceGameLiveStreamingTerminate | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x162e2a0 (1) | 0 |
| sceGnmDingDong | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x13f550 (1) | 0 |
| sceGnmMapComputeQueue | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x13f510 (1) | 0 |
| sceGnmSetEsShader | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x13bde0 (1) | 0 |
| sceGnmSetGsShader | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x13c060 (1) | 0 |
| sceGnmSetHsShader | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x13be50 (1) | 0 |
| sceGnmSetLsShader | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x13bf90 (1) | 0 |
| sceGnmUpdateGsShader | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x13c0c0 (1) | 0 |
| sceGnmUpdateHsShader | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x13bec0 (1) | 0 |
| sceHttpAddRequestHeader | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7c60 (1) | 0 |
| sceHttpCreateConnectionWithURL | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7c60 (1) | 0 |
| sceHttpCreateEpoll | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7c60 (1) | 0 |
| sceHttpCreateRequestWithURL2 | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7c60 (1) | 0 |
| sceHttpCreateTemplate | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7c60 (1) | 0 |
| sceHttpGetResponseContentLength | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x9e00 (1) | 0 |
| sceHttpGetStatusCode | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x9e00 (1) | 0 |
| sceHttpInit | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x4860 (1) | 0 |
| sceHttpReadData | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0xa940 (1) | 0 |
| sceHttpSendRequest | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0xad20 (1) | 0 |
| sceHttpSetCookieRecvCallback | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7c60 (1) | 0 |
| sceHttpSetEpoll | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7c60 (1) | 0 |
| sceHttpSetInflateGZIPEnabled | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7c60 (1) | 0 |
| sceHttpSetNonblock | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7c60 (1) | 0 |
| sceHttpSetRedirectCallback | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7c60 (1) | 0 |
| sceHttpWaitRequest | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x9e00 (1) | 0 |
| sceHttpsUnloadCert | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x7c60 (1) | 0 |
| sceImeDialogAbort | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1629760 (1) | 0 |
| sceImeDialogGetResult | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1629760 (1) | 0 |
| sceImeDialogGetStatus | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1618110 (1) | 0 |
| sceImeDialogInit | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x15f9c50 (1) | 0 |
| sceImeDialogTerm | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1629760 (1) | 0 |
| sceImeKeyboardOpen | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x15f9c50 (1) | 0 |
| sceImeUpdate | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1618110 (1) | 0 |
| sceKernelAddHRTimerEvent | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x2c250 (1) | 0 |
| sceKernelCancelSema | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x2f190 (1) | 11 |
| sceKernelMapNamedDirectMemory | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x281b0 (1) | 0 |
| sceKernelQueryMemoryProtection | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x281b0 (1) | 0 |
| sceKernelUnlink | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x16416e0 (1) | 0 |
| sceKernelUtimes | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x161dbf0 (1) | 0 |
| sceKernelWrite | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x16416e0 (1) | 0 |
| sceMsgDialogGetResult | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1624c10 (1) | 0 |
| sceMsgDialogInitialize | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1624c10 (1) | 0 |
| sceMsgDialogOpen | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1624c10 (1) | 0 |
| sceMsgDialogUpdateStatus | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x1624c10 (1) | 0 |
| scePlayGoGetLocus | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x16300a0 (1) | 0 |
| scePlayGoInitialize | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x16217c0 (1) | 0 |
| scePlayGoOpen | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x16217c0 (1) | 0 |
| sceRandomGetRandomNumber | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x25500 (1) | 0 |
| sceSharePlayInitialize | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x162e2a0 (1) | 0 |
| sceSharePlayTerminate | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x162e2a0 (1) | 0 |
| sceSslInit | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x47e0 (1) | 0 |
| sceSslTerm | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x4ad0 (1) | 0 |
| sceVideoOutGetDeviceCapabilityInfo_ | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0xa77370 (1) | 0 |
| sceVideoOutOpen | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0xa77370 (1) | 0 |
| sceVideoOutSubmitChangeBufferAttribute | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0xa77370 (1) | 0 |
| stat | sin handler | unimpl_import() en libc_shims.c | 1 | _fn_0x537120 (1) | 0 |
| _FDtest | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| _Mtx_init | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| _Mtx_lock | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| _ZN3sce4Json11InitializerD1Ev | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| _ZN3sce4Json12MemAllocator11notifyErrorEimPv | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| _ZSt14_Throw_C_errori | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| __tls_get_addr | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| pthread_exit | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceAppContentTemporaryDataFormat | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmAddEqEvent | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmBeginWorkload | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmComputeWaitOnAddress | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmComputeWaitSemaphore | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmCreateWorkloadStream | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDebugHardwareStatus | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDeleteEqEvent | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDestroyWorkloadStream | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDingDongForWorkload | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDisableMipStatsReport | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDispatchIndirectOnMec | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDrawIndexIndirectCountMulti | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDrawIndexMultiInstanced | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDrawIndirectCountMulti | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDrawOpaqueAuto | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDriverCaptureInProgress | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDriverTraceInProgress | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmDriverTriggerCapture | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmEndWorkload | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmFlushGarlic | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetEqEventType | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetEqTimeStamp | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetGpuBlockStatus | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetGpuInfoStatus | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetLastWaitedAddress | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetNumTcaUnits | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetOffChipTessellationBufferSize | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetPhysicalCounterFromVirtualized | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetProtectionFaultTimeStamp | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetShaderProgramBaseAddress | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetShaderStatus | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmGetTheTessellationFactorRingBufferBaseAddress | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmInsertDingDongMarker | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmInsertPushColorMarker | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmInsertSetColorMarker | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmIsUserPaEnabled | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmLogicalCuIndexToPhysicalCuIndex | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmLogicalCuMaskToPhysicalCuMask | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmLogicalTcaUnitToPhysical | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmMapComputeQueueWithPriority | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmRequestFlipAndSubmitDone | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmRequestFlipAndSubmitDoneForWorkload | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmRequestMipStatsReportAndReset | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmSetEmbeddedPsShader | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmSetEmbeddedVsShader | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmSetGsRingSizes | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmSetWaveLimitMultipliers | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmSetupMipStatsReport | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmUnmapComputeQueue | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmValidateDisableDiagnostics | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmValidateDisableDiagnostics2 | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmValidateDispatchCommandBuffers | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmValidateDrawCommandBuffers | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmValidateGetDiagnosticInfo | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmValidateGetDiagnostics | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmValidateGetVersion | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmValidateOnSubmitEnabled | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmValidateResetState | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceGnmValidationRegisterMemoryCheckCallback | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceHttpAbortRequest | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceHttpCreateRequestWithURL | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceHttpsFreeCaList | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceHttpsGetCaList | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceKernelPollSema | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceKernelVirtualQuery | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceNgs2RackCreateWithAllocator | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceNgs2RackGetVoiceHandle | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceNgs2SystemCreateWithAllocator | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceNgs2SystemRender | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceNgs2VoiceControl | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceNgs2VoiceGetStateFlags | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| scePlayGoPrefetch | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| scePlayGoSetInstallSpeed | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| scePlayGoTerminate | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceRazorCaptureImmediate | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceRazorIsLoaded | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceSslFreeSslCertName | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceSslGetIssuerName | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceSslGetNameEntryCount | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceSslGetNameEntryInfo | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceSslGetSerialNumber | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceSslGetSubjectName | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceVoiceConnectIPortToOPort | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceVoiceCreatePort | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceVoiceDeletePort | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceVoiceDisconnectIPortFromOPort | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceVoiceGetPortInfo | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceVoiceInit | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceVoiceSetMuteFlag | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceVoiceSetVolume | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceVoiceStart | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceVoiceStop | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| sceVoiceWriteToIPort | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| swscanf | sin handler | unimpl_import() en libc_shims.c | 0 |  | 0 |
| __cxa_atexit | stub fijo | runtime/bare/libc_shims.c:1335 | 1769 | _fn_0x12e7230 (102) | 17 |
| fread | stub fijo | runtime/bare/libc_shims.c:3061 | 139 | _fn_0x688890 (31) | 0 |
| __error | stub fijo | runtime/bare/libc_shims.c:3053 | 34 | _fn_0x536a10 (4) | 0 |
| pthread_mutexattr_init | stub fijo | libc_shims.c: cola de familia (constante) | 19 | _fn_0x45f870 (2) | 0 |
| pthread_mutexattr_settype | stub fijo | libc_shims.c: cola de familia (constante) | 19 | _fn_0x45f870 (2) | 0 |
| sceNetErrnoLoc | stub fijo | runtime/bare/libc_shims.c:2809 | 15 | _fn_0x5fb0 (4) | 0 |
| sceNetSetsockopt | stub fijo | libc_shims.c: cola de familia (constante) | 14 | _fn_0x6a90 (2) | 0 |
| sceNpAuthDeleteRequest | stub fijo | runtime/bare/libc_shims.c:2922 | 10 | _fn_0xe0 (4) | 0 |
| scePthreadAttrInit | stub fijo | libc_shims.c: cola de familia (constante) | 10 | _fn_0x2c490 (1) | 0 |
| sceNetSocketClose | stub fijo | runtime/bare/libc_shims.c:2872 | 9 | _fn_0x5480 (1) | 0 |
| scePthreadAttrSetstacksize | stub fijo | libc_shims.c: cola de familia (constante) | 9 | _fn_0x2cd90 (1) | 0 |
| sceKernelDeleteSema | stub fijo | runtime/bare/libc_shims.c:3095 | 7 | _fn_0x2cc30 (1) | 0 |
| scePthreadAttrDestroy | stub fijo | libc_shims.c: cola de familia (constante) | 7 | _fn_0x2c490 (2) | 0 |
| scePthreadAttrSetaffinity | stub fijo | libc_shims.c: cola de familia (constante) | 7 | _fn_0x2cd90 (1) | 0 |
| scePthreadAttrSetschedparam | stub fijo | libc_shims.c: cola de familia (constante) | 7 | _fn_0x2cd90 (1) | 0 |
| sceNetGetsockopt | stub fijo | libc_shims.c: cola de familia (constante) | 6 | _fn_0x6a90 (2) | 0 |
| sceNetSocket | stub fijo | libc_shims.c: cola de familia (constante) | 6 | _fn_0x72b0 (1) | 0 |
| sceNetEpollCreate | stub fijo | runtime/bare/libc_shims.c:2867 | 5 | _fn_0x5010 (1) | 0 |
| sceNetGetsockname | stub fijo | libc_shims.c: cola de familia (constante) | 5 | _fn_0x65a0 (2) | 0 |
| sceNpAuthAbortRequest | stub fijo | runtime/bare/libc_shims.c:2922 | 5 | _fn_0xe0 (4) | 0 |
| sceNetRecv | stub fijo | libc_shims.c: cola de familia (constante) | 4 | _fn_0x5010 (1) | 0 |
| sceNpAuthPollAsync | stub fijo | libc_shims.c: cola de familia (constante) | 4 | _fn_0x3420 (4) | 0 |
| scePthreadCancel | stub fijo | runtime/bare/libc_shims.c:3081 | 4 | _fn_0x6a10a0 (2) | 0 |
| sceNetBind | stub fijo | libc_shims.c: cola de familia (constante) | 3 | _fn_0x5b70 (1) | 0 |
| sceNetConnect | stub fijo | libc_shims.c: cola de familia (constante) | 3 | _fn_0x5ed0 (1) | 0 |
| sceNetGetSockInfo | stub fijo | runtime/bare/libc_shims.c:2872 | 3 | _fn_0x1618210 (2) | 0 |
| sceNetRecvfrom | stub fijo | libc_shims.c: cola de familia (constante) | 3 | _fn_0x5010 (1) | 0 |
| sceNetSend | stub fijo | libc_shims.c: cola de familia (constante) | 3 | _fn_0x5fb0 (1) | 0 |
| scePthreadAttrSetschedpolicy | stub fijo | libc_shims.c: cola de familia (constante) | 3 | _fn_0x2cd90 (2) | 0 |
| atexit | stub fijo | runtime/bare/libc_shims.c:3070 | 2 | _fn_0x80 (2) | 2 |
| sceAudioOutSetVolume | stub fijo | runtime/bare/libc_shims.c:2685; capa previa runtime/switch/source/lift_hle_io.c:343 | 2 | _fn_0x5eb4f0 (1) | 0 |
| sceKernelClose | stub fijo | runtime/bare/libc_shims.c:2380 | 2 | _fn_0x161fdd0 (1) | 0 |
| sceKernelFcntl | stub fijo | runtime/bare/libc_shims.c:2380 | 2 | _fn_0x6a90 (2) | 0 |
| sceKernelOpen | stub fijo | runtime/bare/libc_shims.c:2576 | 2 | _fn_0x161fdd0 (1) | 0 |
| sceKernelSetVirtualRangeName | stub fijo | runtime/bare/libc_shims.c:2118 | 2 | _fn_0x1629510 (1) | 0 |
| sceNetSendto | stub fijo | libc_shims.c: cola de familia (constante) | 2 | _fn_0x5fb0 (1) | 0 |
| sceNetShutdown | stub fijo | libc_shims.c: cola de familia (constante) | 2 | _fn_0x5480 (1) | 0 |
| sceNpAuthGetAuthorizationCodeA | stub fijo | libc_shims.c: cola de familia (constante) | 2 | _fn_0x2b20 (1) | 0 |
| sceNpGetAccountIdA | stub fijo | libc_shims.c: cola de familia (constante) | 2 | _fn_0x1520 (1) | 0 |
| sceNpGetOnlineId | stub fijo | libc_shims.c: cola de familia (constante) | 2 | _fn_0x1520 (1) | 0 |
| sceNpGetParentalControlInfoA | stub fijo | libc_shims.c: cola de familia (constante) | 2 | _fn_0x1520 (1) | 0 |
| sceNpTrophyAbortHandle | stub fijo | runtime/bare/libc_shims.c:2888 | 2 | _fn_0x1649140 (1) | 0 |
| scePadSetVibration | stub fijo | libc_shims.c: cola de familia (constante) | 2 | _fn_0x16198c0 (1) | 0 |
| scePthreadAttrSetinheritsched | stub fijo | libc_shims.c: cola de familia (constante) | 2 | _fn_0x2cd90 (1) | 0 |
| scePthreadKeyDelete | stub fijo | runtime/bare/libc_shims.c:3081 | 2 | _fn_0x2cc10 (1) | 0 |
| sceSaveDataMount2 | stub fijo | libc_shims.c: cola de familia (constante) | 2 | _fn_0x16416e0 (1) | 0 |
| sceSystemServiceHideSplashScreen | stub fijo | libc_shims.c: cola de familia (constante) | 2 | _fn_0x1398d40 (1) | 0 |
| pthread_attr_destroy | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x204d70 (1) | 0 |
| sceAudioOutInit | stub fijo | runtime/bare/libc_shims.c:2667; capa previa runtime/switch/source/lift_hle_io.c:307 | 1 | _fn_0x164bc50 (1) | 0 |
| sceKernelGetCpumode | stub fijo | runtime/bare/libc_shims.c:2378 | 1 | _fn_0x2cd90 (1) | 0 |
| sceKernelIsNeoMode | stub fijo | runtime/bare/libc_shims.c:2377 | 1 | _fn_0x13f580 (1) | 0 |
| sceKernelIsProspero | stub fijo | runtime/bare/libc_shims.c:3094 | 1 | _fn_0x7610a0 (1) | 0 |
| sceKernelRead | stub fijo | runtime/bare/libc_shims.c:2578 | 1 | _fn_0x161fdd0 (1) | 0 |
| sceKernelStat | stub fijo | runtime/bare/libc_shims.c:2576 | 1 | _fn_0x161fdd0 (1) | 0 |
| sceLibcMspaceCreate | stub fijo | runtime/bare/libc_shims.c:2464 | 1 | _fn_0x1629510 (1) | 0 |
| sceLibcMspaceDestroy | stub fijo | runtime/bare/libc_shims.c:2465 | 1 | _fn_0x16295d0 (1) | 0 |
| sceNetAccept | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x163e080 (1) | 0 |
| sceNetCtlCheckCallback | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x65a0 (1) | 0 |
| sceNetCtlUnregisterCallback | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x4e20 (1) | 0 |
| sceNetGetpeername | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x5720 (1) | 0 |
| sceNetListen | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x163dd70 (1) | 0 |
| sceNetShowIfconfig | stub fijo | runtime/bare/libc_shims.c:2807 | 1 | _fn_0x1618210 (1) | 0 |
| sceNetShowNetstat | stub fijo | runtime/bare/libc_shims.c:2807 | 1 | _fn_0x1618210 (1) | 0 |
| sceNpAuthCreateAsyncRequest | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x2b20 (1) | 0 |
| sceNpAuthCreateRequest | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x1c6de20 (1) | 0 |
| sceNpCheckNpAvailabilityA | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x2e40 (1) | 0 |
| sceNpGetAccountCountryA | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x1520 (1) | 0 |
| sceNpGetNpId | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x39d0 (1) | 0 |
| sceNpRegisterStateCallbackA | stub fijo | runtime/bare/libc_shims.c:2924 | 1 | _fn_0x2770 (1) | 0 |
| sceNpTrophyRegisterContext | stub fijo | runtime/bare/libc_shims.c:2888 | 1 | _fn_0x1626290 (1) | 0 |
| scePadClose | stub fijo | libc_shims.c: cola de familia (constante); capa previa runtime/switch/source/lift_hle_io.c:204 | 1 | _fn_0x1627200 (1) | 0 |
| scePadInit | stub fijo | libc_shims.c: cola de familia (constante); capa previa runtime/switch/source/lift_hle_io.c:189 | 1 | _fn_0x1648010 (1) | 0 |
| scePadOpen | stub fijo | runtime/bare/libc_shims.c:2627; capa previa runtime/switch/source/lift_hle_io.c:194 | 1 | _fn_0x1625d00 (1) | 0 |
| scePadSetLightBar | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x16401d0 (1) | 0 |
| scePthreadAttrGet | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x2c490 (1) | 0 |
| scePthreadAttrGetstack | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x2c490 (1) | 0 |
| scePthreadAttrSetdetachstate | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x11c820 (1) | 0 |
| scePthreadAttrSetstack | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x2cd90 (1) | 0 |
| sceSaveDataDelete | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x1643ef0 (1) | 0 |
| sceSaveDataSaveIcon | stub fijo | runtime/bare/libc_shims.c:2756 | 1 | _fn_0x16416e0 (1) | 0 |
| sceSystemServiceLoadExec | stub fijo | libc_shims.c: cola de familia (constante) | 1 | _fn_0x162e2a0 (1) | 0 |
| sceUserServiceInitialize | stub fijo | libc_shims.c: cola de familia (constante); capa previa runtime/switch/source/lift_hle_io.c:247 | 1 | _fn_0x162e2a0 (1) | 0 |
| sceUserServiceTerminate | stub fijo | libc_shims.c: cola de familia (constante); capa previa runtime/switch/source/lift_hle_io.c:253 | 1 | _fn_0x162e2a0 (1) | 0 |
| __cxa_pure_virtual | stub fijo | runtime/bare/libc_shims.c:1334 | 0 |  | 0 |
| feof | stub fijo | runtime/bare/libc_shims.c:3068 | 0 |  | 0 |
| ferror | stub fijo | runtime/bare/libc_shims.c:3063 | 0 |  | 0 |
| getpid | stub fijo | runtime/bare/libc_shims.c:2452 | 0 |  | 0 |
| malloc_stats_fast | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| pthread_attr_init | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| pthread_attr_setdetachstate | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| pthread_attr_setschedparam | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| pthread_attr_setstacksize | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceFiosArchiveUnmountSync | stub fijo | runtime/bare/libc_shims.c:2058 | 0 |  | 0 |
| sceFiosIOFilterPsarcDearchiver | stub fijo | runtime/bare/libc_shims.c:1877 | 0 |  | 0 |
| sceNpCommerceDialogClose | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpCommerceDialogInitialize | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpCommerceDialogOpen | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpCommerceDialogTerminate | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpCommerceHidePsStoreIcon | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpCommerceShowPsStoreIcon | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpInGameMessageCreateHandle | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpInGameMessagePrepareA | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpInGameMessageSendDataA | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTssCreateNpTitleCtxA | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTssGetDataAsync | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTusAbortRequest | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTusCreateNpTitleCtxA | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTusCreateRequest | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTusDeleteNpTitleCtx | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTusDeleteRequest | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTusGetDataAAsync | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTusGetMultiSlotVariableAAsync | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTusPollAsync | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTusSetDataAAsync | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| sceNpTusSetMultiSlotVariableAAsync | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| scePthreadAttrGetstackaddr | stub fijo | libc_shims.c: cola de familia (constante) | 0 |  | 0 |
| __stack_chk_fail | fuera de libc_shims | runtime/switch/source/lift_dispatch.c:158 | 14961 | _fn_0xe70 (1) | 0 |
| abort | fuera de libc_shims | runtime/switch/source/lift_nro_io.c:297 | 2 | _fn_0x7903c0 (1) | 0 |
| exit | fuera de libc_shims | runtime/switch/source/lift_nro_io.c:297 | 2 | _fn_0x80 (1) | 0 |
| sceVideoOutSetBufferAttribute | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 2 | _fn_0xa77370 (2) | 0 |
| localeconv | fuera de libc_shims | runtime/switch/source/lift_hle_io.c:397 | 1 | _fn_0x43b060 (1) | 0 |
| sceGnmAreSubmitsAllowed | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13f570 (1) | 0 |
| sceGnmDispatchDirect | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13b8b0 (1) | 0 |
| sceGnmDispatchIndirect | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13b930 (1) | 0 |
| sceGnmDispatchInitDefaultHardwareState | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13f5e0 (1) | 0 |
| sceGnmDrawIndex | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13b830 (1) | 0 |
| sceGnmDrawIndexAuto | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13b740 (1) | 0 |
| sceGnmDrawInitToDefaultContextState400 | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13ae70 (1) | 0 |
| sceGnmGetGpuCoreClockFrequency | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13f5d0 (1) | 0 |
| sceGnmInsertWaitFlipDone | fuera de libc_shims | runtime/switch/source/lift_videoout.c:336 | 1 | _fn_0x13d220 (1) | 0 |
| sceGnmSetCsShaderWithModifier | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13c000 (1) | 0 |
| sceGnmSetPsShader350 | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13bc40 (1) | 0 |
| sceGnmSetVsShader | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13bd00 (1) | 0 |
| sceGnmSubmitCommandBuffers | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13f500 (1) | 0 |
| sceGnmSubmitDone | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13f560 (1) | 0 |
| sceGnmUpdatePsShader350 | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13bca0 (1) | 0 |
| sceGnmUpdateVsShader | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0x13bd70 (1) | 0 |
| sceVideoOutRegisterBuffers | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0xa77370 (1) | 0 |
| sceVideoOutSubmitFlip | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 1 | _fn_0xa43a90 (1) | 0 |
| sceGnmDrawIndexIndirect | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 0 |  | 0 |
| sceGnmDrawIndexOffset | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 0 |  | 0 |
| sceGnmDrawIndirect | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 0 |  | 0 |
| sceGnmDrawInitDefaultHardwareState350 | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 0 |  | 0 |
| sceGnmInsertPopMarker | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 0 |  | 0 |
| sceGnmInsertPushMarker | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 0 |  | 0 |
| sceGnmInsertSetMarker | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 0 |  | 0 |
| sceGnmResetVgtControl | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 0 |  | 0 |
| sceGnmSetVgtControl | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 0 |  | 0 |
| sceGnmSubmitAndFlipCommandBuffers | fuera de libc_shims | runtime/switch/source/lift_videoout.c:337 | 0 |  | 0 |
| sceGnmSubmitAndFlipCommandBuffersForWorkload | fuera de libc_shims | runtime/switch/source/lift_videoout.c:338 | 0 |  | 0 |
| sceGnmSubmitCommandBuffersForWorkload | fuera de libc_shims | runtime/bare/gnm/gnm_driver.c | 0 |  | 0 |
| malloc | implementado | runtime/bare/libc_shims.c:1698; capa previa runtime/switch/source/lift_heap.c:74 | 42333 | _fn_0xb3f130 (2439) | 14 |
| memcpy | implementado | runtime/bare/libc_shims.c:1232; capa previa runtime/bare/oodle_hle.c:9 | 9554 | _fn_0x6a5f40 (92) | 11 |
| sceKernelUsleep | implementado | runtime/bare/libc_shims.c:2163; capa previa runtime/switch/source/lift_dispatch.c:207 | 8206 | _fn_0x873740 (6) | 29 |
| _Towctrans | implementado | runtime/bare/libc_shims.c:1166 | 2870 | _fn_0x77dd80 (116) | 0 |
| __cxa_guard_acquire | implementado | runtime/bare/libc_shims.c:1318 | 1863 | _fn_0x123f730 (46) | 0 |
| __cxa_guard_release | implementado | runtime/bare/libc_shims.c:1326 | 1863 | _fn_0x123f730 (46) | 0 |
| memset | implementado | runtime/bare/libc_shims.c:1255; capa previa runtime/bare/oodle_hle.c:22 | 1766 | _fn_0x1490fd0 (37) | 0 |
| memmove | implementado | runtime/bare/libc_shims.c:1244; capa previa runtime/bare/oodle_hle.c:15 | 1165 | _fn_0xdeb20 (41) | 0 |
| wcslen | implementado | runtime/bare/libc_shims.c:1173; capa previa runtime/switch/source/lift_nro_io.c:254 | 1127 | _fn_0x6bcc00 (16) | 20 |
| scePthreadGetthreadid | implementado | runtime/bare/libc_shims.c:2313; capa previa runtime/switch/source/lift_nro_io.c:255 | 769 | _fn_0x12dca80 (32) | 887 |
| wcscmp | implementado | runtime/bare/libc_shims.c:1379 | 641 | _fn_0x13897e0 (17) | 2 |
| scePthreadMutexUnlock | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadMutexUnlock; capa previa runtime/switch/source/lift_nro_io.c:255 | 410 | _fn_0xd37ab0 (9) | 696 |
| scePthreadMutexLock | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadMutexLock; capa previa runtime/switch/source/lift_nro_io.c:254 | 401 | _fn_0xd37ab0 (9) | 645 |
| strcmp | implementado | runtime/bare/libc_shims.c:1268 | 335 | _fn_0x4f8930 (22) | 0 |
| sceKernelGetProcessTimeCounter | implementado | runtime/bare/libc_shims.c:2131 | 332 | _fn_0xb1b660 (16) | 0 |
| roundf | implementado | runtime/bare/libm_shims.c | 322 | _fn_0x1c3efd0 (11) | 0 |
| atan2f | implementado | runtime/bare/libm_shims.c | 287 | _fn_0x1c3efd0 (12) | 0 |
| _WStoul | implementado | runtime/bare/libc_shims.c:1664 | 237 | _fn_0x148d210 (19) | 0 |
| wcsncpy | implementado | runtime/bare/libc_shims.c:1352 | 216 | _fn_0x1569920 (16) | 0 |
| strlen | implementado | runtime/bare/libc_shims.c:1218; capa previa runtime/switch/source/lift_nro_io.c:254 | 211 | _fn_0x35db0 (12) | 1 |
| wcschr | implementado | runtime/bare/libc_shims.c:1392 | 211 | _fn_0x100c390 (31) | 0 |
| wcsstr | implementado | runtime/bare/libc_shims.c:1402 | 205 | _fn_0x1569920 (7) | 4 |
| powf | implementado | runtime/bare/libm_shims.c | 204 | _fn_0x4afc80 (11) | 0 |
| rand | implementado | runtime/bare/libc_shims.c:2451 | 190 | _fn_0x68bb70 (13) | 0 |
| pthread_mutex_unlock | implementado | runtime/bare/libc_shims.c: bloque de familia pthread | 166 | _fn_0x467f10 (6) | 388 |
| pthread_mutex_lock | implementado | runtime/bare/libc_shims.c: bloque de familia pthread | 155 | _fn_0x467f10 (4) | 376 |
| free | implementado | runtime/bare/libc_shims.c:1753; capa previa runtime/switch/source/lift_heap.c:75 | 147 | _fn_0x614c30 (15) | 9 |
| wcstod | implementado | runtime/bare/libm_shims.c | 126 | _fn_0x148d210 (18) | 0 |
| sincosf | implementado | runtime/bare/libm_shims.c | 114 | _fn_0x569560 (7) | 0 |
| scePthreadMutexInit | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadMutexInit | 98 | _fn_0xa516d0 (6) | 8 |
| acosf | implementado | runtime/bare/libm_shims.c | 95 | _fn_0x630dd0 (16) | 0 |
| sinf | implementado | runtime/bare/libm_shims.c; capa previa runtime/switch/source/lift_nro_io.c:254 | 90 | _fn_0x6c30c0 (8) | 0 |
| __isfinitef | implementado | runtime/bare/libm_shims.c | 85 | _fn_0x1043240 (16) | 0 |
| fwrite | implementado | runtime/bare/libc_shims.c:3060 | 81 | _fn_0x664e00 (16) | 0 |
| __isnanf | implementado | runtime/bare/libm_shims.c | 76 | _fn_0x1043240 (16) | 0 |
| fmodf | implementado | runtime/bare/libm_shims.c | 61 | _fn_0x1389480 (9) | 0 |
| sceRtcGetCurrentClockLocalTime | implementado | runtime/bare/libc_shims.c:2383 | 54 | _fn_0x8362d0 (2) | 0 |
| sceRtcGetDayOfWeek | implementado | runtime/bare/libc_shims.c:2453 | 54 | _fn_0x8362d0 (2) | 0 |
| logf | implementado | runtime/bare/libm_shims.c | 53 | _fn_0x320aa0 (1) | 0 |
| log10f | implementado | runtime/bare/libm_shims.c | 41 | _fn_0x691000 (10) | 0 |
| scePthreadMutexDestroy | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadMutexDestroy | 41 | _fn_0x8575f0 (2) | 0 |
| wcscpy | implementado | runtime/bare/libc_shims.c:1352 | 39 | _fn_0x63a850 (6) | 0 |
| calloc | implementado | runtime/bare/libc_shims.c:1729; capa previa runtime/switch/source/lift_heap.c:92 | 36 | _fn_0x614680 (11) | 0 |
| pthread_mutex_destroy | implementado | runtime/bare/libc_shims.c: bloque de familia pthread | 34 | _fn_0x43e820 (2) | 0 |
| tanf | implementado | runtime/bare/libm_shims.c | 33 | _fn_0x1cca9c0 (6) | 0 |
| memcmp | implementado | runtime/bare/libc_shims.c:1261 | 30 | _fn_0xb070 (5) | 0 |
| cosf | implementado | runtime/bare/libm_shims.c | 28 | _fn_0x910100 (3) | 0 |
| expf | implementado | runtime/bare/libm_shims.c | 28 | _fn_0x69a8b0 (10) | 0 |
| strchr | implementado | runtime/bare/libc_shims.c:1575 | 26 | _fn_0x54e320 (3) | 0 |
| sceNetPoolDestroy | implementado | runtime/bare/libc_shims.c:2869 | 25 | _fn_0x3cc0 (20) | 0 |
| sceKernelReadTsc | implementado | runtime/bare/libc_shims.c:2376 | 24 | _fn_0x1c94b20 (4) | 0 |
| sceNpDeleteRequest | implementado | runtime/bare/libc_shims.c:2918 | 24 | _fn_0x5c0 (12) | 0 |
| strncmp | implementado | runtime/bare/libc_shims.c:1275 | 23 | _fn_0x43d0a0 (5) | 0 |
| snprintf | implementado | runtime/bare/libc_shims.c:1826 | 22 | _fn_0x1c8fbf0 (4) | 0 |
| asinf | implementado | runtime/bare/libm_shims.c | 21 | _fn_0x6b20b0 (4) | 0 |
| fseek | implementado | runtime/bare/libc_shims.c:3065 | 21 | _fn_0x682dd0 (4) | 0 |
| pthread_mutex_init | implementado | runtime/bare/libc_shims.c: bloque de familia pthread | 20 | _fn_0x45f870 (2) | 0 |
| qsort | implementado | runtime/bare/libc_shims.c:1515 | 19 | _fn_0x11f6a00 (2) | 0 |
| _Stoul | implementado | runtime/bare/libc_shims.c:1664 | 17 | _fn_0x177f700 (3) | 0 |
| scePthreadSelf | implementado | runtime/bare/libc_shims.c:2307 | 17 | _fn_0x60b4e0 (3) | 11 |
| printf | implementado | runtime/bare/libc_shims.c:1836 | 16 | _fn_0x6a1180 (5) | 0 |
| sceSysmoduleLoadModule | implementado | runtime/bare/libc_shims.c:2539 | 16 | _fn_0x162e2a0 (8) | 0 |
| sin | implementado | runtime/bare/libm_shims.c | 15 | _fn_0x616cf0 (3) | 0 |
| strncpy | implementado | runtime/bare/libc_shims.c:1299 | 13 | _fn_0x15f92c0 (3) | 2 |
| strstr | implementado | runtime/bare/libc_shims.c:1586 | 13 | _fn_0xe70 (5) | 0 |
| fclose | implementado | runtime/bare/libc_shims.c:3062 | 12 | _fn_0x685250 (3) | 0 |
| fopen | implementado | runtime/bare/libc_shims.c:3056 | 12 | _fn_0x194d10 (2) | 0 |
| sceNpAbortRequest | implementado | runtime/bare/libc_shims.c:2918 | 12 | _fn_0xe0 (8) | 0 |
| sceNpPollAsync | implementado | runtime/bare/libc_shims.c:2935 | 12 | _fn_0x2ee0 (12) | 0 |
| sceUserServiceGetInitialUser | implementado | runtime/bare/libc_shims.c:2495; capa previa runtime/switch/source/lift_hle_io.c:261 | 12 | _fn_0x1520 (3) | 0 |
| strcpy | implementado | runtime/bare/libc_shims.c:1284; capa previa runtime/switch/source/lift_nro_io.c:254 | 12 | _fn_0x172490 (2) | 1 |
| _Getpctype | implementado | runtime/bare/libc_shims.c:1482 | 11 | _fn_0xfb10 (4) | 0 |
| atan | implementado | runtime/bare/libm_shims.c | 11 | _fn_0x6191c0 (6) | 0 |
| ftell | implementado | runtime/bare/libc_shims.c:3065 | 11 | _fn_0x665d00 (2) | 0 |
| log | implementado | runtime/bare/libm_shims.c | 11 | _fn_0x6191c0 (6) | 0 |
| pthread_self | implementado | runtime/bare/libc_shims.c:2307 | 11 | _fn_0x43e200 (1) | 0 |
| realloc | implementado | runtime/bare/libc_shims.c:1761; capa previa runtime/switch/source/lift_heap.c:93 | 11 | _fn_0x150130 (2) | 2 |
| scePthreadCreate | implementado | runtime/bare/libc_shims.c:2186 | 11 | _fn_0x2cd90 (1) | 0 |
| scePthreadSetaffinity | implementado | runtime/bare/libc_shims.c:3076 | 11 | _fn_0x60b4e0 (2) | 0 |
| atof | implementado | runtime/bare/libm_shims.c | 10 | _fn_0x177f700 (7) | 0 |
| fmod | implementado | runtime/bare/libm_shims.c | 10 | _fn_0x4cd900 (4) | 0 |
| abs | implementado | runtime/bare/libm_shims.c | 9 | _fn_0x627ef0 (2) | 0 |
| modf | implementado | runtime/bare/libm_shims.c | 9 | _fn_0x296a0 (5) | 0 |
| wprintf | implementado | runtime/bare/libc_shims.c:1837 | 9 | _fn_0x1649e10 (4) | 0 |
| exp | implementado | runtime/bare/libm_shims.c | 8 | _fn_0x619e20 (6) | 0 |
| sceKernelGetProcessTime | implementado | runtime/bare/libc_shims.c:2132 | 8 | _fn_0x64d2a0 (2) | 0 |
| sceNetInetPton | implementado | runtime/bare/libc_shims.c:2840 | 8 | _fn_0x163d410 (2) | 0 |
| sceSysmoduleUnloadModule | implementado | runtime/bare/libc_shims.c:2546 | 8 | _fn_0x162e2a0 (6) | 0 |
| sceKernelCreateSema | implementado | runtime/bare/libc_shims.c:2220 | 7 | _fn_0x2cb50 (2) | 0 |
| sceKernelGetTscFrequency | implementado | runtime/bare/libc_shims.c:2375 | 7 | _fn_0x2f190 (2) | 0 |
| sceSystemServiceParamGetInt | implementado | runtime/bare/libc_shims.c:2580 | 7 | _fn_0x1520 (1) | 0 |
| sprintf | implementado | runtime/bare/libc_shims.c:1826 | 7 | _fn_0x64c0f0 (2) | 0 |
| strrchr | implementado | runtime/bare/libc_shims.c:1193 | 7 | _fn_0x16b48e0 (3) | 0 |
| cos | implementado | runtime/bare/libm_shims.c | 6 | _fn_0x616cf0 (3) | 0 |
| memalign | implementado | runtime/bare/libc_shims.c:1698; capa previa runtime/switch/source/lift_heap.c:108 | 6 | _fn_0x106390 (1) | 0 |
| puts | implementado | runtime/bare/libc_shims.c:1836 | 6 | _fn_0x14d9b0 (2) | 0 |
| sceFiosFHCloseSync | implementado | runtime/bare/libc_shims.c:1975 | 6 | _fn_0x1619d80 (1) | 1 |
| sceKernelGetProcessTimeCounterFrequency | implementado | runtime/bare/libc_shims.c:2130 | 6 | _fn_0x25700 (1) | 1 |
| sceKernelSignalSema | implementado | runtime/bare/libc_shims.c:2228 | 6 | _fn_0x2d3e0 (1) | 9 |
| sceNetCtlGetInfo | implementado | runtime/bare/libc_shims.c:2788 | 6 | _fn_0x1520 (2) | 0 |
| sceNetEpollControl | implementado | runtime/bare/libc_shims.c:2871 | 6 | _fn_0x5720 (2) | 0 |
| scePthreadGetspecific | implementado | runtime/bare/libc_shims.c:2218 | 6 | _fn_0x9059e0 (2) | 3 |
| scePthreadMutexattrInit | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadMutexattrInit | 6 | _fn_0x63e6d0 (2) | 2 |
| scePthreadMutexattrSettype | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadMutexattrSettype | 6 | _fn_0x2ca40 (2) | 4 |
| sceSaveDataDialogTerminate | implementado | runtime/bare/libc_shims.c:2745 | 6 | _fn_0x161fdd0 (3) | 0 |
| sceSysmoduleIsLoaded | implementado | runtime/bare/libc_shims.c:2545 | 6 | _fn_0x1520 (2) | 0 |
| srand | implementado | runtime/bare/libc_shims.c:2450 | 6 | _fn_0xb2c0a0 (2) | 0 |
| strcasecmp | implementado | runtime/bare/libc_shims.c:1181 | 6 | _fn_0x43aca0 (1) | 0 |
| gettimeofday | implementado | runtime/bare/libc_shims.c:2382 | 5 | _fn_0x43e460 (1) | 0 |
| sceKernelGetDirectMemorySize | implementado | runtime/bare/libc_shims.c:2074 | 5 | _fn_0x1630c90 (2) | 0 |
| sceNetEpollDestroy | implementado | runtime/bare/libc_shims.c:2870 | 5 | _fn_0x5720 (2) | 0 |
| sceNpTrophyDestroyHandle | implementado | runtime/bare/libc_shims.c:2887 | 5 | _fn_0x1626290 (1) | 0 |
| scePthreadCondInit | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadCondInit | 5 | _fn_0x2c590 (1) | 0 |
| scePthreadJoin | implementado | runtime/bare/libc_shims.c:2198 | 5 | _fn_0x205090 (1) | 0 |
| scePthreadSetspecific | implementado | runtime/bare/libc_shims.c:2214 | 5 | _fn_0x9059e0 (2) | 1 |
| sceUserServiceGetEvent | implementado | runtime/bare/libc_shims.c:2499; capa previa runtime/switch/source/lift_hle_io.c:266 | 5 | _fn_0x1627200 (2) | 0 |
| strtol | implementado | runtime/bare/libc_shims.c:1663 | 5 | _fn_0x1bb10 (2) | 0 |
| vsnprintf | implementado | runtime/bare/libc_shims.c:1817 | 5 | _fn_0x31320 (2) | 0 |
| wcsrchr | implementado | runtime/bare/libc_shims.c:1392 | 5 | _fn_0x6bcc00 (1) | 0 |
| _Getptolower | implementado | runtime/bare/libc_shims.c:1482 | 4 | _fn_0x135c0 (4) | 0 |
| atanf | implementado | runtime/bare/libm_shims.c | 4 | _fn_0x36cc20 (1) | 0 |
| fflush | implementado | runtime/bare/libc_shims.c:3062 | 4 | _fn_0x536ca0 (1) | 0 |
| fputs | implementado | runtime/bare/libc_shims.c:1837 | 4 | _fn_0x31320 (3) | 0 |
| sceKernelCreateEqueue | implementado | runtime/bare/libc_shims.c:2230 | 4 | _fn_0x2cd90 (2) | 0 |
| sceKernelReleaseDirectMemory | implementado | runtime/bare/libc_shims.c:2116 | 4 | _fn_0x281b0 (1) | 0 |
| sceNetPoolCreate | implementado | runtime/bare/libc_shims.c:2866 | 4 | _fn_0x163cd20 (2) | 0 |
| scePthreadCondBroadcast | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadCondBroadcast | 4 | _fn_0x2c710 (1) | 0 |
| scePthreadCondDestroy | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadCondDestroy | 4 | _fn_0x2c610 (1) | 0 |
| scePthreadCondTimedwait | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadCondTimedwait | 4 | _fn_0x2c620 (1) | 2 |
| scePthreadCondWait | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadCondWait | 4 | _fn_0x2c620 (1) | 6 |
| strcat | implementado | runtime/bare/libc_shims.c:1597 | 4 | _fn_0x16416e0 (3) | 0 |
| time | implementado | runtime/bare/libc_shims.c:2382 | 4 | _fn_0x25780 (1) | 0 |
| wcscat | implementado | runtime/bare/libc_shims.c:1415 | 4 | _fn_0x1beeca0 (3) | 0 |
| gmtime | implementado | runtime/bare/libc_shims.c:2415 | 3 | _fn_0x395f0 (1) | 0 |
| pow | implementado | runtime/bare/libm_shims.c | 3 | _fn_0x59f460 (1) | 0 |
| sceAppContentInitialize | implementado | runtime/bare/libc_shims.c:2558 | 3 | _fn_0x1520 (2) | 0 |
| sceAudioOutClose | implementado | runtime/bare/libc_shims.c:2686; capa previa runtime/switch/source/lift_hle_io.c:342 | 3 | _fn_0x5eb4f0 (1) | 0 |
| sceFiosFHOpenSync | implementado | runtime/bare/libc_shims.c:1909 | 3 | _fn_0x161a520 (1) | 1 |
| sceFiosFHSeek | implementado | runtime/bare/libc_shims.c:1954 | 3 | _fn_0x1619d40 (1) | 0 |
| sceKernelAllocateDirectMemory | implementado | runtime/bare/libc_shims.c:2077 | 3 | _fn_0x281b0 (1) | 0 |
| sceKernelWaitSema | implementado | runtime/bare/libc_shims.c:2229 | 3 | _fn_0x2f190 (1) | 11 |
| sceNetEpollWait | implementado | runtime/bare/libc_shims.c:2871 | 3 | _fn_0x5010 (1) | 0 |
| sceNetResolverDestroy | implementado | runtime/bare/libc_shims.c:2869 | 3 | _fn_0x172020 (2) | 0 |
| sceNpCreateAsyncRequest | implementado | runtime/bare/libc_shims.c:2925 | 3 | _fn_0x1520 (1) | 0 |
| sceNpTrophyCreateHandle | implementado | runtime/bare/libc_shims.c:2890 | 3 | _fn_0x1626290 (1) | 0 |
| sceNpTrophyDestroyContext | implementado | runtime/bare/libc_shims.c:2887 | 3 | _fn_0x1627200 (2) | 0 |
| scePthreadCondSignal | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadCondSignal | 3 | _fn_0x2c710 (1) | 69 |
| scePthreadKeyCreate | implementado | runtime/bare/libc_shims.c:2209 | 3 | _fn_0x2d580 (1) | 0 |
| scePthreadMutexattrDestroy | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadMutexattrDestroy | 3 | _fn_0x63e6d0 (2) | 2 |
| scePthreadRename | implementado | runtime/bare/libc_shims.c:3080 | 3 | _fn_0x162e2a0 (1) | 0 |
| scePthreadSetschedparam | implementado | runtime/bare/libc_shims.c:3078 | 3 | _fn_0x162e2a0 (1) | 0 |
| sceSystemServiceGetStatus | implementado | runtime/bare/libc_shims.c:2610 | 3 | _fn_0x42120 (1) | 0 |
| vsprintf | implementado | runtime/bare/libc_shims.c:1817 | 3 | _fn_0x438930 (1) | 0 |
| _Getptoupper | implementado | runtime/bare/libc_shims.c:1482 | 2 | _fn_0x1520 (2) | 0 |
| _Iswctype | implementado | runtime/bare/libc_shims.c:1456 | 2 | _fn_0x84cd30 (2) | 0 |
| _Stoull | implementado | runtime/bare/libc_shims.c:1664 | 2 | _fn_0x1c6de20 (2) | 0 |
| atan2 | implementado | runtime/bare/libm_shims.c | 2 | _fn_0x4350a0 (1) | 0 |
| exp2f | implementado | runtime/bare/libm_shims.c | 2 | _fn_0x384a0 (2) | 0 |
| fprintf | implementado | runtime/bare/libc_shims.c:1836 | 2 | _fn_0x1063b0 (1) | 0 |
| ldexpf | implementado | runtime/bare/libm_shims.c | 2 | _fn_0x14f7b30 (2) | 0 |
| pthread_cond_destroy | implementado | runtime/bare/libc_shims.c: bloque de familia pthread | 2 | _fn_0x43e630 (1) | 0 |
| pthread_getschedparam | implementado | runtime/bare/libc_shims.c:3079 | 2 | _fn_0x60b360 (1) | 0 |
| pthread_mutex_trylock | implementado | runtime/bare/libc_shims.c: bloque de familia pthread | 2 | _fn_0x43e340 (1) | 0 |
| sceAppContentGetAddcontInfoList | implementado | runtime/bare/libc_shims.c:2564 | 2 | _fn_0x162e2a0 (2) | 0 |
| sceAudioOutOutput | implementado | runtime/bare/libc_shims.c:2681; capa previa runtime/switch/source/lift_hle_io.c:342 | 2 | _fn_0x5eba90 (2) | 0 |
| sceFiosDHReadSync | implementado | runtime/bare/libc_shims.c:2014 | 2 | _fn_0x161e3f0 (2) | 0 |
| sceFiosDirectoryExistsSync | implementado | runtime/bare/libc_shims.c:1879 | 2 | _fn_0x161b160 (1) | 0 |
| sceFiosFHPreadSync | implementado | runtime/bare/libc_shims.c:1929 | 2 | _fn_0x1619f30 (2) | 1 |
| sceFiosFHReadSync | implementado | runtime/bare/libc_shims.c:1929 | 2 | _fn_0x161a4c0 (1) | 0 |
| sceFiosStatSync | implementado | runtime/bare/libc_shims.c:1893 | 2 | _fn_0x161d4d0 (1) | 0 |
| sceKernelClearEventFlag | implementado | runtime/bare/libc_shims.c:2340 | 2 | _fn_0x204730 (1) | 0 |
| sceKernelClockGettime | implementado | runtime/bare/libc_shims.c:2145 | 2 | _fn_0x2c620 (1) | 0 |
| sceKernelCreateEventFlag | implementado | runtime/bare/libc_shims.c:2329 | 2 | _fn_0x204490 (1) | 0 |
| sceKernelDeleteEqueue | implementado | runtime/bare/libc_shims.c:2245 | 2 | _fn_0x2c220 (1) | 0 |
| sceKernelDeleteEventFlag | implementado | runtime/bare/libc_shims.c:2339 | 2 | _fn_0x204550 (1) | 0 |
| sceKernelMapDirectMemory | implementado | runtime/bare/libc_shims.c:2095 | 2 | _fn_0x1629510 (1) | 0 |
| sceKernelNanosleep | implementado | runtime/bare/libc_shims.c:2171 | 2 | _fn_0x281b0 (1) | 0 |
| sceKernelWaitEqueue | implementado | runtime/bare/libc_shims.c:2266 | 2 | _fn_0x2c250 (1) | 0 |
| sceNetInit | implementado | runtime/bare/libc_shims.c:2806 | 2 | _fn_0x4c20 (1) | 0 |
| sceNetResolverCreate | implementado | runtime/bare/libc_shims.c:2866 | 2 | _fn_0x172020 (1) | 0 |
| sceNetResolverStartNtoa | implementado | runtime/bare/libc_shims.c:2878 | 2 | _fn_0x172020 (1) | 0 |
| sceNetTerm | implementado | runtime/bare/libc_shims.c:2806 | 2 | _fn_0x4e20 (1) | 0 |
| sceNpUnregisterStateCallbackA | implementado | runtime/bare/libc_shims.c:2919 | 2 | _fn_0xe0 (1) | 0 |
| scePthreadDetach | implementado | runtime/bare/libc_shims.c:2205 | 2 | _fn_0x2cc30 (1) | 0 |
| scePthreadMutexTrylock | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadMutexTrylock | 2 | _fn_0x2c840 (1) | 5 |
| scePthreadSetprio | implementado | runtime/bare/libc_shims.c:3077 | 2 | _fn_0x205240 (1) | 0 |
| scePthreadYield | implementado | runtime/bare/libc_shims.c:2156 | 2 | _fn_0x2c250 (1) | 0 |
| sceSaveDataDialogGetResult | implementado | runtime/bare/libc_shims.c:2735 | 2 | _fn_0x161fdd0 (1) | 0 |
| sceSaveDataDialogInitialize | implementado | runtime/bare/libc_shims.c:2717 | 2 | _fn_0x161fdd0 (1) | 0 |
| sceSaveDataDialogOpen | implementado | runtime/bare/libc_shims.c:2721 | 2 | _fn_0x161fdd0 (1) | 0 |
| sceSaveDataDialogUpdateStatus | implementado | runtime/bare/libc_shims.c:2728 | 2 | _fn_0x161fdd0 (1) | 0 |
| sceSaveDataDirNameSearch | implementado | runtime/bare/libc_shims.c:2758 | 2 | _fn_0x161f1e0 (1) | 0 |
| sceSaveDataUmount | implementado | runtime/bare/libc_shims.c:2753 | 2 | _fn_0x161fdd0 (1) | 0 |
| sceSystemServiceReceiveEvent | implementado | runtime/bare/libc_shims.c:2605 | 2 | _fn_0x42120 (1) | 0 |
| sceUserServiceGetUserName | implementado | runtime/bare/libc_shims.c:2516; capa previa runtime/switch/source/lift_hle_io.c:280 | 2 | _fn_0x16241a0 (1) | 0 |
| strtod | implementado | runtime/bare/libm_shims.c | 2 | _fn_0x43b060 (2) | 0 |
| wcsncmp | implementado | runtime/bare/libc_shims.c:1379 | 2 | _fn_0x6b3580 (1) | 0 |
| _Wctob | implementado | runtime/bare/libc_shims.c:1481 | 1 | _fn_0x5bb3f0 (1) | 0 |
| _ZSt13_Execute_onceRSt9once_flagPFiPvS1_PS1_ES1_ | implementado | runtime/bare/libc_shims.c:1558 | 1 | _fn_0x1648010 (1) | 0 |
| acos | implementado | runtime/bare/libm_shims.c | 1 | _fn_0x59f080 (1) | 0 |
| asin | implementado | runtime/bare/libm_shims.c | 1 | _fn_0x59f0d0 (1) | 0 |
| fputc | implementado | runtime/bare/libc_shims.c:3069 | 1 | _fn_0x665ad0 (1) | 0 |
| frexp | implementado | runtime/bare/libm_shims.c | 1 | _fn_0x62a810 (1) | 0 |
| frexpf | implementado | runtime/bare/libm_shims.c | 1 | _fn_0x6c4e60 (1) | 0 |
| ldexp | implementado | runtime/bare/libm_shims.c | 1 | _fn_0x621060 (1) | 0 |
| memchr | implementado | runtime/bare/libc_shims.c:1575 | 1 | _fn_0x613580 (1) | 0 |
| pthread_cond_broadcast | implementado | runtime/bare/libc_shims.c: bloque de familia pthread | 1 | _fn_0x43e690 (1) | 0 |
| pthread_cond_init | implementado | runtime/bare/libc_shims.c: bloque de familia pthread | 1 | _fn_0x43e5e0 (1) | 0 |
| pthread_cond_timedwait | implementado | runtime/bare/libc_shims.c: bloque de familia pthread | 1 | _fn_0x43e460 (1) | 0 |
| pthread_cond_wait | implementado | runtime/bare/libc_shims.c: bloque de familia pthread | 1 | _fn_0x43e460 (1) | 0 |
| pthread_setschedparam | implementado | runtime/bare/libc_shims.c:3079 | 1 | _fn_0x60b6d0 (1) | 0 |
| rewind | implementado | runtime/bare/libc_shims.c:3062 | 1 | _fn_0x536a10 (1) | 0 |
| sceAudioOutOpen | implementado | runtime/bare/libc_shims.c:2668; capa previa runtime/switch/source/lift_hle_io.c:308 | 1 | _fn_0x5eb4f0 (1) | 0 |
| sceFiosArchiveGetMountBufferSizeSync | implementado | runtime/bare/libc_shims.c:2057 | 1 | _fn_0x161b160 (1) | 0 |
| sceFiosArchiveMountSync | implementado | runtime/bare/libc_shims.c:2057 | 1 | _fn_0x161b160 (1) | 0 |
| sceFiosDHCloseSync | implementado | runtime/bare/libc_shims.c:2028 | 1 | _fn_0x161e3f0 (1) | 0 |
| sceFiosDHOpen | implementado | runtime/bare/libc_shims.c:1982 | 1 | _fn_0x161e3f0 (1) | 0 |
| sceFiosDHOpenSync | implementado | runtime/bare/libc_shims.c:1982 | 1 | _fn_0x161e3f0 (1) | 0 |
| sceFiosDeleteSync | implementado | runtime/bare/libc_shims.c:2051 | 1 | _fn_0x161e1b0 (1) | 0 |
| sceFiosDirectoryCreateSync | implementado | runtime/bare/libc_shims.c:2051 | 1 | _fn_0x161de30 (1) | 0 |
| sceFiosFHWriteSync | implementado | runtime/bare/libc_shims.c:2052 | 1 | _fn_0x161a350 (1) | 0 |
| sceFiosFileExistsSync | implementado | runtime/bare/libc_shims.c:1879 | 1 | _fn_0x1622bf0 (1) | 0 |
| sceFiosFileGetSizeSync | implementado | runtime/bare/libc_shims.c:1887 | 1 | _fn_0x1621990 (1) | 1 |
| sceFiosIOFilterAdd | implementado | runtime/bare/libc_shims.c:1876 | 1 | _fn_0x161b160 (1) | 0 |
| sceFiosInitialize | implementado | runtime/bare/libc_shims.c:1876 | 1 | _fn_0x161b160 (1) | 0 |
| sceFiosIsValidHandle | implementado | runtime/bare/libc_shims.c:1980 | 1 | _fn_0x161a7a0 (1) | 0 |
| sceFiosOpDelete | implementado | runtime/bare/libc_shims.c:2041 | 1 | _fn_0x161e3f0 (1) | 0 |
| sceFiosOpGetActualCount | implementado | runtime/bare/libc_shims.c:2041 | 1 | _fn_0x161e3f0 (1) | 0 |
| sceFiosOpWait | implementado | runtime/bare/libc_shims.c:2040 | 1 | _fn_0x161e3f0 (1) | 0 |
| sceFiosRenameSync | implementado | runtime/bare/libc_shims.c:2052 | 1 | _fn_0x161d740 (1) | 0 |
| sceKernelSetEventFlag | implementado | runtime/bare/libc_shims.c:2339 | 1 | _fn_0x204900 (1) | 0 |
| sceKernelWaitEventFlag | implementado | runtime/bare/libc_shims.c:2341 | 1 | _fn_0x204930 (1) | 0 |
| sceLibcMspaceCalloc | implementado | runtime/bare/libc_shims.c:2468 | 1 | _fn_0x1629620 (1) | 0 |
| sceLibcMspaceFree | implementado | runtime/bare/libc_shims.c:2467 | 1 | _fn_0x1629610 (1) | 0 |
| sceLibcMspaceMalloc | implementado | runtime/bare/libc_shims.c:2466 | 1 | _fn_0x1629600 (1) | 0 |
| sceLibcMspaceMallocStats | implementado | runtime/bare/libc_shims.c:2483 | 1 | _fn_0x16296c0 (1) | 0 |
| sceLibcMspaceMallocStatsFast | implementado | runtime/bare/libc_shims.c: bloque de familia sceLibcMspaceMallocStatsFast | 1 | _fn_0x16296d0 (1) | 0 |
| sceLibcMspaceMallocUsableSize | implementado | runtime/bare/libc_shims.c:2479 | 1 | _fn_0x16296e0 (1) | 0 |
| sceLibcMspaceMemalign | implementado | runtime/bare/libc_shims.c:2470 | 1 | _fn_0x1629660 (1) | 0 |
| sceLibcMspacePosixMemalign | implementado | runtime/bare/libc_shims.c:2473 | 1 | _fn_0x1629680 (1) | 0 |
| sceLibcMspaceRealloc | implementado | runtime/bare/libc_shims.c:2469 | 1 | _fn_0x1629640 (1) | 0 |
| sceLibcMspaceReallocalign | implementado | runtime/bare/libc_shims.c:2470 | 1 | _fn_0x16296a0 (1) | 0 |
| sceNetCtlGetResult | implementado | runtime/bare/libc_shims.c:2794 | 1 | _fn_0x5430 (1) | 0 |
| sceNetCtlGetState | implementado | runtime/bare/libc_shims.c:2783 | 1 | _fn_0x65a0 (1) | 0 |
| sceNetCtlRegisterCallback | implementado | runtime/bare/libc_shims.c:2799 | 1 | _fn_0x4c20 (1) | 0 |
| sceNetGetMacAddress | implementado | runtime/bare/libc_shims.c:2816 | 1 | _fn_0x65a0 (1) | 0 |
| sceNetHtons | implementado | runtime/bare/libc_shims.c:2810 | 1 | _fn_0x171bf0 (1) | 0 |
| sceNpCheckCallback | implementado | runtime/bare/libc_shims.c:2917 | 1 | _fn_0x800 (1) | 0 |
| sceNpGetState | implementado | runtime/bare/libc_shims.c:2930 | 1 | _fn_0x39d0 (1) | 0 |
| sceNpSetNpTitleId | implementado | runtime/bare/libc_shims.c:2917 | 1 | _fn_0x2770 (1) | 0 |
| sceNpTrophyCreateContext | implementado | runtime/bare/libc_shims.c:2890 | 1 | _fn_0x1626290 (1) | 0 |
| sceNpTrophyGetTrophyUnlockState | implementado | runtime/bare/libc_shims.c:2898 | 1 | _fn_0x16492d0 (1) | 0 |
| sceNpTrophyUnlockTrophy | implementado | runtime/bare/libc_shims.c:2894 | 1 | _fn_0x1648ed0 (1) | 0 |
| scePadReadState | implementado | runtime/bare/libc_shims.c:2629; capa previa runtime/switch/source/lift_hle_io.c:210 | 1 | _fn_0x1627200 (1) | 0 |
| scePthreadCondattrDestroy | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadCondattrDestroy | 1 | _fn_0x2c590 (1) | 0 |
| scePthreadCondattrInit | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadCondattrInit | 1 | _fn_0x2c590 (1) | 0 |
| scePthreadGetaffinity | implementado | runtime/bare/libc_shims.c:3076 | 1 | _fn_0x60b4e0 (1) | 0 |
| scePthreadGetprio | implementado | runtime/bare/libc_shims.c:3077 | 1 | _fn_0x5eb4f0 (1) | 0 |
| scePthreadMutexTimedlock | implementado | runtime/bare/libc_shims.c: bloque de familia scePthreadMutexTimedlock | 1 | _fn_0x2c840 (1) | 0 |
| sceSaveDataInitialize3 | implementado | runtime/bare/libc_shims.c:2752 | 1 | _fn_0x161b160 (1) | 0 |
| sceSaveDataSetParam | implementado | runtime/bare/libc_shims.c:2755 | 1 | _fn_0x16416e0 (1) | 0 |
| sceVideoOutAddFlipEvent | implementado | runtime/bare/libc_shims.c:2251 | 1 | _fn_0xa77370 (1) | 0 |
| sceVideoOutSetFlipRate | implementado | runtime/bare/libc_shims.c:2261 | 1 | _fn_0xa43a90 (1) | 0 |
| sincos | implementado | runtime/bare/libm_shims.c | 1 | _fn_0x4ed4c0 (1) | 0 |
| strcspn | implementado | runtime/bare/libc_shims.c:1619 | 1 | _fn_0x543410 (1) | 0 |
| strlcpy | implementado | runtime/bare/libc_shims.c:1606 | 1 | _fn_0x161f1e0 (1) | 0 |
| strncasecmp | implementado | runtime/bare/libc_shims.c:1180 | 1 | _fn_0x16b48e0 (1) | 0 |
| strspn | implementado | runtime/bare/libc_shims.c:1619 | 1 | _fn_0x543410 (1) | 0 |
| strtoll | implementado | runtime/bare/libc_shims.c:1663 | 1 | _fn_0x9e00 (1) | 0 |
| strtoull | implementado | runtime/bare/libc_shims.c:1663 | 1 | _fn_0x480380 (1) | 0 |
| tan | implementado | runtime/bare/libm_shims.c | 1 | _fn_0x59f630 (1) | 0 |
| vsnwprintf_s | implementado | runtime/bare/libc_shims.c:1794 | 1 | _fn_0x1624760 (1) | 0 |
| clock | implementado | runtime/bare/libc_shims.c:2382 | 0 |  | 0 |
| fgetc | implementado | runtime/bare/libc_shims.c:3066 | 0 |  | 0 |
| fwide | implementado | runtime/bare/libc_shims.c:3062 | 0 |  | 0 |
| labs | implementado | runtime/bare/libm_shims.c | 0 |  | 0 |
| localtime | implementado | runtime/bare/libc_shims.c:2415 | 0 |  | 0 |
| localtime_s | implementado | runtime/bare/libc_shims.c:2415 | 0 |  | 0 |
| log10 | implementado | runtime/bare/libm_shims.c | 0 |  | 0 |
| mktime | implementado | runtime/bare/libc_shims.c:2437 | 0 |  | 0 |
| perror | implementado | runtime/bare/libc_shims.c:1837 | 0 |  | 0 |
| pthread_cond_signal | implementado | runtime/bare/libc_shims.c: bloque de familia pthread | 0 |  | 0 |
| pthread_create | implementado | runtime/bare/libc_shims.c:2186 | 0 |  | 0 |
| sceAppContentTemporaryDataMount2 | implementado | runtime/bare/libc_shims.c:2569 | 0 |  | 0 |
| sceFiosOpIsDone | implementado | runtime/bare/libc_shims.c:2040 | 0 |  | 0 |
| sceKernelGetCurrentCpu | implementado | runtime/bare/libc_shims.c:2379 | 0 |  | 0 |
| sceKernelGettimeofday | implementado | runtime/bare/libc_shims.c:2136 | 0 |  | 0 |
| sceNetEtherNtostr | implementado | runtime/bare/libc_shims.c:2827 | 0 |  | 0 |
| sceNetResolverAbort | implementado | runtime/bare/libc_shims.c:2870 | 0 |  | 0 |
| sceNetResolverGetError | implementado | runtime/bare/libc_shims.c:2874 | 0 |  | 0 |
| sceNpCheckPlus | implementado | runtime/bare/libc_shims.c:2940 | 0 |  | 0 |
| sceNpCommerceDialogGetResult | implementado | runtime/bare/libc_shims.c:2909 | 0 |  | 0 |
| sceNpCommerceDialogUpdateStatus | implementado | runtime/bare/libc_shims.c:2906 | 0 |  | 0 |
| sceNpInGameMessageDeleteHandle | implementado | runtime/bare/libc_shims.c:2921 | 0 |  | 0 |
| sceNpInGameMessageInitialize | implementado | runtime/bare/libc_shims.c:2920 | 0 |  | 0 |
| sceNpInGameMessageTerminate | implementado | runtime/bare/libc_shims.c:2920 | 0 |  | 0 |
| scePadGetControllerInformation | implementado | runtime/bare/libc_shims.c:2648; capa previa runtime/switch/source/lift_hle_io.c:222 | 0 |  | 0 |
| scePthreadEqual | implementado | runtime/bare/libc_shims.c:3083 | 0 |  | 0 |
| scePthreadGetschedparam | implementado | runtime/bare/libc_shims.c:3078 | 0 |  | 0 |
| scePthreadSetcancelstate | implementado | runtime/bare/libc_shims.c:3080 | 0 |  | 0 |
| sceRtcGetCurrentClock | implementado | runtime/bare/libc_shims.c:2383 | 0 |  | 0 |
| sceSystemServiceGetDisplaySafeAreaInfo | implementado | runtime/bare/libc_shims.c:2617 | 0 |  | 0 |
| sleep | implementado | runtime/bare/libc_shims.c:2167 | 0 |  | 0 |
| sprintf_s | implementado | runtime/bare/libc_shims.c:1826 | 0 |  | 0 |
| strtok_r | implementado | runtime/bare/libc_shims.c:1643 | 0 |  | 0 |
| ungetc | implementado | runtime/bare/libc_shims.c:3066 | 0 |  | 0 |
| usleep | implementado | runtime/bare/libc_shims.c:2163 | 0 |  | 0 |
| vsnprintf_s | implementado | runtime/bare/libc_shims.c:1817 | 0 |  | 0 |
| wcstok | implementado | runtime/bare/libc_shims.c:1427 | 0 |  | 0 |
