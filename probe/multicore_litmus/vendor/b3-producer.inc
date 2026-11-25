enum {
    IT_NOP = 0x10, IT_DISPATCH_DIRECT = 0x15, IT_DISPATCH_INDIRECT = 0x16, IT_DRAW_INDIRECT = 0x24,
    IT_DRAW_INDEX_INDIRECT = 0x25, IT_DRAW_INDEX_2 = 0x27, IT_DRAW_INDEX_AUTO = 0x2d,
    IT_DRAW_INDEX_OFFSET_2 = 0x35, IT_WRITE_DATA = 0x37, IT_WAIT_REG_MEM = 0x3c,
    IT_INDIRECT_BUFFER = 0x3f, IT_EVENT_WRITE = 0x46, IT_EVENT_WRITE_EOP = 0x47,
    IT_EVENT_WRITE_EOS = 0x48, IT_RELEASE_MEM = 0x49, IT_DMA_DATA = 0x50, IT_ACQUIRE_MEM = 0x58,
    IT_SET_CONTEXT_REG = 0x69, IT_SET_SH_REG = 0x76, IT_SET_UCONFIG_REG = 0x79,
};
static inline int gok(uint64_t a, uint64_t n) { return a && a < GNM_GUEST_SIZE && n <= GNM_GUEST_SIZE - a; }
static inline uint32_t *gp32(uint64_t a) { return (uint32_t *)(void *)(guest + a); }

static void put_label(uint64_t addr, uint32_t data_sel, uint32_t lo, uint32_t hi) {
    if (data_sel == 1) {
        if (addr & 3) { st_bad++; return; }
        if (!gok(addr,4)) return;
        __atomic_store_n(gp32(addr),lo,__ATOMIC_RELEASE);
    } else if (data_sel == 2 || data_sel == 3 || data_sel == 4) {
        if (addr & 3) { st_bad++; return; }
        if (!gok(addr,8)) return;
        uint64_t value = (uint64_t)lo | ((uint64_t)hi << 32);
        if (data_sel != 2) {
#ifdef GNM_HOST_TEST_CLOCK
            value = GNM_HOST_TEST_CLOCK();
#else
            /* Existing Switch clock policy: CNTPCT, never forbidden CNTVCT. */
            __asm__ volatile("mrs %0, cntpct_el0" : "=r"(value));
#endif
        }
        if (!(addr & 7)) {
            label_store64_release(guest+addr,value);
        } else {
            __atomic_store_n(&gp32(addr)[1],(uint32_t)(value>>32),__ATOMIC_RELAXED);
            __atomic_store_n(&gp32(addr)[0],(uint32_t)value,__ATOMIC_RELEASE);
            st_label_split++;
        }
    } else return;
    st_labels++;
}

static void process_locked(uint64_t addr, uint64_t dwords, int depth) {
    if (depth > 4 || !gok(addr, dwords * 4)) { st_bad++; return; }
    const uint32_t *c = gp32(addr), *end = c + dwords;
    while (c < end) {
        uint32_t h = *c, type = h >> 30;
        if (type == 2) { c++; continue; }                     /* type-2 filler */
        if (type != 3) { st_bad++; return; }                  /* type 0/1 not expected */
        uint32_t op = (h >> 8) & 0xff, n = ((h >> 16) & 0x3fff) + 1;   /* body dwords */
        const uint32_t *b = c + 1;
        if (b + n > end) { st_bad++; return; }
        {   /* diagnostics: first sighting of each PM4 opcode / EVENT_WRITE event type */
            static uint64_t seen_op[4], seen_ev;
            if (!(seen_op[op >> 6 & 3] & (1ull << (op & 63)))) { seen_op[op >> 6 & 3] |= 1ull << (op & 63); me1_log("[gnm] first PM4 op=", op); }
            if (op == IT_EVENT_WRITE && !(seen_ev & (1ull << (b[0] & 63)))) { seen_ev |= 1ull << (b[0] & 63); me1_log("[gnm] first EVENT_WRITE ctl=", b[0]); }
        }
        switch (op) {
        case IT_DRAW_INDEX_2: case IT_DRAW_INDEX_AUTO: case IT_DRAW_INDEX_OFFSET_2:
        case IT_DRAW_INDIRECT: case IT_DRAW_INDEX_INDIRECT:
            st_draws++; break;
        case IT_DISPATCH_DIRECT: case IT_DISPATCH_INDIRECT:
            st_dispatches++; break;
        case IT_EVENT_WRITE:
            /* ZPASS_DONE (0x15) / PIXEL_PIPE_STAT_DUMP (0x39, what Gnm's ZPass Begin/End emit): the occlusion-query result. Each render backend (RB) writes a 16-byte
             * entry {begin, end} (Begin writes at the query address, End at address + 8) with bit 63 set
             * as "valid". The engine polls those words (GetRenderQueryResult: AND of every word, wait for
             * bit 63); without the write the render thread waits forever. Report a growing sample count
             * so end > begin (visible). 8 RBs: sceKernelIsNeoMode() is 0 (base PS4). */
            if (((b[0] & 0x3f) == 0x15 || (b[0] & 0x3f) == 0x39) && n >= 3) {
                uint64_t qa = b[1] | ((uint64_t)(b[2] & 0xffff) << 32);
                static uint64_t zp_seq;
                static unsigned zp_logged;
                if (gok(qa, 8 * 16)) {
                    uint64_t v = (1ull << 63) | ++zp_seq;
                    for (int rb = 0; rb < 8; rb++) {
                        gp32(qa + 16 * rb)[0] = (uint32_t)v; gp32(qa + 16 * rb)[1] = (uint32_t)(v >> 32);
                    }
                    st_labels++;
                }
                if (zp_logged < 8) { zp_logged++; me1_log("[gnm] ZPASS/PIPE_STAT_DUMP addr=", qa); }
            }
            break;
        case IT_EVENT_WRITE_EOP:
            put_label(b[1] | ((uint64_t)(b[2] & 0xffff) << 32), (b[2] >> 29) & 7, b[3], b[4]);
            break;
        case IT_RELEASE_MEM:
            put_label(b[2] | ((uint64_t)b[3] << 32), (b[1] >> 29) & 7, b[4], b[5]);
            break;
        case IT_EVENT_WRITE_EOS:
            if (((b[2] >> 29) & 7) == 2) put_label(b[1] | ((uint64_t)(b[2] & 0xffff) << 32), 1, b[3], 0);
            break;
        case IT_WRITE_DATA: {
            uint32_t dst_sel = (b[0] >> 8) & 0xf;
            uint64_t a = b[1] | ((uint64_t)b[2] << 32);
            if ((dst_sel == 5 || dst_sel == 2) && n >= 3 && !(a & 3) && gok(a, (uint64_t)(n - 3) * 4)) {
                /* Any dword may be a polled publication flag (WAIT_REG_MEM is
                 * 32-bit acquire); the packet does not identify a final flag.
                 * Release each dword, preserving preceding data -> observed flag.
                 * This does not promise an atomic multi-dword packet. */
                for (uint32_t i = 0; i < n - 3; i++)
                    __atomic_store_n(&gp32(a)[i],b[3+i],__ATOMIC_RELEASE);
                st_labels++;
            }
            break;
        }
        case IT_INDIRECT_BUFFER:
            process_locked(b[0] | ((uint64_t)(b[1] & 0xffff) << 32), b[2] & 0xfffff, depth + 1);
            break;
        default: break;
        }
        c = b + n;
    }
}
