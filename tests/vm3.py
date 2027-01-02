"""Differential checks for both VM dialects, including unrelated stack programs."""

import argparse
import os
from pathlib import Path
import random
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 32) - 1


def reference(seed, loops, rotate):
    memory = [0] * 256
    total = 0
    for _ in range(loops):
        seed = (1664525 * seed + 1013904223) & MASK
        i = seed >> 13 & 255
        x = memory[i] ^ seed
        memory[i] = ((x << 5 | x >> 27) & MASK) if rotate else x
        total += memory[i]
    return total & MASK


def execute(text, seed, loops):
    # Separate reference implementation with no register cache. Programs below
    # are generated here, never read from arbitrary inputs.
    code = []
    for part in text.split():
        if part.isdigit():
            code[-1][1] = int(part)
        else:
            code.append([part, 0])
    slots, stack, mem = [seed, 0, 0, loops], [], [0] * 256
    pc = 0
    for _ in range(len(code) * (loops + 1)):
        op, arg = code[pc]
        pc += 1
        if op == "halt":
            assert not stack
            return slots[1]
        if op == "get":
            stack.append(slots[arg])
        elif op == "push":
            stack.append(arg)
        elif op == "set":
            slots[arg] = stack.pop()
        elif op == "load":
            stack.append(mem[stack.pop()])
        elif op == "store":
            address = stack.pop()
            mem[address] = stack.pop()
        elif op == "jump":
            if stack.pop():
                pc = arg
        else:
            b, a = stack.pop(), stack.pop()
            if op == "add":
                value = a + b
            elif op == "mul":
                value = a * b
            elif op == "xor":
                value = a ^ b
            elif op == "and":
                value = a & b
            elif op == "shr":
                value = a >> b
            elif op == "rot":
                value = a << (b & 31) | a >> (-b & 31)
            else:
                raise ValueError(op)
            stack.append(value & MASK)
    raise ValueError("unterminated program")


def alternatives(rotate):
    # Forward branches, a live value across a backward jump to a nonzero PC,
    # a memory operation below other live values, and long runs of pushes.
    yield "get 0 jump 4 push 23 set 1 halt"
    yield "get 0 get 3 add get 3 push 4294967295 add set 3 get 3 jump 1 set 1 halt"
    yield "push 9 get 0 push 255 store push 255 load add set 1 halt"
    # Branch targets can split a pair of producers, a memory access or a final
    # write. Values below the branch condition must survive either path.
    yield "push 12 get 0 jump 5 set 2 push 9 push 2 mul set 1 halt"
    yield "push 51 get 0 jump 7 set 2 push 9 push 2 add set 1 halt"
    yield "push 47 push 7 store push 7 get 0 jump 8 set 2 push 9 load set 1 halt"
    yield "push 41 push 5 get 0 jump 6 set 2 push 6 store push 5 load set 1 halt"
    yield "get 0 push 3 push 5 add set 2 set 1 halt"
    yield "get 0 push 3 push 5 add set 0 get 0 xor set 1 halt"
    # Every consumer is reachable both from its preceding producer and via a
    # direct branch whose two live operands differ from the fall-through pair.
    for op in ["mul", "add", "xor", "and", "shr"] + (["rot"] if rotate else []):
        yield f"push 47 push 3 get 0 jump 6 set 2 push 2 {op} set 1 halt"
        yield f"push 47 push 3 get 0 jump 6 set 2 get 0 {op} set 1 halt"
    rng = random.Random(734213)
    for depth in (2, 3, 8, 27):
        words = ["get 0"]
        for _ in range(depth - 1):
            words.append(f"push {rng.getrandbits(32)}")
        for _ in range(depth - 1):
            words.append(rng.choice(["add", "mul", "and", "xor"]))
        words.extend(["push 17", "shr", "set 1", "halt"])
        yield " ".join(words)
    if rotate:
        for amount in (0, 1, 31, 32, 63, MASK):
            yield f"get 0 push {amount} rot set 1 halt"


def cases(folder):
    rng = random.Random(110729)
    rows, programs = [], []
    for rotate, subdir in enumerate(("jobs", "changes")):
        src = (folder / subdir / "vm.boy").read_text()
        name = f"original{rotate}"
        programs.append(src.replace("job vm(", f"job {name}("))
        for loops in (0, 1, 2, 3, 31, 50, 257, 4099, 50000, 71111):
            for seed in (0, MASK, rng.getrandbits(32)):
                rows.append((name, seed, loops, reference(seed, loops, rotate)))
        for j, text in enumerate(alternatives(rotate)):
            name = f"alt{rotate}_{j}"
            body, count = re.subn(r'(let program\s*=\s*)[^;]*;',
                                  lambda match: match[1] + f'"{text}";', src)
            assert count == 1
            programs.append(body.replace("job vm(", f"job {name}("))
            for loops in (1, 3, 49):
                for seed in (0, MASK, rng.getrandbits(32)):
                    rows.append((name, seed, loops, execute(text, seed, loops)))
    rng.shuffle(rows)
    return programs, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fighter", type=Path, default=ROOT / "fighters/goodboy")
    p.add_argument("--compiler", type=Path, default=ROOT / "build/goodboy")
    p.add_argument("--sanitize", action="store_true")
    p.add_argument("--mode", choices=("build", "release"), default="release")
    args = p.parse_args()
    programs, rows = cases(args.fighter)
    with tempfile.TemporaryDirectory(prefix="vm3-check-") as temp:
        d = Path(temp)
        src, app = d / "suite.boy", d / "suite"
        src.write_text("\n".join(programs))
        if args.sanitize:
            mod = d / "suite.c"
            with mod.open("w") as out:
                subprocess.run([args.compiler, "emit", src], stdout=out, check=True)
            subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-O1", "-g",
                            "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                            "-Istdlib", "-Iruntime", mod, "stdlib/core.c", "stdlib/driver.c",
                            "stdlib/plain.c", "stdlib/typed.c", "stdlib/library.c",
                            "stdlib/bind_text.c", "-lm", "-o", app], cwd=ROOT, check=True)
        else:
            subprocess.run([args.compiler, args.mode, app, src], check=True)
        feed = "".join(f"{n} {s} {k}\n" for n, s, k, _ in rows)
        result = subprocess.check_output([app], input=feed, text=True, timeout=20)
        for row, reply in zip(rows, result.splitlines(), strict=True):
            if reply != f"{row[3]:08x}":
                raise ValueError((row, reply))
    print(f"{len(rows)} VM answers matched across {len(programs)} programs, including rot")


if __name__ == "__main__":
    main()
