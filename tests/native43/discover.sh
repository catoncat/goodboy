#!/bin/sh
# Run one black-box trial. A refusal, an incorrect predictor and a broken
# experiment are three distinct outcomes. Only the requested outcome passes.
set -eu
umask 077
export LC_ALL=C
if [ "$#" -lt 8 ] || [ "$#" -gt 9 ]; then
    echo "usage: $0 NEWDIR KIT ORACLE KIND TRAIN_SEED BLIND_SEED MODE GAP [pass|refuse|mismatch|either]" >&2
    exit 2
fi
dest=$1 kit=$2 oracle=$3 kind=$4 train=$5 blind=$6 mode=$7 gap=$8 expect=${9:-pass}
case "$expect" in pass|refuse|mismatch|either) ;; *) echo "invalid expectation: $expect" >&2; exit 2;; esac
mkdir "$dest"
dest=$(cd "$dest" && pwd -P)
kit=$(cd "$kit" && pwd -P)
export TMPDIR="$dest"
unset GOODBOY_OBSERVATIONS GOODBOY_PROBE_GAP
if [ "$mode" != default ]; then export GOODBOY_OBSERVATIONS="$mode"; fi
if [ "$gap" != default ]; then export GOODBOY_PROBE_GAP="$gap"; fi
printf '%s\n' "$kind $train $blind $mode $gap $expect" >"$dest/parameters"

outcome() {
    printf '%s\n' "$1" >"$dest/status"
    printf '%s %s\n' "${dest##*/}" "$1"
    if [ "$1" != "$expect" ] && [ "$expect" != either ]; then
        echo "$dest: expected $expect, got $1" >&2
        exit 1
    fi
}
cc="$kit/build/goodboy-cc"
if "$kit/channel" train "$cc" "$oracle" "$kind" "$train" "$dest" 2>"$dest/trace"; then
    :
else
    status=$?
    if [ "$status" -eq 2 ] && grep -q '^discovery: no ' "$dest/trace" &&
        grep -qx 'channel: compiler 0 exited with status 2' "$dest/trace"; then
        outcome refuse
        exit 0
    fi
    cat "$dest/trace" >&2
    exit "$status"
fi
"$kit/build/goodboy" release "$dest/program" "$dest/program.boy"
status=0
"$kit/channel" blind "$cc" "$oracle" "$kind" "$blind" "$dest" \
    >"$dest/result" 2>"$dest/blind-err" || status=$?
if [ "$status" -gt 1 ] || [ ! -s "$dest/blind.csv" ]; then
    cat "$dest/blind-err" >&2
    exit 1
fi
# Check every group in stream order, including initialization. The channel
# verifies exact rational equality before joining the private count column.
awk -F, '
NR==1 { if ($1!="token" || $12!="ok") exit 1; next }
{
    j=(NR-2)%65
    if (NF!=12 || $2!=j || $12 !~ /^[01]$/) exit 1
    if (j==0) {
        token=$1
        if (seen[token]++ || $3!="") exit 1
        initial+=$12
    } else {
        if ($1!=token || $3 !~ /^-?[0-9]+$/) exit 1
        correct+=$12
    }
}
END {
    if (NR!=2081 || initial!=32) exit 1
    print "initial", initial, "correct", correct+0, "incorrect", 2048-correct
}' "$dest/blind.csv" >"$dest/counts"
cat "$dest/counts"
read -r _ _ _ _ _ wrong <"$dest/counts"
if [ "$status" -eq 0 ] && [ "$wrong" -eq 0 ]; then
    outcome pass
elif [ "$status" -eq 1 ] && [ "$wrong" -gt 0 ] &&
    grep -qx "channel: $wrong incorrect readings" "$dest/blind-err"; then
    outcome mismatch
else
    cat "$dest/blind-err" >&2
    exit 1
fi
