/* Host unit test for runtime/switch/source/lift_hle_io.c (pad / audioout / user service).
 * No guest involved: a flat fake guest buffer. Builds natively and for aarch64:
 *   make -C runtime/host -f Makefile.iotest run        (aarch64 under qemu-aarch64-static)
 *   make -C runtime/host -f Makefile.iotest run-native */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "lift_hle_io.h"
#include "overlay.h"

#define GSIZE 0x10000u
static uint8_t g[GSIZE];
static int failures, checks;

#define CHECK(cond) do { checks++; if (!(cond)) { failures++; printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); } } while (0)
#define CHECK_EQ(a, b) do { uint64_t _a = (uint64_t)(a), _b = (uint64_t)(b); checks++; \
    if (_a != _b) { failures++; printf("FAIL %s:%d: %s == 0x%llx, want 0x%llx\n", __FILE__, __LINE__, #a, \
    (unsigned long long)_a, (unsigned long long)_b); } } while (0)

/* Shim argument order: a[5]=RDI a[4]=RSI a[3]=RDX a[2]=RCX a[10]=R8 a[11]=R9. */
static uint64_t call(const char *name, uint64_t rdi, uint64_t rsi, uint64_t rdx, uint64_t rcx,
                     uint64_t r8, uint64_t r9) {
    uint64_t a[38] = {0}, ret = 0xdeadbeef;
    a[5] = rdi; a[4] = rsi; a[3] = rdx; a[2] = rcx; a[10] = r8; a[11] = r9;
    int handled = me1_io_hle(name, a, g, GSIZE, &ret);
    CHECK(handled == 1);
    return ret;
}
static uint32_t r32(uint64_t off) { uint32_t v; memcpy(&v, g + off, 4); return v; }
static uint16_t r16(uint64_t off) { uint16_t v; memcpy(&v, g + off, 2); return v; }
static uint64_t r64(uint64_t off) { uint64_t v; memcpy(&v, g + off, 8); return v; }
static float rf(uint64_t off) { float v; memcpy(&v, g + off, 4); return v; }

static uint64_t fake_time;
static uint64_t time_fn(void) { return fake_time; }

static Me1PadSample injected;
static int injected_connected = 1;
static int sampler(Me1PadSample *s) { *s = injected; return injected_connected; }

static int mock_swkbd_open, mock_swkbd_reply, mock_swkbd_closes;
static const uint16_t jane[] = {'J', 'a', 'n', 'e', 0};
static const uint16_t edited[] = {'L', 0x00e9, 'a', 0};
int me1_swkbd_open(const uint16_t *text, uint32_t max_units) {
    if (!mock_swkbd_open) return 0;
    CHECK(max_units >= sizeof jane / sizeof jane[0] - 1);
    CHECK(memcmp(text, jane, sizeof jane) == 0);
    return 1;
}
int me1_swkbd_poll(uint16_t *text, uint32_t max_units) {
    if (mock_swkbd_reply == ME1_SWKBD_ACCEPTED) {
        CHECK(max_units >= sizeof edited / sizeof edited[0] - 1);
        memcpy(text, edited, sizeof edited);
    }
    return mock_swkbd_reply;
}
uint32_t me1_swkbd_close(void) { ++mock_swkbd_closes; return 0; }

