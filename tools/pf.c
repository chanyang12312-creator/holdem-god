// 프리플랍 올인 계산용: 7장 족보 판정, 169 시작패 승률표, 특정 패 vs 169 승률
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
static uint64_t rs=88172645463325252ULL;
static inline uint64_t xr(void){rs^=rs<<13;rs^=rs>>7;rs^=rs<<17;return rs;}
static inline int rnd(int n){return (int)((xr()>>11)%n);}
static int topbit(int m){return 31-__builtin_clz(m);}
static int straight(int m){ if(m&(1<<12)) m|=1<<13; m<<=0; // bit13 = ace high, also ace low via shift
  int x=(m<<1)|((m>>12)&1); // x bit0 = ace low, bit r+1 = rank r
  for(int hi=13;hi>=4;hi--) if(((x>>(hi-4))&31)==31) return hi; return -1; }
// returns comparable value: cat<<20 | kickers
static int eval7(const int*c){
  int rc[13]={0},sm[4]={0},sn[4]={0},all=0;
  for(int i=0;i<7;i++){int r=c[i]>>2,s=c[i]&3;rc[r]++;sm[s]|=1<<r;sn[s]++;all|=1<<r;}
  for(int s=0;s<4;s++) if(sn[s]>=5){int st=straight(sm[s]&0x1fff); if(st>=0) return (8<<20)|st;
      int m=sm[s],v=0;for(int k=0;k<5;k++){int t=topbit(m);v=v*16+t;m&=~(1<<t);} return (5<<20)|v;}
  int quad=-1,trips[2]={-1,-1},nt=0,pairs[3]={-1,-1,-1},np=0;
  for(int r=12;r>=0;r--){ if(rc[r]==4)quad=r; else if(rc[r]==3){if(nt<2)trips[nt++]=r;} else if(rc[r]==2){if(np<3)pairs[np++]=r;} }
  if(quad>=0){int m=all&~(1<<quad);return (7<<20)|(quad<<4)|topbit(m);}
  if(nt>=1 && (nt>=2||np>=1)){int p=nt>=2?trips[1]:pairs[0]; if(nt>=2&&np>=1&&pairs[0]>p)p=pairs[0]; return (6<<20)|(trips[0]<<4)|p;}
  int st=straight(all); if(st>=0) return (4<<20)|st;
  if(nt==1){int m=all&~(1<<trips[0]);int a=topbit(m);m&=~(1<<a);int b=topbit(m);return (3<<20)|(trips[0]<<8)|(a<<4)|b;}
  if(np>=2){int m=all&~(1<<pairs[0])&~(1<<pairs[1]);return (2<<20)|(pairs[0]<<8)|(pairs[1]<<4)|topbit(m);}
  if(np==1){int m=all&~(1<<pairs[0]),v=pairs[0];for(int k=0;k<3;k++){int t=topbit(m);v=v*16+t;m&=~(1<<t);}return (1<<20)|v;}
  int m=all,v=0;for(int k=0;k<5;k++){int t=topbit(m);v=v*16+t;m&=~(1<<t);}return v;
}
static int cls(int a,int b){int r1=a>>2,r2=b>>2; if(r1<r2){int t=r1;r1=r2;r2=t;} if(r1==r2) return r1*13+r1; return ((a&3)==(b&3))? r1*13+r2 : r2*13+r1;}
static int combos[169][16][2],ncomb[169];
static void build(void){ for(int a=0;a<52;a++)for(int b=a+1;b<52;b++){int k=cls(a,b);combos[k][ncomb[k]][0]=a;combos[k][ncomb[k]][1]=b;ncomb[k]++;} }
// equity of fixed hand (h0,h1) vs random combo of class k, n samples; also count non-conflicting combos
static double eqvs(int h0,int h1,int k,int n,int*cnt){
  int ok[16][2],m=0; for(int i=0;i<ncomb[k];i++){int a=combos[k][i][0],b=combos[k][i][1]; if(a==h0||a==h1||b==h0||b==h1)continue; ok[m][0]=a;ok[m][1]=b;m++;}
  *cnt=m; if(!m) return 0.5; double w=0; int c1[7],c2[7];
  for(int s=0;s<n;s++){ int o=rnd(m); uint64_t used=(1ULL<<h0)|(1ULL<<h1)|(1ULL<<ok[o][0])|(1ULL<<ok[o][1]);
    c1[0]=h0;c1[1]=h1;c2[0]=ok[o][0];c2[1]=ok[o][1];
    for(int j=2;j<7;){int c=rnd(52); if(used>>c&1)continue; used|=1ULL<<c; c1[j]=c2[j]=c; j++;}
    int v1=eval7(c1),v2=eval7(c2); w+= v1>v2?1:(v1==v2?0.5:0); }
  return w/n;
}
int main(int argc,char**argv){
  build();
  if(argc>1&&!strcmp(argv[1],"matrix")){ int n=atoi(argv[2]); // class vs class: E[a][b], W[a][b]
    static double E[169][169],W[169][169];
    for(int a=0;a<169;a++){ for(int b=0;b<169;b++){ double s=0;int tot=0;
        // average over combos of a, weighted by non-conflicting counts
        int per=n/ncomb[a]+1;
        for(int i=0;i<ncomb[a];i++){int c;double e=eqvs(combos[a][i][0],combos[a][i][1],b,per,&c); s+=e*c; tot+=c;}
        E[a][b]= tot? s/tot:0.5; W[a][b]=tot; } fprintf(stderr,"%d ",a); }
    fwrite(E,sizeof E,1,stdout); fwrite(W,sizeof W,1,stdout); return 0; }
  if(argc>1&&!strcmp(argv[1],"hand")){ int h0=atoi(argv[2]),h1=atoi(argv[3]),n=atoi(argv[4]); if(argc>5) rs^=atoll(argv[5])*2654435761ULL;
    for(int k=0;k<169;k++){int c;double e=eqvs(h0,h1,k,n,&c); printf("%.5f %d\n",e,c);} return 0; }
  if(argc>1&&!strcmp(argv[1],"dump")){ int n=atoi(argv[2]); for(int i=0;i<n;i++){int c[9];uint64_t u=0;for(int j=0;j<9;){int x=rnd(52);if(u>>x&1)continue;u|=1ULL<<x;c[j++]=x;}
      int a[7]={c[0],c[1],c[4],c[5],c[6],c[7],c[8]},b[7]={c[2],c[3],c[4],c[5],c[6],c[7],c[8]}; int va=eval7(a),vb=eval7(b);
      for(int j=0;j<9;j++)printf("%d ",c[j]); printf("%d\n",va>vb?1:va<vb?-1:0);} return 0;}
  if(argc>1&&!strcmp(argv[1],"test")){ // sanity: known equities
    int AA[2]={48,49},KK[2]={44,45}; int c; printf("AsAh vs KK class: %.4f (expect ~0.82)\n",eqvs(51,50,12*13+11-0,1,&c)); return 0; }
  return 1;
}
