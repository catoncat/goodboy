static double guide(char o,const int64_t*x,const int64_t*y){
 double s=0;
 for(int i=0;i<12;i++){
  int64_t a=x[i],b=y[i];
  if(o=='m'?a>b:o=='n'?a<b:o=='*'?(a==0?b!=0:a!=-1&&b%a):0)return -1;
  s+=(a==b)*(1+(b!=0))+(o=='*'&&a>1);
 }
 return s;
}
