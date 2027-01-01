#!/bin/sh
# From the repository root: tests/native43/language.sh [path/to/goodboy]
set -eu
compiler=${1:-build/goodboy}
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-language.XXXXXXXX")
trap 'rm -rf "$tmp"' 0
trap 'exit 1' HUP INT TERM
source_file=$tmp/positive.boy

# Each row is an independent batch definition. One program keeps the test
# inexpensive and also exercises slot interning across unrelated watches.
count=0
names=
while IFS= read -r expr; do
    count=$((count+1))
    names="$names f$count"
    printf 'fn f%d(xs: [u32]) -> u32 { return %s; }\n' "$count" "$expr"
done > "$source_file" <<'EXPRS'
sum x in xs { x }
sum x in xs { x * (sum y in before x { (x - y) * (y + x) }) }
sum x in xs { x ^ (product y in before x { y }) }
sum x in xs { x ^ (maximum y in before x { y }) }
(sum x in xs { x }) + (parity x in xs { x }) + (maximum x in xs { x }) + (product x in xs { x })
maximum x in xs { (sum y in before x { x * y }) | x }
product x in xs { x + (parity y in before x { y + (product z in before y { z }) }) }
sum x in xs { x * (sum y in before x { y + (sum z in before y { z * (x + y) }) }) }
sum x in xs { x ^ (sum y in before x { (x ^ 7u) * ((y & 31u) | (maximum z in before y { z })) }) }
maximum sum in xs { sum + (product product in before sum { product }) }
parity x in xs { (sum y in before x { y * x }) * (sum y in before x { y + x }) + (sum y in before x { y * x }) }
sum x in xs { (sum y in before x { x * (maximum z in before y { z * 3u }) }) * x }
sum x in xs { (sum y in before x { (x + 1u) * (x - 2u) * y - y * (x + 1u) }) }
maximum x in xs { 0u - (parity y in before x { y }) }
sum x in xs { 0u * (sum y in before x { y * x }) }
product x in xs { 0u + (sum y in before x { x ^ 1u }) }
sum x in xs { (sum y in before x { (x ^ 2u) - (y & 7u) }) }
EXPRS

