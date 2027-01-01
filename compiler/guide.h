static double guide(char o,const int64_t*x,const int64_t*y){
 int s=0;
 for(int i=0;i<12;i++){
  int64_t a=x[i],b=y[i];
  if(o=='m'?a>b:o=='n'?a<b:o=='*'?(a?a!=-1&&b%a:b!=0):0)return -1;
  s+=a==b;
 }
 return s;
}
