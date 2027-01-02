# Narrow hook on a private copy of the trusted library only. Never transform
# the author's code. Abort on drift. All zeroes preserve the original IDs.
$0=="    p:Problem, count:[ap_Count], names:[str]," {
    print "    original:[u32],"; fields++
}
$0=="    let c=ap_Context(p,new ap_Count[1u],new str[p.actions]," {
    print "    let c=ap_Context(new u32[p.actions],p,new ap_Count[1u],new str[p.actions],"
    ctor++; next
}
$0=="            let r=step(c.states[j],a);" {
    print "            let r=step(c.states[j],ap_real(c,a));"
    dispatch++; next
}
{print}
END {if(fields!=1 || ctor!=1 || dispatch!=1) { print "Goodboy action adapter mismatch" > "/dev/stderr"; exit 1 }}
