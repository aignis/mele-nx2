#include <stdio.h>
#include <stdlib.h>
#include "libavformat/avformat.h"
#include "libavcodec/avcodec.h"
#define CHECK(x) do { if ((x)<0) {fprintf(stderr,"failure line %d\n",__LINE__);return 1;} } while(0)
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 AVFormatContext *fmt=NULL; CHECK(avformat_open_input(&fmt,argv[1],NULL,NULL));
 int vi=-1; for(unsigned i=0;i<fmt->nb_streams;i++)if(fmt->streams[i]->codecpar->codec_type==AVMEDIA_TYPE_VIDEO){vi=i;break;}
 if(vi<0)return 3;
 const AVCodec *codec=avcodec_find_decoder(fmt->streams[vi]->codecpar->codec_id);
 AVCodecContext *ctx=avcodec_alloc_context3(codec);CHECK(avcodec_parameters_to_context(ctx,fmt->streams[vi]->codecpar));ctx->thread_count=1;CHECK(avcodec_open2(ctx,codec,NULL));
 AVPacket *pkt=av_packet_alloc(); AVFrame *f=av_frame_alloc();FILE *out=fopen(argv[2],"wb");if(!out)return 4;
 int count=0,packets=0;
 while(count<2 && av_read_frame(fmt,pkt)>=0){
 if(pkt->stream_index==vi){packets++;CHECK(avcodec_send_packet(ctx,pkt));
 int ret;while(count<2 && (ret=avcodec_receive_frame(ctx,f))>=0){
 if(f->format!=AV_PIX_FMT_YUV420P || f->width!=2880 || f->height!=1620)return 5;
 for(int c=0;c<3;c++){int w=f->width>>(c!=0),h=f->height>>(c!=0);for(int y=0;y<h;y++)if(fwrite(f->data[c]+y*f->linesize[c],1,w,out)!=(size_t)w)return 6;}
 fprintf(stderr,"frame=%d width=%d height=%d pts=%ld strides=%d,%d,%d\n",++count,f->width,f->height,(long)f->pts,f->linesize[0],f->linesize[1],f->linesize[2]);av_frame_unref(f);
 }}av_packet_unref(pkt);}
 fclose(out);fprintf(stderr,"video_packets=%d frames=%d\n",packets,count);
 av_frame_free(&f);av_packet_free(&pkt);avcodec_free_context(&ctx);avformat_close_input(&fmt);return count==2?0:7;
}