static void test_hid_mapping(void) {
    CHECK_EQ(ME1_HID_A, 1u); CHECK_EQ(ME1_HID_DOWN, 1u << 15);   /* libnx HidNpadButton values */
    CHECK_EQ(me1_pad_buttons_from_hid(ME1_HID_B), ME1_PAD_CROSS);
    CHECK_EQ(me1_pad_buttons_from_hid(ME1_HID_A), ME1_PAD_CIRCLE);
    CHECK_EQ(me1_pad_buttons_from_hid(ME1_HID_Y), ME1_PAD_SQUARE);
    CHECK_EQ(me1_pad_buttons_from_hid(ME1_HID_X), ME1_PAD_TRIANGLE);
    CHECK_EQ(me1_pad_buttons_from_hid(ME1_HID_L | ME1_HID_R), ME1_PAD_L1 | ME1_PAD_R1);
    CHECK_EQ(me1_pad_buttons_from_hid(ME1_HID_PLUS), ME1_PAD_OPTIONS);
    CHECK_EQ(me1_pad_buttons_from_hid(ME1_HID_MINUS), ME1_PAD_TOUCH_PAD);
    CHECK_EQ(me1_pad_buttons_from_hid(ME1_HID_UP | ME1_HID_LEFT),
             ME1_PAD_UP | ME1_PAD_LEFT);
    CHECK_EQ(me1_pad_buttons_from_hid(ME1_HID_STICK_L | ME1_HID_STICK_R), ME1_PAD_L3 | ME1_PAD_R3);
    CHECK_EQ(me1_pad_buttons_from_hid(0), 0);

    Me1PadSample s;
    me1_pad_sample_from_hid(&s, ME1_HID_ZL, 0, 0, 0, 0);
    CHECK_EQ(s.lx, 0x80); CHECK_EQ(s.ly, 0x80);   /* a centred stick stays centred after the y flip */
    CHECK_EQ(s.buttons, ME1_PAD_L2); CHECK_EQ(s.l2, 0xff); CHECK_EQ(s.r2, 0);
    me1_pad_sample_from_hid(&s, 0, -32768, 32767, 32767, -32768);
    CHECK_EQ(s.lx, 0);      /* full left */
    CHECK_EQ(s.ly, 0);      /* full up (libnx +y) is Orbis 0 */
    CHECK_EQ(s.rx, 0xff);   /* full right */
    CHECK_EQ(s.ry, 0xff);   /* full down */
}

