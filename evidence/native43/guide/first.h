static double guide(char o,const int64_t*x,const int64_t*y){
 double a=0,b=1,s=0;
 for(int i=0;i<12;i++){
  double u=x[i],v=y[i];
  a+=u*v;b+=u*u;
  if(o=='m'||o=='n'){
   if(o=='m'?u>v:u<v)return -1;
   s+=u==v;
  }
 }
 return o=='m'||o=='n'?s:a*a/b;
}
