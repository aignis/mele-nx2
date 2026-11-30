#include "t8_fps_hud.h"
#include <cassert>
#include <vector>
#include <string>
#include <cstdio>
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown*b){*b={};return 0;}
int main(){using namespace T8::FpsHud;
 for(auto e:{VkExtent2D{1280,720},VkExtent2D{1920,1080},VkExtent2D{0,0},VkExtent2D{16,16},VkExtent2D{3840,2160}}){
 auto g=lift_hud_geometry(e.width,e.height);
 if(!g.rows||g.columns<3)continue;
 HudRect rect{0,0,g.width,g.height,g.scale,true};
 assert(g.width<=e.width&&g.height<=e.height);
 const size_t bytes=size_t(g.width)*g.height*4;
 std::vector<unsigned char> allocation(bytes+128,0xCD);auto pixels=allocation.data()+64;
 std::string input;for(unsigned i=0;i<g.rows;++i){if(i)input+='\n';input+="> "+std::string(g.columns-2,'A');}
 assert(RasterizeBanner(pixels,rect,input.c_str(),false,true));
 // Every glyph on every row, including after the historical 16-line cap.
 for(unsigned row=0;row<g.rows;++row)for(unsigned col=2;col<g.columns;++col){
 auto glyph=GlyphRows('A');
 for(unsigned y=0;y<7;++y)for(unsigned x=0;x<5;++x)for(unsigned sy=0;sy<g.scale;++sy)for(unsigned sx=0;sx<g.scale;++sx){
 size_t py=LIFT_HUD_PAD_Y+(row*9+y)*g.scale+sy,px=LIFT_HUD_PAD_X+(col*6+x)*g.scale+sx;
 const auto off=(py*g.width+px)*4;
 if((glyph[y]>>(4-x))&1){assert(pixels[off]==245&&pixels[off+1]==247&&pixels[off+2]==250);}else{assert(pixels[off]==37&&pixels[off+1]==43&&pixels[off+2]==55);}
 }
 // Selection accent follows the same full row budget.
 size_t off=(size_t(6+row*9*g.scale)*g.width+2)*4;assert(pixels[off]==59&&pixels[off+1]==130);
 }
 for(unsigned i=0;i<64;++i)assert(allocation[i]==0xCD&&allocation[bytes+64+i]==0xCD);
 auto snapshot=allocation;
 assert(!RasterizeBanner(pixels,rect,(input+"\nA").c_str(),false,true));assert(allocation==snapshot);
 assert(!RasterizeBanner(pixels,rect,std::string(g.columns+1,'A').c_str(),false,true));assert(allocation==snapshot);
 printf("PASS %ux%u columns=%u rows=%u footer=%u pixels=%zu\n",e.width,e.height,g.columns,g.rows,g.footer_height,bytes);
 }
 char out[2048];unsigned rows;
 assert(lift_hud_wrap(out,sizeof out,"> ABCDEFGHIJKL\n  1234567890",8,&rows));assert(std::string(out)=="> ABCDEF\n> GHIJKL\n  123456\n  7890"&&rows==4);
 char small[4]={'x'};assert(!lift_hud_wrap(small,sizeof small,"too long",8,&rows)&&small[0]==0&&rows==0);
 assert(lift_hud_wrap(out,sizeof out,"A\n",8,&rows)&&rows==2);
}
