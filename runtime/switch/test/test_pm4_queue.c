/* PM4 scheduler regression: compile with lift_pm4_queue.c and -DLIFT_PM4_TEST. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../source/lift_pm4_queue.h"
uint8_t *guest;
static uint64_t now, flip_label;
static unsigned executed, yields;
static int runnable;
uint64_t lift_pm4_test_now_ns(void) { return now; }
void me1_yield(void) { yields++; now += 1000000; }
int me1_has_runnable_other(void) { return runnable; }
int lift_videoout_label_pending(uint64_t a) { return a == flip_label && *(uint32_t *)(guest+a) != 0; }
void lift_pm4_execute_packet(uint64_t a, uint64_t n) { (void)a; (void)n; executed++; }
static void put(uint64_t a, uint32_t x) { memcpy(guest+a, &x, 4); }
static void stream(uint64_t cmd, uint64_t label) {
    put(cmd, 0xc0053c00); put(cmd+4,0x13); put(cmd+8,(uint32_t)label); put(cmd+12,0);
    put(cmd+16,0); put(cmd+20,0xffffffff); put(cmd+24,10); put(cmd+28,0xc0001000); put(cmd+32,0);
}
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d\n", __LINE__); return 1; } } while (0)
int main(void) {
    guest=calloc(1,64u*1024*1024); CHECK(guest);
    stream(0x1000,0x2000); CHECK(!lift_pm4_enqueue(0x1000,9)); CHECK(executed==1 && yields==0);
    put(0x2000,1); flip_label=0x2000; runnable=1;
    CHECK(!lift_pm4_enqueue(0x1000,9)); CHECK(executed==1);
    stream(0x1100,0x2100); CHECK(!lift_pm4_enqueue(0x1100,9)); CHECK(executed==1);
    put(0x2000,0); lift_pm4_resume(); CHECK(executed==3);
    /* Address low bits select byte swapping, not an unaligned load. */
    stream(0x1300,0x2300); put(0x2300,0x11223344); put(0x1308,0x2301); put(0x1310,0x22114433);
    CHECK(!lift_pm4_enqueue(0x1300,9)); CHECK(executed==4);
    put(0x1308,0x2302); put(0x1310,0x44332211); CHECK(!lift_pm4_enqueue(0x1300,9)); CHECK(executed==5);
    put(0x1308,0x2303); put(0x1310,0x33441122); CHECK(!lift_pm4_enqueue(0x1300,9)); CHECK(executed==6);
    stream(0x1200,0x2200); put(0x2200,1); runnable=0; flip_label=0;
    CHECK(!lift_pm4_enqueue(0x1200,9)); CHECK(executed==7 && yields>=50 && now>=50000000);
    /* A suspended indirect buffer retains both its own PC and its parent's PC. */
    stream(0x1400,0x2400); put(0x2400,1); flip_label=0x2400; runnable=1;
    put(0x1500,0xc0023f00); put(0x1504,0x1400); put(0x1508,0); put(0x150c,9);
    put(0x1510,0xc0001000); put(0x1514,0);
    CHECK(!lift_pm4_enqueue(0x1500,6)); CHECK(executed==7);
    put(0x2400,0); lift_pm4_resume(); CHECK(executed==9);
    /* A flip still pending is eventually released by the scheduler watchdog. */
    stream(0x1600,0x2600); put(0x2600,1); flip_label=0x2600;
    CHECK(!lift_pm4_enqueue(0x1600,9)); CHECK(executed==9);
    now += 1999000000ull; lift_pm4_resume(); CHECK(executed==9);
    now += 1000000ull; lift_pm4_resume(); CHECK(executed==10);
    stream(0x1700,0x2700); put(0x2700,1); flip_label=0x2700; runnable=0;
    uint64_t start=now; unsigned before=yields;
    CHECK(!lift_pm4_enqueue(0x1700,9)); CHECK(executed==11 && now-start>=2000000000ull && yields-before>=2000);
    printf("PM4 wait: satisfied, suspended/resumed in order, nested IB, timeouts: PASS\n"); return 0;
}
