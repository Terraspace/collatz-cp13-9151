// CP13-XA3 numerical and integer witness generator. No proof authority.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
#include <omp.h>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#endif
using U=uint64_t; using I=int64_t;
constexpr I Q=1000000000;
U pow3(int k){U r=1;while(k--)r*=3;return r;}
void require(bool b,const char* s){if(!b)throw std::runtime_error(s);}
// Bound each stream operation well below the Windows CRT signed-size limit.
constexpr U IO_CHUNK=16ULL*1024*1024;
void write_chunks(std::ofstream& f,const char* v,U bytes,const std::string& name){
 U done=0;while(done<bytes){U count=std::min(IO_CHUNK,bytes-done);f.write(v+done,std::streamsize(count));require(bool(f),"Chunk write failed");done+=count;if(bytes>=512ULL*1024*1024&&(done%(256ULL*1024*1024)==0||done==bytes))std::cerr<<"  writing "<<name<<": "<<done/1048576<<" / "<<bytes/1048576<<" MiB\n";}
}
template<class T> void read_raw(const std::string& p,T* v,U n){std::ifstream f(p,std::ios::binary|std::ios::ate);require(bool(f)&&f.tellg()==std::streamoff(n*sizeof(T)),"Bad raw input length");f.seekg(0);U bytes=n*sizeof(T);char* dst=reinterpret_cast<char*>(v);for(U done=0;done<bytes;){U count=std::min(IO_CHUNK,bytes-done);f.read(dst+done,std::streamsize(count));require(bool(f),"Raw read failed");done+=count;}}
void replace_file(const char* src,const char* dst){
#ifdef _WIN32
 require(MoveFileExA(src,dst,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0,"Checkpoint rename failed");
#else
 require(std::rename(src,dst)==0,"Checkpoint rename failed");
#endif
}
template<class T> void write_raw(const std::string& p,const T* v,U n){std::string tmp=p+".tmp";{std::ofstream f(tmp,std::ios::binary|std::ios::trunc);require(bool(f),"Output open failed");write_chunks(f,reinterpret_cast<const char*>(v),n*sizeof(T),p);f.flush();require(bool(f),"Output write failed");f.close();require(bool(f),"Output close failed");}std::cerr<<"  finalising "<<p<<"\n";replace_file(tmp.c_str(),p.c_str());}
// Write NumPy's standard little-endian int64 NPY 1.0 format directly.
// This avoids a second disk copy and simultaneous mappings in Python.
void write_npy(const std::string& p,const I* v,U n){
 std::string h="{'descr': '<i8', 'fortran_order': False, 'shape': ("+std::to_string(n)+",), }";
 h.append((64-(10+h.size()+1)%64)%64,' ');h+='\n';require(h.size()<65536,"NPY header too large");
 std::string tmp=p+".tmp";{std::ofstream f(tmp,std::ios::binary|std::ios::trunc);require(bool(f),"NPY open failed");
 const unsigned char prefix[]={0x93,'N','U','M','P','Y',1,0,static_cast<unsigned char>(h.size()&255),static_cast<unsigned char>((h.size()>>8)&255)};
 f.write(reinterpret_cast<const char*>(prefix),10);f.write(h.data(),std::streamsize(h.size()));write_chunks(f,reinterpret_cast<const char*>(v),n*sizeof(I),p);f.flush();require(bool(f),"NPY write failed");f.close();require(bool(f),"NPY close failed");}std::cerr<<"  finalising "<<p<<"\n";replace_file(tmp.c_str(),p.c_str());
}
// All hot loops use static contiguous output ranges. Affine gather index advances
// by an add and conditional subtraction, no index arrays and no per-row division.
template<class F> void ranges(U n,F fn){
#pragma omp parallel
 {U t=omp_get_thread_num(),nt=omp_get_num_threads();fn(n*t/nt,n*(t+1)/nt);}
}
// P(i)=4i+2 mod R is one cycle on R=3^m: by LTE,
// v3(P^t(0))=v3(t) for t>0 before reduction. P^t(0) computed mod 3R.
// A 32-step lookahead seed at each block end plus backward recurrence
// avoids the extra full vector and all 5/32 global gather passes.
U jump(U t,U R){U mod=3*R,a=4,b=1;while(t){if(t&1)b=U((__uint128_t)b*a%mod);a=U((__uint128_t)a*a%mod);t>>=1;}return (2*((b-1)/3))%R;}
U forward(U i,U R){U n=4*i+2; if(n>=2*R)n-=2*R;if(n>=R)n-=R;return n;}
U backward(U i,U R){U n=i+R-2;U j=(n+((0-n*(R&3))&3)*R)>>2;return j>=R?j-R:j;}
U smallmod(U n,U m){if(n>=2*m)n-=2*m;if(n>=m)n-=m;return n;}
template<class T,class F,class Step,class Store> void cycle_visit(U R,T init,F f,Step step,Store store){
 constexpr U block=4096;U blocks=(R+block-1)/block;
 #pragma omp parallel for schedule(static)
 for(I bi=0;bi<I(blocks);++bi){U start=U(bi)*block,end=std::min(R,start+block),i=jump(end,R);T terms[32];U j=i;for(int k=0;k<32;++k){terms[k]=f(j);j=forward(j,R);}T v=init;for(int k=31;k>=0;--k)v=step(terms[k],v);for(U t=end;t>start;--t){i=backward(i,R);v=step(f(i),v);store(i,v);}}
}
template<class T,class F,class Step> void cycle_fill(U R,T* output,T init,F f,Step step){cycle_visit(R,init,f,step,[&](U i,T v){output[i]=v;});}
// Each block owns disjoint residues modulo L. Follow all three lifts together.
// Reduction is race-free: P permutes the base cycle and its three-element fibres.
template<class F,class Step> void reduced_fill(U R,double* output,F f,Step step){
 U L=R/3;constexpr U block=4096;U blocks=(L+block-1)/block;
 #pragma omp parallel for schedule(static)
 for(I bi=0;bi<I(blocks);++bi){U start=U(bi)*block,end=std::min(L,start+block),base=jump(end,L);U idx[3];double v[3];
 for(int a=0;a<3;++a){idx[a]=base+U(a)*L;U j=idx[a];double terms[32];for(int k=0;k<32;++k){terms[k]=f(j);j=forward(j,R);}v[a]=0;for(int k=31;k>=0;--k)v[a]=step(terms[k],v[a]);}
 for(U t=end;t>start;--t){base=backward(base,L);for(int a=0;a<3;++a){idx[a]=backward(idx[a],R);v[a]=step(f(idx[a]),v[a]);}output[base]=std::min({v[0],v[1],v[2]});}}
}
// Three passes over the full cycle produce three contiguous lift slabs.
// Each uses identical seeds and recurrence to the dense candidate generator.
template<class F,class Step> void write_stream_candidate(U R,I init,F f,Step step){
 U L=R/3;std::unique_ptr<I[]> slab(new I[L]);std::string h="{'descr': '<i8', 'fortran_order': False, 'shape': ("+std::to_string(R)+",), }";h.append((64-(10+h.size()+1)%64)%64,' ');h+='\n';
 std::ofstream out("c.npy.tmp",std::ios::binary|std::ios::trunc);require(bool(out),"NPY open failed");const unsigned char prefix[]={0x93,'N','U','M','P','Y',1,0,static_cast<unsigned char>(h.size()&255),static_cast<unsigned char>((h.size()>>8)&255)};out.write(reinterpret_cast<const char*>(prefix),10);out.write(h.data(),std::streamsize(h.size()));
 for(U t=0;t<3;++t){U lo=t*L,hi=lo+L;cycle_visit(R,init,f,step,[&](U i,I v){if(i>=lo&&i<hi)slab[i-lo]=v;});std::cerr<<"  candidate slab "<<t+1<<"/3 reconstructed\n";write_chunks(out,reinterpret_cast<const char*>(slab.get()),L*sizeof(I),"c.npy slab");}
 out.flush();require(bool(out),"NPY flush failed");out.close();require(bool(out),"NPY close failed");replace_file("c.npy.tmp","c.npy");
}
struct Op{U R,L;double a,b,h;Op(int k,I A,I B,I H):R(pow3(k-1)),L(R/3),a(double(A)/Q),b(double(B)/Q),h(double(H)/Q){}
 void full(const double* d,double* x,double* y){
 ranges(L,[&](U s,U e){U j2=4*s%L,j8=(2*s+1)%L;for(U j=s;j<e;++j){x[3*j]=b*d[j2];x[3*j+1]=0;x[3*j+2]=h*d[j8];j2+=4;while(j2>=L)j2-=L;j8+=2;if(j8>=L)j8-=L;}});
 double power=a;U m=4%R,off=2%R;
 for(int pass=0;pass<5;++pass){ranges(R,[&](U s,U e){U p=(m*s+off)%R;for(U i=s;i<e;++i){y[i]=x[i]+power*x[p];p+=m;if(p>=R)p-=R;}});std::swap(x,y);power*=power;off=U(((__uint128_t)m*off+off)%R);m=U((__uint128_t)m*m%R);}
 // Five passes: final vector is in the original y allocation.
 }
};
int main(int argc,char** argv){try{
 require(sizeof(double)==8&&sizeof(I)==8,"Unsupported numeric representation");uint16_t endian=1;require(*reinterpret_cast<unsigned char*>(&endian)==1,"Little-endian host required");
 if(argc==2&&std::string(argv[1])=="selftest"){
 U state=0x123456789abcdef0ULL;for(int k=3;k<=21;++k){U R=pow3(k-1);require(jump(R,R)==0&&jump(R/3,R)!=0,"Cycle order failure");for(int j=0;j<10000;++j){state^=state<<13;state^=state>>7;state^=state<<17;U i=state%R;require(backward(forward(i,R),R)==i&&forward(backward(i,R),R)==i,"Inverse permutation failure");require(jump(i+1,R)==forward(jump(i,R),R),"Jump recurrence failure");}}std::cout<<"{\"status\":\"PASS\",\"sampled_levels\":19,\"samples_per_level\":10000}\n";return 0;}
 require(argc>=8,"Usage: iterate/candidate level A B H ...");std::string mode=argv[1];int k=std::stoi(argv[2]);require(k>=3&&k<=21,"Unsupported level");I A=std::stoll(argv[3]),B=std::stoll(argv[4]),H=std::stoll(argv[5]);require(A>0&&A<Q&&B>0&&B<=2*Q&&H>0&&H<=2*Q,"Bad coefficients");Op op(k,A,B,H);U R=op.R,L=op.L;
 if(mode=="iterate"){
 require(argc==13,"iterate level A B H iterations seconds margin threads checkpoint_every warmfile kernel");bool stream=std::string(argv[12])=="stream",cycle=stream||std::string(argv[12])=="cycle";require(cycle||std::string(argv[12])=="jacobi","Bad kernel");int iterations=std::stoi(argv[6]),threads=std::stoi(argv[9]),every=std::stoi(argv[10]);double seconds=std::stod(argv[7]),margin=std::stod(argv[8]);require(iterations>0&&threads>0&&every>0&&std::isfinite(seconds)&&seconds>=0&&margin>0&&margin<.01,"Bad iterate arguments");omp_set_dynamic(0);omp_set_num_threads(threads);
 std::unique_ptr<double[]> x(cycle?nullptr:new double[R]),y(new double[stream?L:R]),d(new double[L]);
 if(std::string(argv[11])!="-")read_raw(argv[11],d.get(),L);else ranges(L,[&](U s,U e){std::fill(d.get()+s,d.get()+e,1.);});
 double dm=std::numeric_limits<double>::infinity(),dp=0;int invalid=0;
#pragma omp parallel for reduction(min:dm) reduction(max:dp) reduction(|:invalid) schedule(static)
 for(I j=0;j<I(L);++j){double w=d[j];if(!std::isfinite(w)||w<=0)invalid=1;dm=std::min(dm,w);dp=std::max(dp,w);}require(!invalid,"Invalid warm weights");
#pragma omp parallel for schedule(static)
 for(I j=0;j<I(L);++j)d[j]/=dp;
 auto start=std::chrono::steady_clock::now();auto elapsed=[&](){return std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();};std::vector<std::vector<double>> hist;double lo=0,hi=0,minw=0;std::string why="iteration_limit";int it=0;
 for(int iter=1;iter<=iterations;++iter){it=iter;if(cycle){auto f=[&](U i)->double{U j=i/3;switch(i%3){case 0:return op.b*d[smallmod(4*j,L)];case 2:return op.h*d[smallmod(2*j+1,L)];default:return 0.;}};if(stream)reduced_fill(R,y.get(),f,[&](double f0,double prev){return f0+op.a*prev;});else cycle_fill(R,y.get(),0.,f,[&](double f0,double prev){return f0+op.a*prev;});}else op.full(d.get(),x.get(),y.get());lo=dm=std::numeric_limits<double>::infinity();hi=dp=0;double vmax=0;invalid=0;
#pragma omp parallel for reduction(min:lo,dm) reduction(max:hi,dp,vmax) reduction(|:invalid) schedule(static)
 for(I j=0;j<I(L);++j){double w=(stream?y[j]:std::min({y[j],y[j+L],y[j+2*L]}));vmax=std::max(vmax,w);double ratio=w/d[j];if(!std::isfinite(w)||w<=0||!std::isfinite(ratio))invalid=1;lo=std::min(lo,ratio);hi=std::max(hi,ratio);dm=std::min(dm,d[j]);dp=std::max(dp,d[j]);}
 require(!invalid,"Nonpositive/nonfinite numerical iteration");minw=dm/dp;
 if(it==1||it%10==0){hist.push_back({double(it),lo,hi});std::cerr<<"  native iteration "<<it<<" ratios "<<std::setprecision(10)<<lo<<" .. "<<hi<<" ("<<elapsed()<<" s)\n";}
 double tail=std::pow(op.a,32)/(1-op.a)*std::max(op.b,op.h)*dp/dm;
 if(lo>1+margin){why="numerical_lower_signal";break;}if(hi+tail<1-margin){why="numerical_upper_signal";break;}if(seconds&&elapsed()>=seconds){why="time_limit";break;}if(it==iterations)break;
 #pragma omp parallel for schedule(static)
 for(I j=0;j<I(L);++j)d[j]=(stream?y[j]:std::min({y[j],y[j+L],y[j+2*L]}))/vmax;
 if(it%every==0)write_raw("checkpoint.bin",d.get(),L);
 }
 write_raw("checkpoint.bin",d.get(),L);hist.push_back({double(it),lo,hi});std::cout<<std::setprecision(17)<<"{\"iterations\":"<<it<<",\"ratio_min\":"<<lo<<",\"ratio_max\":"<<hi<<",\"min_normalized_weight\":"<<minw<<",\"stop\":\""<<why<<"\",\"elapsed_seconds\":"<<elapsed()<<",\"history\":[";size_t first=hist.size()>40?hist.size()-40:0;for(size_t j=first;j<hist.size();++j){if(j>first)std::cout<<",";std::cout<<"["<<hist[j][0]<<","<<hist[j][1]<<","<<hist[j][2]<<"]";}std::cout<<"]}\n";
 }else if(mode=="candidate"){
 require(argc==10,"candidate level A B H lower/upper scale threads kernel");bool stream=std::string(argv[9])=="stream",cycle=stream||std::string(argv[9])=="cycle";require(cycle||std::string(argv[9])=="jacobi","Bad kernel");std::string kind=argv[6];require(kind=="lower"||kind=="upper","Bad witness kind");bool upper=kind=="upper";I scale=std::stoll(argv[7]);int threads=std::stoi(argv[8]);require(scale>0&&scale<=2*Q&&threads>0,"Bad candidate args");omp_set_dynamic(0);omp_set_num_threads(threads);
 std::unique_ptr<I[]> w(new I[L]);{std::unique_ptr<double[]> d(new double[L]);read_raw("checkpoint.bin",d.get(),L);double mx=0;int invalid=0;
#pragma omp parallel for reduction(max:mx) reduction(|:invalid) schedule(static)
 for(I j=0;j<I(L);++j){if(!std::isfinite(d[j])||d[j]<=0)invalid=1;mx=std::max(mx,d[j]);}require(!invalid,"Invalid numerical weights");
#pragma omp parallel for schedule(static)
 for(I j=0;j<I(L);++j)w[j]=std::max<I>(1,I(std::floor(d[j]/mx*scale)));}
 I maxw=0;
#pragma omp parallel for reduction(max:maxw) schedule(static)
 for(I j=0;j<I(L);++j)maxw=std::max(maxw,w[j]);
 I maxf=std::max(B,H)*maxw;I bound=maxf/(Q-A)+(maxf%(Q-A)!=0)+2;I lim=std::numeric_limits<I>::max();require(bound<=lim/Q&&maxf<=lim-Q&&bound<=(lim-maxf-Q)/A,"Integer reconstruction overflow bound");
 std::unique_ptr<I[]> x(stream?nullptr:new I[R]),y(cycle?nullptr:new I[R]);I offset=upper?Q-1:0;
 if(cycle){auto f=[&](U i)->I{U j=i/3;switch(i%3){case 0:return B*w[smallmod(4*j,L)];case 2:return H*w[smallmod(2*j+1,L)];default:return 0;}};if(stream)write_stream_candidate(R,upper?bound:I(0),f,[&](I f0,I prev){return (A*prev+f0+offset)/Q;});else cycle_fill(R,x.get(),upper?bound:I(0),f,[&](I f0,I prev){return (A*prev+f0+offset)/Q;});}
 else {ranges(R,[&](U s,U e){std::fill(x.get()+s,x.get()+e,upper?bound:0);});
 // Same 32 integer Jacobi passes as v1, but no stored f or index vectors.
 for(int it=0;it<32;++it){ranges(L,[&](U s,U e){U p=(12*s+2)%R,j2=4*s%L,j8=(2*s+1)%L;for(U j=s;j<e;++j){y[3*j]=(A*x[p]+B*w[j2]+offset)/Q;p+=4;if(p>=R)p-=R;y[3*j+1]=(A*x[p]+offset)/Q;p+=4;if(p>=R)p-=R;y[3*j+2]=(A*x[p]+H*w[j8]+offset)/Q;p+=4;if(p>=R)p-=R;j2+=4;while(j2>=L)j2-=L;j8+=2;if(j8>=L)j8-=L;}});x.swap(y);}}
 std::cerr<<"  integer reconstruction complete; writing candidate\n";if(!stream)write_npy("c.npy",x.get(),R);if(upper)write_npy("d.npy",w.get(),L);std::cout<<"{}\n";
 }else throw std::runtime_error("Unknown mode");return 0;
 }catch(const std::exception& e){std::cerr<<"Native error: "<<e.what()<<"\n";return 2;}}