cat >> "$source_file" <<'BOY'
fn triples(xs: [u32]) -> u32 {
    var t = 0u;
    each i in len(xs) {
        each j in i {
            each k in j { t = t + xs[k] * (xs[i] + xs[j]); }
        }
    }
    return t;
}
fn multiply(xs: [u32]) -> u32 {
    var t = 1u;
    each i in len(xs) { t = t * (3u + xs[i]); }
    return t;
}
fn exclusive(xs: [u32]) -> u32 {
    var t = 0u;
    each i in len(xs) { t = t ^ (xs[i] * 19u + 7u); }
    return t;
}
fn main() {
    // Independent checks for shadowing, RHS evaluation and strict prefixes.
    watch h = f1 with undo;
    append h, 5u;
    let saved = h;
    {
        watch h = f1;
        append h, 8u;
        if h != 8u { panic("inner binding"); }
    }
    append h, h;
    if h != 10u { panic("append read the wrong value"); }
    undo h;
    if h != saved { panic("outer binding"); }
    append h, 4294967295u;
    if h != 4u { panic("u32 wrap"); }

    let data = new u32[3u];
    data[0u] = 2u; data[1u] = 3u; data[2u] = 5u;
    watch captured = triples with undo;
    each i in len(data) { append captured, data[i]; }
    if triples(data) != 16u || captured != 16u { panic("three distinct positions"); }
    undo captured;
    if captured != 0u { panic("strict prefix"); }
    append captured, 11u;
    if captured != 28u { panic("new branch"); }
    each trial in 3u {
BOY

# Cross the initial log allocation, backtrack two levels, and continue on a
# different branch. Recheck the snapshot after subsequent dependency updates.
for name in $names triples multiply exclusive; do
    cat >> "$source_file" <<BOY
        {
            watch h = $name with undo;
            let empty = h;
            undo h;
            if h != empty { panic("empty undo $name"); }
            each i in 12u {
                let scratch = new u32[19u];
                scratch[0u] = ((4294967295u - i) * 557u + trial) ^ h;
                append h, scratch[0u];
                let saved = h;
                print(show(h));
                append h, 0u;
                append h, 4294967295u;
                print(show(h));
                undo h;
                print(show(h));
                undo h;
                if h != saved { panic("restore $name"); }
            }
            each i in 12u { undo h; print(show(h)); }
            undo h;
            if h != empty { panic("restore empty $name"); }
        }
BOY
done
printf '    }\n}\n' >> "$source_file"
count=$((count+3))
"$compiler" check "$source_file"
"$compiler" build "$tmp/batch" --history=batch "$source_file"
"$tmp/batch" > "$tmp/reference"
expected=$((count*3*12*4))
test "$(wc -l < "$tmp/reference")" -eq "$expected"
for mode in build release; do
    "$compiler" "$mode" "$tmp/app" "$source_file"
    "$tmp/app" > "$tmp/observed"
    cmp "$tmp/reference" "$tmp/observed"
done

# Rejections must be ordinary compiler failures, independent of wording.
rejected=0
reject_program() {
    tag=$1
    shift
    printf '%s\n' "$@" > "$tmp/reject.boy"
    if "$compiler" check "$tmp/reject.boy" > "$tmp/diag" 2>&1; then
        printf 'unexpected acceptance of %s\n' "$tag" >&2
        exit 1
    else
        status=$?
        if [ "$status" -ne 1 ]; then
            cat "$tmp/diag" >&2
            printf '%s failed with status %s\n' "$tag" "$status" >&2
            exit 1
        fi
    fi
    rejected=$((rejected+1))
}

batch='fn f(xs: [u32]) -> u32 { return sum x in xs { x }; }'
watch='fn main() { watch h = f with undo; append h, 1u; }'
reject_statement() {
    reject_program "$1" "$batch" "fn main() { $2 }"
}
reject_statement unauthorized 'watch h = f; undo h;'
reject_statement assignment 'watch h = f; h = 1u;'
reject_statement shadow 'watch h = f; { let h = 0u; append h, 1u; }'
reject_statement block '{ watch h = f; } append h, 3u;'
reject_statement copy 'watch h = f; let v = h; append v, 1u;'
reject_statement producer 'watch h = f; rank k, p by i in 3u { append h, i; yield i; }'
reject_statement type 'watch h = f; append h, false;'
reject_expression() {
    reject_program "$1" "fn f(xs: [u32]) -> u32 { return $2; }" "$watch"
}
reject_expression skipped 'sum x in xs { sum y in before x { sum z in before x { z } } }'
reject_expression reused 'sum x in xs { sum x in before x { x } }'
reject_expression undefined 'sum x in xs { x + y }'
reject_expression escaped 'sum x in xs { x } + x'

# Check that the original function alone is well typed. Its watch cannot
# currently be justified by the available proof rules.
reject_watch() {
    printf '%s\n' "$2" 'fn main() {}' > "$tmp/control.boy"
    "$compiler" check "$tmp/control.boy"
    reject_program "$1" "$2" "$watch"
}
reject_watch mixed_xor 'fn f(xs: [u32]) -> u32 { return sum x in xs { sum y in before x { x ^ y } }; }'
reject_watch mixed_product 'fn f(xs: [u32]) -> u32 { return sum x in xs { sum y in before x { product z in before y { z * x } } }; }'
reject_watch precedence 'fn f(xs: [u32]) -> u32 { var t = 0u; each i in len(xs) { t = t + xs[i] ^ 2u; } return t; }'
reject_watch replaced_len 'fn f(xs: [u32]) -> u32 { var t = 0u; each i in len(xs) { t = t + xs[i]; } return t; }
fn len(xs: [u32]) -> u32 { return 0u; }'
reject_watch wrong_bound 'fn f(xs: [u32]) -> u32 { var t = 0u; each i in len(xs) { each j in i { each k in i { t = t + xs[k]; } } } return t; }'
reject_watch mutation 'fn f(xs: [u32]) -> u32 { var t = 0u; each i in len(xs) { xs[i] = 3u; t = t + xs[i]; } return t; }'
reject_watch side_effect 'fn f(xs: [u32]) -> u32 { var t = 0u; each i in len(xs) { t = t + xs[i]; } print("side effect"); return t; }'
printf '%s functions, %s observations per build, %s rejected controls passed\n' "$count" "$expected" "$rejected"
