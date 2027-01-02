#!/bin/sh
set -eu
gb=./build/goodboy
tmp=$(mktemp -d "$PWD/build/shrink.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
export TMPDIR="$tmp"

cat > "$tmp/smoke.boy" <<'EOF'
fn bound(calls: [u32]) -> u32 {
    calls[0u] = calls[0u] + 1u;
    return 4u;
}
fn main() -> int {
    let calls = new u32[1u];
    let saved = new [u32][10u];
    var trials = 0u;
    shrink minimal, found by sample in bound(calls) {
        // Encode indices as digits 1..4. Dropping 1 works only after dropping 4.
        var code = 0u;
        each i in len(sample) { code = code * 10u + sample[i] + 1u; }
        print(show(code));
        saved[trials] = sample;
        if len(sample) > 0u { saved[trials][0u] = 90u + trials; }
        trials = trials + 1u;
        yield code == 1234u || code == 123u || code == 23u;
    }
    if calls[0u] != 1u || trials != 10u || !found { return 1; }
    if len(minimal) != 2u || minimal[0u] != 1u || minimal[1u] != 2u { return 2; }
    each i in trials { if saved[i][0u] != 90u + i { return 3; } }

    trials = 0u;
    shrink miss, hit by a in 4u { trials = trials + 1u; yield len(a) < 4u; }
    if hit || len(miss) != 0u || trials != 1u { return 4; }
    shrink zero, ok by a in 0u { trials = trials + 1u; yield len(a) == 0u; }
    shrink none, no by a in 0u { trials = trials + 1u; yield false; }
    if !ok || no || len(zero) + len(none) != 0u || trials != 3u { return 5; }
    shrink empty, yes by a in 5u { trials = trials + 1u; yield true; }
    if !yes || len(empty) != 0u || trials != 7u { return 6; }

    each outer in 2u {
        trials = 0u;
        var n = 512u;
        shrink ids, present by a in n {
            n = 0u;
            trials = trials + 1u;
            var seen = false;
            each i in len(a) {
                if a[i] != 41u { continue; }
                seen = true;
                break;
            }
            yield seen;
        }
        if !present || len(ids) != 1u || ids[0u] != 41u || trials > 20u { return 7; }
        if outer == 0u { continue; }
        break;
    }
    return 0;
}
EOF
"$gb" build "$tmp/smoke" "$tmp/smoke.boy"
"$tmp/smoke" > "$tmp/trace"
printf '%s\n' 1234 34 12 234 134 124 123 23 3 2 | diff - "$tmp/trace"

reject() {
    printf 'fn main() { %s }\n' "$1" > "$tmp/bad.boy"
    if "$gb" check "$tmp/bad.boy" 2>"$tmp/error" || ! grep -Fq "$2" "$tmp/error"; then
        echo "Expected '$2' for $1" >&2
        cat "$tmp/error" >&2
        exit 1
    fi
}
reject 'shrink m, f by s in 1 { yield true; }' 'expected u32, got int'
reject 'shrink m, f by s in 1u { yield 1u; }' 'expected bool, got u32'
reject 'shrink m, f by s in 1u { }' 'needs a final yield'
reject 'shrink m, f by s in 1u { yield f; }' "unknown variable 'f'"
reject 'shrink m, f by s in 1u { yield true; } let x = s;' "unknown variable 's'"
reject 'each i in 1u { shrink m, f by s in i { if true { break; } yield true; } }' 'outside a loop'
reject 'while false { shrink m, f by s in 1u { { continue; } yield false; } }' 'outside a loop'
reject 'shrink m, f by s in 1u { while true { if true { return; } } yield true; }' 'cannot return'
echo 'shrink smoke passed'

cat > "$tmp/branch.boy" <<'BOY'
struct Cell { edge:[Cell], fuel:[int] }
struct Search { path:[Cell], stock:[int], trail:[[u32]] }
fn once(n:[u32], seed:Search) -> Search {
    n[0u] = n[0u] + 1u;
    return seed;
}
fn branch(seed:Search) -> Search { return seed.snapshot(); }
fn main() -> int {
    let path = new Cell[1u];
    let fuel = new int[1u];
    let trail = new [u32][4096u];
    each i in len(trail) {
        trail[i] = new u32[1u];
        trail[i][0u] = i;
    }
    trail[0u] = trail[4095u];
    path[0u] = Cell(path, fuel);
    let seed = Search(path, fuel, trail);
    let saved = snapshot(seed);
    saved.stock[0u] = 7;
    if fuel[0u] != 0 || seed.stock[0u] != 0 { return 1; }
    if saved.path[0u].edge[0u].fuel[0u] != 7 { return 2; }
    saved.trail[4095u][0u] = 0u;
    if saved.trail[0u][0u] != 0u || trail[0u][0u] != 4095u { return 3; }
    let calls = new u32[1u];
    let copy = snapshot(once(calls,saved));
    copy.path[0u].fuel[0u] = 18;
    if calls[0u]!=1u || saved.stock[0u]!=7 || copy.stock[0u]!=18 { return 4; }
    let empty = new int[0u];
    if len(snapshot(empty)) != 0u { return 5; }
    let a = snapshot(fuel);
    a[0u] = 99;
    if fuel[0u] != 0 { return 6; }
    var prior = seed;
    each i in 5u {
        prior = branch(prior);
        prior.stock[0u] = int(i);
    }
    if prior.path[0u].fuel[0u] != 4 || seed.stock[0u] != 0 { return 7; }
    return 0;
}
BOY
reject 'let b = new Buffer[1u]; let c = snapshot(b);' 'cannot snapshot a resource'
reject 'let a = snapshot();' 'expects 1 arguments'
for mode in build release; do
    "$gb" "$mode" "$tmp/branch" "$tmp/branch.boy"
    "$tmp/branch"
    "$gb" "$mode" "$tmp/ballots" examples/ballots.boy
    "$tmp/ballots"
    "$tmp/ballots" ABC BAC BAC CAB CAB | grep -F '5 ballots reduced to 5'
    "$tmp/ballots" ABC ABC | grep -F 'No counterexample'
done
echo 'snapshot and shrink checks passed'

# Driver dispatch must depend only on the command and the first declaration.
printf '\r\n# heading\r\n' > "$tmp/line.boy"
cat examples/rotations.boy >> "$tmp/line.boy"
"$gb" check "$tmp/line.boy"
printf '\r\n' > "$tmp/series.boy"
cat examples/drift.boy >> "$tmp/series.boy"
"$gb" check "$tmp/series.boy"
for flag in --check --infer --native-build --action-shape; do
    if "$gb" emit "$flag" "$tmp/ignored" "$tmp/smoke.boy" > "$tmp/out" 2>"$tmp/error"; then exit 1; fi
    grep -q 'unknown program option' "$tmp/error"
    test ! -e "$tmp/ignored"
done
here=$PWD
(cd "$tmp"; cp series.boy grow; "$here/build/goodboy" vocabulary grow /dev/null > vocabulary.boy)

# Passing a sample to a helper cannot save it past a trial when every
# surrounding binding is scalar. The helper forces a full deletion pass.
cat > "$tmp/scalar.boy" <<'BOY'
fn full(sample:[u32]) -> bool { return len(sample) == 2048u; }
fn main() {
    shrink m, found by sample in 2048u { yield full(sample); }
    if !found || len(m) != 2048u { panic("lost input"); }
}
BOY
"$gb" emit "$tmp/scalar.boy" > "$tmp/scalar.c"
grep -q 'rc_rewind(' "$tmp/scalar.c"
"$gb" run "$tmp/scalar.boy"
