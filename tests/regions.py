"""Exercise iteration lifetimes and compare streaming with retained input."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]

SOURCE = r'''
struct Row { label: str, data: [int] }
struct Box { rows: [Row] }

fn first_nonempty() -> Row {
    while true {
        let s = read_line();
        if eof() { break; }
        if len(s) == 0u { continue; }
        each i in 2u {
            let payload = new int[9300u];
            payload[9299u] = int(len(s));
            if i == 1u { return Row(slice(s, 1u, len(s)), payload); }
        }
    }
    return Row("empty", new int[0u]);
}
fn store(box: Box, i: u32, s: str) {
    let a = new int[1u];
    a[0u] = int(i) + 100;
    box.rows[i] = Row(s, a);
}
fn lifetimes() {
    let saved = first_nonempty();
    let box = Box(new Row[4u]);
    each i in 2u {
        each j in 2u {
            let s = "stored-" + show(i * 2u + j);
            store(box, i * 2u + j, s);
        }
    }
    var escaped = "";
    var retained = new int[0u];
    each i in 3u {
        let label = "label-" + show(i);
        let values = new int[10u];
        values[i] = 42 + int(i);
        if i == 1u {
            escaped = slice(label, 1u, len(label));
            retained = values;
        }
    }
    // Outer storage lives through inner rewinds. Reusing a block must clear
    // the entire array, including the last element of a larger allocation.
    var checks = 0;
    each i in 5u {
        let note = "prefix-" + show(i);
        let live = new int[9000u];
        if live[0u] != 0 || live[8999u] != 0 { print("stale outer"); }
        live[0u] = 11;
        live[8999u] = int(i);
        var j = 0u;
        while j < 10u {
            let n = 9000u + j * 137u;
            let scratch = new int[n];
            if scratch[0u] != 0 || scratch[n - 1u] != 0 { print("stale inner"); }
            scratch[0u] = 99;
            scratch[n - 1u] = 23;
            j = j + 1u;
            if j == 1u { continue; }
            if j == 5u { break; }
            checks = checks + 1;
        }
        if live[0u] != 11 || live[8999u] != int(i) || note != "prefix-" + show(i) {
            print("lost outer");
        }
    }
    print(show(checks));
    print(saved.label + "/" + show(saved.data[9299u]));
    print(escaped + "/" + show(retained[1u]));
    each i in len(box.rows) {
        let row = box.rows[i];
        print(row.label + "/" + show(row.data[0u]));
    }
    let labels = new str[5u];
    fold count by i in 5u times 1u {
        let label = "fold" + show(i);
        labels[i] = label;
        yield len(label);
    }
    let ranked = Box(new Row[5u]);
    rank keys, order by i in 5u {
        store(ranked, i, "rank" + show(i));
        yield 4u - i;
    }
    print(labels[2u] + "/" + show(count) + "/" + ranked.rows[order[0u]].label);
}

// Scalar and void calls can hide allocations from the caller.
fn size() -> int { return int(len(read_line())); }
fn next_size() -> int { return size(); }
fn skip() { let ignored = read_line(); }
fn direct() -> int {
    var total = 0;
    while true {
        let s = read_line();
        if eof() { break; }
        total = total + int(len(s));
    }
    return total;
}
fn through_call() -> int {
    var total = 0;
    while true {
        let n = next_size();
        if eof() { break; }
        total = total + n;
    }
    return total;
}
fn through_void(n: u32) {
    each i in n { skip(); }
    if len(read_line()) != 0u || !eof() { print("wrong line count"); }
}
fn folded(n: u32) -> int {
    fold total by i in n times 1u { yield len(read_line()); }
    return int(total);
}
fn ranked(n: u32) -> int {
    rank sizes, order by i in n { yield len(read_line()); }
    var total = 0;
    each i in n {
        if i > 0u && sizes[order[i - 1u]] > sizes[order[i]] { print("lost order"); }
        total = total + int(sizes[order[i]]);
    }
    return total;
}
// Local aliases can save a string in a box during the current trial.
// Only a number is visible to later trials.
fn isolated(n: u32) -> int {
    var total = 0;
    each i in n {
        let box = Box(new Row[1u]);
        store(box, 0u, read_line());
        let branch = snapshot(box);
        branch.rows[0u].data[0u] = 0;
        if box.rows[0u].data[0u] != 100 { panic("trial leaked"); }
        total = total + int(len(branch.rows[0u].label));
    }
    return total;
}
fn retained_lines(n: u32) -> int {
    let lines = new str[n];
    each i in n { lines[i] = read_line(); }
    var total = 0;
    each i in n { total = total + int(len(lines[i])); }
    return total;
}
fn main() {
    if argc() == 0u { lifetimes(); return; }
    let mode = arg(0u);
    let n = u32(parse(arg(1u)));
    if mode == "direct" { print(show(direct())); }
    if mode == "call" { print(show(through_call())); }
    if mode == "void" { through_void(n); }
    if mode == "fold" { print(show(folded(n))); }
    if mode == "rank" { print(show(ranked(n))); }
    if mode == "isolated" { print(show(isolated(n))); }
    if mode == "retain" { print(show(retained_lines(n))); }
}
'''

EXPECTED = b"""15
ow/3
abel-1/43
stored-0/100
stored-1/101
stored-2/102
stored-3/103
fold2/25/rank4
"""

STREAMS = ("isolated", "direct", "call", "void", "fold", "rank")


def peak_kib(app, mode, widths):
    # wait4 gives one child's high-water mark. RUSAGE_CHILDREN would instead
    # include the compiler and every previous invocation of the binary.
    with tempfile.TemporaryFile() as data, tempfile.TemporaryFile() as output:
        for size in widths:
            data.write(b"x" * size + b"\n")
        data.seek(0)
        with subprocess.Popen([app, mode, str(len(widths))], stdin=data, stdout=output,
                              stderr=output, close_fds=False) as child:
            deadline = time.monotonic() + 20
            while True:
                pid, status, usage = os.wait4(child.pid, os.WNOHANG)
                if pid:
                    child.returncode = os.waitstatus_to_exitcode(status)
                    break
                if time.monotonic() > deadline:
                    child.kill()
                    raise SystemExit(f"{mode} stream timed out")
                time.sleep(0.01)
            output.seek(0)
            result = output.read(512)
            expected = b"" if mode == "void" else f"{sum(widths)}\n".encode()
            if child.returncode or result != expected:
                raise SystemExit(f"{mode}: expected {expected!r}, got {result!r}")
    return usage.ru_maxrss // (1024 if sys.platform == "darwin" else 1)


def memory(app):
    if sys.platform not in ("darwin", "linux") or not hasattr(os, "wait4"):
        print("per-process peak RSS unavailable on this platform")
        return
    small = [4095] * 2048
    growing = [65537 + i * 16 for i in range(126)]
    baseline = peak_kib(app, "direct", [4095])
    retain = peak_kib(app, "retain", small)
    streams = {mode: peak_kib(app, mode, small) for mode in STREAMS}
    streams["growing"] = peak_kib(app, "direct", growing)
    print(f"peak KiB: baseline={baseline} retained={retain} " +
          " ".join(f"{name}={rss}" for name, rss in streams.items()))
    # A high inherited RSS can hide the entire 8 MiB signal on some systems.
    # Only compare when keeping the input live actually changes this metric.
    if retain - baseline >= 4096:
        for mode, rss in streams.items():
            if rss - baseline >= (retain - baseline) * 3 // 4:
                raise SystemExit(f"{mode} keeps nearly as much memory as all retained lines")
    else:
        print("retained input did not separate from baseline, RSS comparison skipped")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path, nargs="?", default=ROOT / "build/goodboy")
    compiler = parser.parse_args().compiler.resolve()
    with tempfile.TemporaryDirectory(prefix="goodboy-regions-") as tmp:
        source, app = Path(tmp) / "regions.boy", Path(tmp) / "app"
        source.write_text(SOURCE)
        emitted = subprocess.check_output([compiler, "emit", source], timeout=20)
        if b"rc_mark(" not in emitted or b"rc_rewind(" not in emitted:
            raise SystemExit("compiler emitted no loop-storage reuse")
        for mode in ("build", "release"):
            subprocess.run([compiler, mode, app, source], check=True, timeout=30)
            out = subprocess.check_output([app], input=b"\r\nrow\n", timeout=10)
            if out != EXPECTED:
                raise SystemExit(f"{mode}: expected {EXPECTED!r}, got {out!r}")
            for name in (*STREAMS, "retain"):
                data = b"\r\n" + b"z" * 71000 + b"\n\0x"
                out = subprocess.check_output([app, name, "3"], input=data, timeout=10)
                if out != (b"" if name == "void" else b"71002\n"):
                    raise SystemExit(f"{mode} {name}: wrong line lengths: {out!r}")
        memory(app)
    print("both builds passed nested reuse, zeroing, early returns and escaping values")


if __name__ == "__main__":
    main()
