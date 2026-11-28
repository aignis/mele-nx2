// Reproduce buffered Bink use after FIOS closes, using the real dispatcher.
#define main t63_existing_fios_checks
#include "fios.c"
#undef main
extern void t63_lifetime_mode(int on);
extern void t63_lifetime_submit(unsigned active, unsigned wait);
extern void t63_lifetime_totals(unsigned opens,unsigned closes,unsigned eligible,unsigned waits);
int main(void) {
 fios_init_table();
 fios_files[1]=(fios_file){"GLO_Relay_LOAD.bik",(const uint8_t*)"BIKbytes",8};
 fios_files[2]=(fios_file){"test.txt",(const uint8_t*)"data",4};fios_nfiles=3;
 t63_lifetime_mode(1); // On BEFORE either read; excludes late user toggle.
 for(unsigned movie=0;movie<2;++movie) {
  unsigned h=open_file("/app0/BioGame/Movies/GLO_Relay_LOAD.bik");
  assert(!t537_bink_active());
  assert(call("sceFiosFHPreadSync",h,128,8,0)==8&&t537_bink_active());
  assert(!call("sceFiosFHCloseSync",h,0,0,0));
  assert(!memcmp(guest+128,"BIKbytes",8)); // Buffered contents outlive the file.
  for(unsigned tick=0;tick<10;++tick)t63_lifetime_submit(0,0);
 }
 t63_lifetime_totals(2,2,0,0);
 unsigned h=open_file("/app0/BioGame/Movies/GLO_Relay_LOAD.bik");
 assert(call("sceFiosFHReadSync",h,128,8,0)==8);
 t63_lifetime_submit(1,1); // Positive control: live read handle DOES gate.
 t63_lifetime_mode(0);t63_lifetime_submit(1,0);
 assert(!call("sceFiosFHCloseSync",h,0,0,0));
 unsigned reused=open_file("/app0/test.txt");assert(reused==h);
 assert(call("sceFiosFHReadSync",reused,128,4,0)==4);
 t63_lifetime_mode(1);t63_lifetime_submit(0,0);
 t63_lifetime_totals(3,3,2,1);
 assert(!call("sceFiosFHCloseSync",reused,0,0,0));
 puts("T63 LIFETIME PASS buffered read-close-submit twice: On, open=2 close=2 eligible=0 wait=0; live/Off/reuse controls PASS");
}
