#!/bin/sh
set -eu
cd "$1"
gb=$2
test ! -e db || exit 2; touch db
for i in 1 2 3 4 5 6 7 8 9 10;do
awk -v id="$i" 'function mag(t){return t<0?-t:t} BEGIN{srand(920+i);for(k=1;k<=128;k++){x=int(rand()*31)-15;y=int(rand()*31)-15;v[1]=x*x-y;v[2]=y*y+x;v[3]=mag(x+y)-x;v[4]=mag(y+x)+y;v[5]=x*x*(y*y);v[6]=(x*x-y)*(y+x);v[7]=mag(x+y)+y*y;v[8]=mag(x+y)+x*x-x;v[9]=mag(x-y)+x*x;v[10]=mag(x*y+x*x-y*y);print x,y,v[id]}}' > data
answer=$("$gb" induce grow db "$i.boy" <data)
read -r first remainder <<END
$answer
END
set -- "$first" "$remainder"
echo "$i $*"
if [ "$1" != '?' ];then
 "$gb" absorb grow db "$1" <data > next && mv next db
 "$gb" check "$i.boy"
fi
done
"$gb" vocabulary grow db >library.boy
cat library.boy