static void test_pad(void) {
    me1_io_reset();
    me1_io_set_strict(0);
    me1_io_set_time_us(time_fn);
    me1_io_set_pad_sampler(sampler);
    me1_pad_neutral(&injected);
    injected.buttons = ME1_PAD_CROSS | ME1_PAD_L2;
    injected.l2 = 0xff;
    injected.lx = 10; injected.ly = 200; injected.rx = 0x40; injected.ry = 0xc0;
    injected.orientation[0] = 0.25f; injected.orientation[3] = 0.5f;
    injected.acceleration[0] = 1.5f; injected.angular_velocity[2] = -2.5f;
    injected.touch_num = 1; injected.touch[0].x = 960; injected.touch[0].y = 475; injected.touch[0].id = 7;
    injected_connected = 1;
    fake_time = 123456789ull;

    CHECK_EQ(call("scePadInit", 0, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("scePadOpen", 0x10000001u, 0, 0, 0, 0, 0), 1);
    CHECK_EQ(call("scePadGetHandle", 0x10000001u, 0, 0, 0, 0, 0), 1);

    memset(g + 0x100, 0xAA, 256);
    CHECK_EQ(call("scePadReadState", 1, 0x100, 0, 0, 0, 0), 0);
    CHECK_EQ(r32(0x100), ME1_PAD_CROSS | ME1_PAD_L2);
    CHECK_EQ(g[0x104], 10); CHECK_EQ(g[0x105], 200); CHECK_EQ(g[0x106], 0x40); CHECK_EQ(g[0x107], 0xc0);
    CHECK_EQ(g[0x108], 0xff); CHECK_EQ(g[0x109], 0);
    CHECK(rf(0x100 + 12) == 0.25f); CHECK(rf(0x100 + 24) == 0.5f);        /* orientation x, w */
    CHECK(rf(0x100 + 28) == 1.5f);                                        /* acceleration.x */
    CHECK(rf(0x100 + 40 + 8) == -2.5f);                                   /* angularVelocity.z */
    CHECK_EQ(g[0x100 + 52], 1);                                           /* touchNum */
    CHECK_EQ(r16(0x100 + 60), 960); CHECK_EQ(r16(0x100 + 62), 475); CHECK_EQ(g[0x100 + 64], 7);
    CHECK_EQ(g[0x100 + 76], 1);                                           /* connected */
    CHECK_EQ(r64(0x100 + 80), 123456789ull);                              /* timestamp */
    CHECK_EQ(g[0x100 + 104], 1);                                          /* connectedCount */
    CHECK_EQ(g[0x100 + 119], 0);                                          /* OrbisPadData is 120 B, zeroed */
    CHECK_EQ(g[0x100 + 120], 0xAA);                                       /* ... and nothing is written past it */

    fake_time = 123456999ull;
    CHECK_EQ(call("scePadRead", 1, 0x200, 4, 0, 0, 0), 1);                /* Read returns a count */
    CHECK_EQ(r64(0x200 + 80), 123456999ull);

    /* argument validation */
    CHECK_EQ(call("scePadReadState", 2, 0x100, 0, 0, 0, 0), ME1_PAD_ERROR_INVALID_HANDLE);
    CHECK_EQ(call("scePadReadState", 1, 0, 0, 0, 0, 0), ME1_PAD_ERROR_INVALID_ARG);
    CHECK_EQ(call("scePadReadState", 1, GSIZE - 64, 0, 0, 0, 0), ME1_PAD_ERROR_INVALID_ARG);
    CHECK_EQ(call("scePadRead", 1, 0x200, 0, 0, 0, 0), ME1_PAD_ERROR_INVALID_ARG);
    CHECK_EQ(call("scePadRead", 1, 0x200, 65, 0, 0, 0), ME1_PAD_ERROR_INVALID_ARG);

    /* controller information */
    memset(g + 0x300, 0xAA, 40);
    CHECK_EQ(call("scePadGetControllerInformation", 1, 0x300, 0, 0, 0, 0), 0);
    CHECK(rf(0x300) == 1.0f); CHECK_EQ(r16(0x304), 1920); CHECK_EQ(r16(0x306), 942);
    CHECK_EQ(g[0x308], 1); CHECK_EQ(g[0x309], 1); CHECK_EQ(g[0x30a], 0);
    CHECK_EQ(g[0x30b], 1); CHECK_EQ(g[0x30c], 1); CHECK_EQ(r32(0x310), 0);
    CHECK_EQ(g[0x31b], 0); CHECK_EQ(g[0x31c], 0xAA);                          /* 28-byte struct */
    injected_connected = 0;
    call("scePadGetControllerInformation", 1, 0x300, 0, 0, 0, 0);
    CHECK_EQ(g[0x30b], 0); CHECK_EQ(g[0x30c], 0);
    call("scePadReadState", 1, 0x100, 0, 0, 0, 0);
    CHECK_EQ(g[0x100 + 76], 0);
    injected_connected = 1;
    CHECK_EQ(call("scePadSetVibration", 1, 0x300, 0, 0, 0, 0), 0);
    CHECK_EQ(call("scePadSetLightBar", 1, 0x300, 0, 0, 0, 0), 0);

    /* strict: state machine */
    me1_io_reset();
    me1_io_set_strict(1);
    CHECK_EQ(call("scePadOpen", 0x10000001u, 0, 0, 0, 0, 0), ME1_PAD_ERROR_NOT_INITIALIZED);
    CHECK_EQ(call("scePadReadState", 1, 0x100, 0, 0, 0, 0), ME1_PAD_ERROR_NOT_INITIALIZED);
    CHECK_EQ(call("scePadInit", 0, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("scePadReadState", 1, 0x100, 0, 0, 0, 0), ME1_PAD_ERROR_INVALID_HANDLE);   /* not opened */
    CHECK_EQ(call("scePadOpen", 0x10000001u, 2, 0, 0, 0, 0), ME1_PAD_ERROR_INVALID_ARG);
    CHECK_EQ(call("scePadOpen", 0x10000001u, 0, 0, 0, 0, 0), 1);
    CHECK_EQ(call("scePadReadState", 1, 0x100, 0, 0, 0, 0), 0);
    CHECK_EQ(call("scePadClose", 1, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("scePadReadState", 1, 0x100, 0, 0, 0, 0), ME1_PAD_ERROR_INVALID_HANDLE);
    me1_io_set_strict(0);
    me1_io_set_pad_sampler(0);
}

static void test_user_service(void) {
    me1_io_reset();
    me1_io_set_strict(0);
    /* lenient: usable without Initialize, exactly one LOGIN then NO_EVENT */
    CHECK_EQ(call("sceUserServiceGetEvent", 0x400, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(r32(0x400), 0); CHECK_EQ(r32(0x404), 0x10000001u);
    CHECK_EQ(call("sceUserServiceGetEvent", 0x400, 0, 0, 0, 0, 0), ME1_USER_ERROR_NO_EVENT);
    CHECK_EQ(call("sceUserServiceGetEvent", 0, 0, 0, 0, 0, 0), ME1_USER_ERROR_INVALID_ARGUMENT);
    CHECK_EQ(call("sceUserServiceGetInitialUser", 0x410, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(r32(0x410), 0x10000001u);
    CHECK_EQ(call("sceUserServiceGetLoginUserIdList", 0x420, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(r32(0x420), 0x10000001u); CHECK_EQ(r32(0x424), 0xffffffffu); CHECK_EQ(r32(0x42c), 0xffffffffu);
    memset(g + 0x430, 0xAA, 16);
    CHECK_EQ(call("sceUserServiceGetUserName", 0x10000001u, 0x430, 4, 0, 0, 0), 0);   /* truncated */
    CHECK(memcmp(g + 0x430, "She\0", 4) == 0); CHECK_EQ(g[0x434], 0xAA);
    CHECK_EQ(call("sceUserServiceGetUserName", 0x10000001u, 0x430, 16, 0, 0, 0), 0);
    CHECK(strcmp((const char *)g + 0x430, "Shepard") == 0);
    CHECK_EQ(call("sceUserServiceGetUserName", 0x10000001u, 0x430, 0, 0, 0, 0), ME1_USER_ERROR_INVALID_ARGUMENT);
    CHECK_EQ(call("sceUserServiceGetUserName", 7, 0x430, 16, 0, 0, 0), ME1_USER_ERROR_INVALID_ARGUMENT);
    CHECK_EQ(call("sceUserServiceGetUserColor", 0x10000001u, 0x440, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceUserServiceSomethingElse", 0, 0, 0, 0, 0, 0), 0);
    /* Terminate then Initialize delivers a fresh LOGIN */
    CHECK_EQ(call("sceUserServiceTerminate", 0, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceUserServiceInitialize", 0, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceUserServiceGetEvent", 0x400, 0, 0, 0, 0, 0), 0);

    /* strict */
    me1_io_reset();
    me1_io_set_strict(1);
    CHECK_EQ(call("sceUserServiceGetInitialUser", 0x410, 0, 0, 0, 0, 0), ME1_USER_ERROR_NOT_INITIALIZED);
    CHECK_EQ(call("sceUserServiceTerminate", 0, 0, 0, 0, 0, 0), ME1_USER_ERROR_NOT_INITIALIZED);
    CHECK_EQ(call("sceUserServiceInitialize", 0, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceUserServiceInitialize", 0, 0, 0, 0, 0, 0), ME1_USER_ERROR_ALREADY_INITIALIZED);
    CHECK_EQ(call("sceUserServiceGetEvent", 0x400, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceUserServiceGetEvent", 0x400, 0, 0, 0, 0, 0), ME1_USER_ERROR_NO_EVENT);
    CHECK_EQ(call("sceUserServiceTerminate", 0, 0, 0, 0, 0, 0), 0);
    me1_io_set_strict(0);
}

static void test_audio(void) {
    me1_io_reset();
    me1_io_set_strict(0);
    me1_io_set_time_us(time_fn);
    fake_time = 5000;
    CHECK_EQ(call("sceAudioOutInit", 0, 0, 0, 0, 0, 0), 0);
    /* (userId, type, index, len, freq, param) = MAIN, 256 samples, 48 kHz, stereo S16 */
    uint64_t h = call("sceAudioOutOpen", 0x10000001u, 0, 0, 256, 48000, 1);
    CHECK_EQ(h & 0xffffffffffff0000ull, 0x20000000ull);   /* 0x20000000 | (type << 16) | index */
    CHECK((h & 0xffff) < 16);
    CHECK_EQ(call("sceAudioOutOutput", h, 0x1000, 0, 0, 0, 0), 256);      /* silent, instant, samples consumed */
    CHECK_EQ(call("sceAudioOutOutput", h, 0, 0, 0, 0, 0), 0);             /* NULL = drain */
    CHECK_EQ(call("sceAudioOutSetVolume", h, 3, 0x1100, 0, 0, 0), 0);
    memset(g + 0x1200, 0xAA, 48);
    CHECK_EQ(call("sceAudioOutGetPortState", h, 0x1200, 0, 0, 0, 0), 0);
    CHECK_EQ(r16(0x1200), 1); CHECK_EQ(g[0x1202], 2); CHECK_EQ(r16(0x1204), 127);
    CHECK_EQ(r16(0x1206), 0); CHECK_EQ(r64(0x1208), 0); CHECK_EQ(r64(0x1210), 0); CHECK_EQ(r64(0x1218), 0);
    CHECK_EQ(g[0x1220], 0xAA);                                           /* 32-byte struct */
    CHECK_EQ(call("sceAudioOutGetLastOutputTime", h, 0x1300, 0, 0, 0, 0), 0);
    CHECK_EQ(r64(0x1300), 5000);
    /* batched output: array of {handle, ptr} */
    uint64_t pair[2] = {h, 0x1000};
    memcpy(g + 0x1400, pair, 16);
    CHECK_EQ(call("sceAudioOutOutputs", 0x1400, 1, 0, 0, 0, 0), 256);
    CHECK_EQ(call("sceAudioOutOutputs", 0x1400, 0, 0, 0, 0, 0), ME1_AUDIO_ERROR_INVALID_POINTER);
    CHECK_EQ(call("sceAudioOutClose", h, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceAudioOutOutput", h, 0x1000, 0, 0, 0, 0), ME1_AUDIO_ERROR_NOT_OPENED);
    CHECK_EQ(call("sceAudioOutClose", h, 0, 0, 0, 0, 0), ME1_AUDIO_ERROR_NOT_OPENED);
    CHECK_EQ(call("sceAudioOutOutput", 5, 0x1000, 0, 0, 0, 0), ME1_AUDIO_ERROR_INVALID_PORT);
    CHECK_EQ(call("sceAudioOutClose", 0, 0, 0, 0, 0, 0), ME1_AUDIO_ERROR_INVALID_PORT);

    /* port exhaustion, then reuse of a freed slot */
    uint64_t hs[16];
    for (int i = 0; i < 16; i++) hs[i] = call("sceAudioOutOpen", 0, 0, 0, 1024, 48000, 4);
    CHECK_EQ(call("sceAudioOutOpen", 0, 0, 0, 1024, 48000, 4), ME1_AUDIO_ERROR_PORT_FULL);
    CHECK_EQ(call("sceAudioOutGetPortState", hs[3], 0x1200, 0, 0, 0, 0), 0);
    CHECK_EQ(g[0x1202], 2);                                               /* float stereo */
    call("sceAudioOutClose", hs[3], 0, 0, 0, 0, 0);
    CHECK_EQ(call("sceAudioOutOpen", 0, 0, 0, 1024, 48000, 4), hs[3]);

    /* lenient accepts what the engine always got; strict returns the SDK codes */
    me1_io_reset();
    CHECK(call("sceAudioOutOpen", 0, 9, 0, 100, 44100, 99) >= 0x20000000ull);
    me1_io_reset();
    me1_io_set_strict(1);
    CHECK_EQ(call("sceAudioOutOpen", 0, 0, 0, 256, 48000, 1), ME1_AUDIO_ERROR_NOT_INIT);
    call("sceAudioOutInit", 0, 0, 0, 0, 0, 0);
    CHECK_EQ(call("sceAudioOutOpen", 0, 9, 0, 256, 48000, 1), ME1_AUDIO_ERROR_INVALID_PORT_TYPE);
    CHECK_EQ(call("sceAudioOutOpen", 0, 0, 0, 100, 48000, 1), ME1_AUDIO_ERROR_INVALID_SIZE);
    CHECK_EQ(call("sceAudioOutOpen", 0, 0, 0, 4096, 48000, 1), ME1_AUDIO_ERROR_INVALID_SIZE);
    CHECK_EQ(call("sceAudioOutOpen", 0, 0, 0, 256, 44100, 1), ME1_AUDIO_ERROR_INVALID_SAMPLE_FREQ);
    CHECK_EQ(call("sceAudioOutOpen", 0, 0, 0, 256, 48000, 8), ME1_AUDIO_ERROR_INVALID_FORMAT);
    CHECK(call("sceAudioOutOpen", 0, 14, 0, 256, 48000, 1) >= 0x20000000ull);   /* 5-8, 14, 126, 127 are valid types */
    CHECK(call("sceAudioOutOpen", 0, 126, 0, 256, 48000, 1) >= 0x20000000ull);
    me1_io_reset();
    call("sceAudioOutInit", 0, 0, 0, 0, 0, 0);
    h = call("sceAudioOutOpen", 0, 127, 0, 2048, 48000, 7);
    CHECK_EQ(h, 0x20000000ull | (127ull << 16) | 0);   /* type 127 in the handle */
    CHECK_EQ(call("sceAudioOutOutput", h, GSIZE + 16, 0, 0, 0, 0), ME1_AUDIO_ERROR_INVALID_POINTER);
    CHECK_EQ(call("sceAudioOutOutput", h, 0x1000, 0, 0, 0, 0), 2048);
    me1_io_set_strict(0);
}

static void test_dispatch(void) {
    uint64_t a[38] = {0}, ret = 7;
    CHECK_EQ(me1_io_hle("malloc", a, g, GSIZE, &ret), 0);
    CHECK_EQ(me1_io_hle("sceKernelUsleep", a, g, GSIZE, &ret), 0);
    CHECK_EQ(ret, 7);
}

static uint32_t ime_pad_buttons(void) {
    CHECK_EQ(call("scePadReadState", 1, 0x1800, 0, 0, 0, 0), 0);
    return r32(0x1800);
}

static void test_ime(void) {
    enum { KEYBOARD = 0x1000, PARAM = 0x1100, NAME = 0x1200, RESULT = 0x1300 };
    const uint64_t handler = 0x4000, text_ptr = NAME;
    const uint32_t max_units = 16;
    struct overlay_snapshot panel;

    me1_io_reset();
    me1_io_set_pad_sampler(sampler);
    me1_pad_neutral(&injected);
    injected_connected = 1;
    memset(g + PARAM, 0, 96);
    memcpy(g + KEYBOARD + 16, &handler, sizeof handler);
    memcpy(g + PARAM + 0x24, &max_units, sizeof max_units);
    memcpy(g + PARAM + 0x28, &text_ptr, sizeof text_ptr);
    memcpy(g + NAME, jane, sizeof jane);
    CHECK_EQ(call("sceImeKeyboardOpen", 1, KEYBOARD, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceImeKeyboardOpen", 1, KEYBOARD, 0, 0, 0, 0), 0x80bc0001u);
    injected.buttons = ME1_PAD_CROSS;
    CHECK_EQ(call("sceImeDialogInit", PARAM, 0, 0, 0, 0, 0), 0);
    CHECK(overlay_ime_snapshot(&panel));
    CHECK(strcmp(panel.lines[1], "First name: Jane") == 0);
    CHECK(strstr(panel.lines[2], "Accept") && strstr(panel.lines[2], "Cancel"));
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 1);
    CHECK_EQ(ime_pad_buttons(), 0);
    injected.buttons = 0;
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 1);
    injected.buttons = ME1_PAD_R2;
    injected.r2 = 0xff;
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 2);
    CHECK_EQ(call("sceImeDialogGetResult", RESULT, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(r32(RESULT), 0);
    CHECK(memcmp(g + NAME, jane, sizeof jane) == 0);
    CHECK_EQ(call("sceImeDialogTerm", 0, 0, 0, 0, 0, 0), 0);
    CHECK(!overlay_ime_snapshot(&panel));
    CHECK_EQ(ime_pad_buttons(), 0);
    CHECK_EQ(g[0x1800 + 9], 0);
    injected.buttons = 0;
    injected.r2 = 0;
    CHECK_EQ(ime_pad_buttons(), 0);

    CHECK_EQ(call("sceImeDialogInit", PARAM, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 1);
    injected.buttons = ME1_PAD_CIRCLE;
    CHECK_EQ(ime_pad_buttons(), 0);
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 2);
    CHECK_EQ(call("sceImeDialogGetResult", RESULT, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(r32(RESULT), 1);
    CHECK(memcmp(g + NAME, jane, sizeof jane) == 0);
    CHECK_EQ(call("sceImeDialogTerm", 0, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(ime_pad_buttons(), 0);
    injected.buttons = 0;
    CHECK_EQ(ime_pad_buttons(), 0);
    injected.buttons = ME1_PAD_CIRCLE;
    CHECK_EQ(ime_pad_buttons(), ME1_PAD_CIRCLE);
    CHECK_EQ(call("sceImeDialogInit", PARAM, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceImeDialogAbort", 0, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 2);
    CHECK_EQ(call("sceImeDialogGetResult", RESULT, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(r32(RESULT), 2);
    CHECK_EQ(call("sceImeDialogTerm", 0, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceImeKeyboardClose", 1, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceImeKeyboardOpen", 1, KEYBOARD, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceImeKeyboardClose", 1, 0, 0, 0, 0, 0), 0);
    me1_io_reset();
}

static void test_ime_native(void) {
    enum { PARAM = 0x1100, NAME = 0x1200, RESULT = 0x1300 };
    const uint64_t text_ptr = NAME;
    const uint32_t max_units = 4;
    struct overlay_snapshot panel;

    me1_io_reset();
    me1_pad_neutral(&injected);
    memset(g + PARAM, 0, 96);
    memcpy(g + PARAM + 0x24, &max_units, sizeof max_units);
    memcpy(g + PARAM + 0x28, &text_ptr, sizeof text_ptr);
    memcpy(g + NAME, jane, sizeof jane);
    mock_swkbd_open = 1;
    mock_swkbd_reply = ME1_SWKBD_RUNNING;
    CHECK_EQ(call("sceImeDialogInit", PARAM, 0, 0, 0, 0, 0), 0);
    CHECK(!overlay_ime_snapshot(&panel));
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 1);
    injected.buttons = ME1_PAD_OPTIONS | ME1_PAD_LEFT;
    CHECK(!me1_lift_exit_update(1, 1, 1));
    CHECK(!me1_lift_exit_requested());
    CHECK_EQ(ime_pad_buttons(), 0);
    mock_swkbd_reply = ME1_SWKBD_ACCEPTED;
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 2);
    CHECK_EQ(call("sceImeDialogGetResult", RESULT, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(r32(RESULT), 0);
    CHECK(memcmp(g + NAME, edited, sizeof edited) == 0);
    CHECK(!me1_lift_exit_update(1, 0, 1));
    me1_ime_note_flip(100);
    CHECK_EQ(call("sceImeDialogTerm", 0, 0, 0, 0, 0, 0), 0);
    CHECK(!me1_lift_exit_update(0, 0, 0));  /* applet took the pad */
    CHECK(!me1_lift_exit_update(1, 1, 1));  /* it reappears with + still held */
    CHECK(!me1_lift_exit_requested());
    CHECK_EQ(ime_pad_buttons(), 0);
    fake_time += 120000;
    CHECK_EQ(ime_pad_buttons(), 0);
    injected.buttons = 0;
    CHECK(!me1_lift_exit_update(0, 0, 1));
    CHECK_EQ(ime_pad_buttons(), 0);
    injected.buttons = ME1_PAD_LEFT;
    CHECK_EQ(ime_pad_buttons(), ME1_PAD_LEFT);

    memcpy(g + NAME, jane, sizeof jane);
    mock_swkbd_reply = ME1_SWKBD_CANCELLED;
    CHECK_EQ(call("sceImeDialogInit", PARAM, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 2);
    CHECK_EQ(call("sceImeDialogGetResult", RESULT, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(r32(RESULT), 1);
    CHECK(memcmp(g + NAME, jane, sizeof jane) == 0);
    me1_ime_note_flip(101);
    CHECK_EQ(call("sceImeDialogTerm", 0, 0, 0, 0, 0, 0), 0);

    injected.buttons = 0;
    mock_swkbd_reply = ME1_SWKBD_FAILED;
    CHECK_EQ(call("sceImeDialogInit", PARAM, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 1);
    CHECK(overlay_ime_snapshot(&panel));
    CHECK(strcmp(panel.lines[1], "First name: Jane") == 0);
    injected.buttons = ME1_PAD_CROSS;
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 1);
    fake_time += 120000;
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 1);
    injected.buttons = 0;
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 1);
    injected.buttons = ME1_PAD_OPTIONS;
    CHECK(!me1_lift_exit_update(1, 1, 1));
    CHECK_EQ(call("sceImeDialogGetStatus", 0, 0, 0, 0, 0, 0), 2);
    CHECK_EQ(call("sceImeDialogGetResult", RESULT, 0, 0, 0, 0, 0), 0);
    CHECK_EQ(r32(RESULT), 0);
    CHECK(memcmp(g + NAME, jane, sizeof jane) == 0);
    CHECK_EQ(call("sceImeDialogTerm", 0, 0, 0, 0, 0, 0), 0);
    CHECK(!me1_lift_exit_update(1, 0, 1));
    CHECK(!me1_lift_exit_requested());
    CHECK_EQ(ime_pad_buttons(), 0);
    injected.buttons |= ME1_PAD_LEFT;
    CHECK_EQ(ime_pad_buttons(), ME1_PAD_LEFT);
    CHECK(!me1_lift_exit_update(0, 0, 1));
    CHECK(me1_lift_exit_update(1, 1, 1));
    CHECK(me1_lift_exit_requested());
    CHECK_EQ(mock_swkbd_closes, 3);
    me1_io_reset();
}

int main(void) {
    test_hid_mapping();
    test_pad();
    test_user_service();
    test_audio();
    test_dispatch();
    test_ime();
    test_ime_native();
    printf("io_hle: %d checks, %d failures\n", checks, failures);
    printf(failures ? "FAIL\n" : "PASS\n");
    return failures ? 1 : 0;
}
