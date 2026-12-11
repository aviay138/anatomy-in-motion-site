#include <stdio.h>
#include <stdlib.h>
#include <math.h>
/* stdin: int W,H,n; then n triangles of 9 pos (screen x,y,depth), 9 normals (view space), 3 rgb. stdout: RGBA. */
int main(void){
  int W,H,n; if(fread(&W,4,1,stdin)!=1||fread(&H,4,1,stdin)!=1||fread(&n,4,1,stdin)!=1) return 1;
  float *z=malloc(sizeof(float)*W*H); unsigned char *im=calloc(W*H,4);
  for(int i=0;i<W*H;i++) z[i]=1e30f;
  float t[21];
  for(int k=0;k<n;k++){
    if(fread(t,4,21,stdin)!=21) return 2;
    float x0=t[0],y0=t[1],x1=t[3],y1=t[4],x2=t[6],y2=t[7];
    float area=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0); if(fabsf(area)<1e-8f) continue;
    int ax=(int)floorf(fminf(x0,fminf(x1,x2))), bx=(int)ceilf(fmaxf(x0,fmaxf(x1,x2)));
    int ay=(int)floorf(fminf(y0,fminf(y1,y2))), by=(int)ceilf(fmaxf(y0,fmaxf(y1,y2)));
    if(ax<0)ax=0; if(ay<0)ay=0; if(bx>=W)bx=W-1; if(by>=H)by=H-1;
    for(int y=ay;y<=by;y++) for(int x=ax;x<=bx;x++){
      float px=x+.5f,py=y+.5f;
      float w0=((x1-px)*(y2-py)-(x2-px)*(y1-py))/area, w1=((x2-px)*(y0-py)-(x0-px)*(y2-py))/area, w2=1-w0-w1;
      if(w0<-1e-5f||w1<-1e-5f||w2<-1e-5f) continue;
      float d=w0*t[2]+w1*t[5]+w2*t[8]; int p=y*W+x; if(d>=z[p]) continue; z[p]=d;
      float nx=w0*t[9]+w1*t[12]+w2*t[15], ny=w0*t[10]+w1*t[13]+w2*t[16], nz=w0*t[11]+w1*t[14]+w2*t[17];
      float L=sqrtf(nx*nx+ny*ny+nz*nz)+1e-9f; nx/=L;ny/=L;nz/=L; if(nz<0){nx=-nx;ny=-ny;nz=-nz;}
      float key=fmaxf(0,-.45f*nx+.6f*ny+.66f*nz), fill=fmaxf(0,.8f*nx-.1f*ny+.6f*nz);
      float rim=powf(1-nz,3), spec=powf(fmaxf(0,-.25f*nx+.35f*ny+.9f*nz),40);
      for(int c=0;c<3;c++){
        float tint=c==0?.34f:c==1?.30f:.42f;
        float v=t[18+c]*(tint+.68f*key+.12f*fill)+.35f*rim*(c==2?1.f:.8f)+.16f*spec;
        im[p*4+c]=(unsigned char)(255*fminf(1,v));
      }
      im[p*4+3]=255;
    }
  }
  /* soft ambient occlusion from the depth buffer */
  int R=W/90; 
  unsigned char *out=malloc(W*H*4);
  for(int y=0;y<H;y++) for(int x=0;x<W;x++){
    int p=y*W+x; float f=1;
    if(im[p*4+3]){ int occ=0,tot=0;
      for(int j=0;j<12;j++){ float a=j*.5236f; for(int s=1;s<=2;s++){ int qx=x+(int)(cosf(a)*R*s/2), qy=y+(int)(sinf(a)*R*s/2);
        if(qx<0||qy<0||qx>=W||qy>=H) continue; tot++; if(z[qy*W+qx]<z[p]-6) occ++; }}
      f=1-.45f*(tot?(float)occ/tot:0);
    }
    for(int c=0;c<3;c++) out[p*4+c]=(unsigned char)(im[p*4+c]*f);
    out[p*4+3]=im[p*4+3];
  }
  fwrite(out,4,W*H,stdout); return 0;
}
