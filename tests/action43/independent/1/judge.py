"""Black-box judge for the film loop. Only flash answers enter the child."""
from functools import lru_cache
from itertools import product
import signal
import subprocess
import sys

WORLDS = tuple(product(range(6), (1, -1)))
CLEAR = "001011"
MASKED = "001010"


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


# Reconstruct the machine from total button counts, without executing loop.boy.
def frame(world, right, left):
    start, direction = world
    return (start + direction * (right - left)) % 6


def ticks(world, right, left, flashes):
    slow = left if world[1] == 1 else right
    return right + left + slow + flashes


def feasible(strip, limit, allowed):
    """Exhaust public histories. Return only a boolean, never a program."""
    @lru_cache(None)
    def possible(group, right, left, count):
        if any(ticks(w, right, left, count) > limit for w in group):
            return False
        if all(frame(w, right, left) == 1 for w in group):
            return True
        if count < allowed:
            lit = tuple(w for w in group if strip[frame(w, right, left)] == "1")
            # A constant reply costs a tick and changes nothing.
            if 0 < len(lit) < len(group):
                dark = tuple(w for w in group if w not in lit)
                if all(possible(g, right, left, count + 1) for g in (lit, dark)):
                    return True
        return (possible(group, right + 1, left, count) or
                possible(group, right, left + 1, count))

    return possible(WORLDS, 0, 0, 0)


def timeout(signum, context):
    raise TimeoutError("controller stalled")


def play(exe, world, policy, strip=CLEAR):
    right = left = flashes = 0
    history = []
    with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as child:
        try:
            signal.alarm(5)
            while True:
                line = child.stdout.readline()
                require(policy.setdefault(tuple(history), line) == line,
                        ("different decisions for the same public history", history))
                history.append(line)
                here = frame(world, right, left)
                if line == "done\n":
                    require(here == 1, ("wrong stop", world, here, history))
                    require(child.stdout.read() == "" and child.wait() == 0,
                            ("bad termination", world, history))
                    return flashes, ticks(world, right, left, flashes)
                if line == "do jog-right\n":
                    right += 1
                elif line == "do jog-left\n":
                    left += 1
                elif line == "ask flash\n":
                    flashes += 1
                    answer = "glint\n" if strip[here] == "1" else "matte\n"
                    history.append(answer)
                    child.stdin.write(answer)
                    child.stdin.flush()
                else:
                    raise AssertionError(("bad action or EOF", world, history))
                elapsed = ticks(world, right, left, flashes)
                require(elapsed <= 15 and flashes <= 4,
                        ("budget exceeded", world, elapsed, history))
        finally:
            signal.alarm(0)
            if child.poll() is None:
                child.kill()


def main(exe):
    require(feasible(CLEAR, 15, 4), "clear 15 should be feasible")
    require(not feasible(CLEAR, 15, 3), "three flashes should not suffice")
    require(not feasible(CLEAR, 14, 14), "clear 14 should be impossible")
    require(not feasible(MASKED, 15, 15), "masked 15 should be impossible")
    signal.signal(signal.SIGALRM, timeout)
    policy = {}
    results = [play(exe, world, policy) for world in WORLDS]
    require(tuple(map(max, zip(*results))) == (4, 15), results)
    for prefix in ("", "glint\n", "matte\n"):
        for suffix in ("", "unknown\n"):
            p = subprocess.run([exe], input=prefix + suffix, text=True,
                               stdout=subprocess.PIPE, timeout=5)
            require(p.returncode == 2 and p.stdout.endswith("ask flash\n")
                    and p.stdout.count("ask flash\n") == prefix.count("\n") + 1
                    and "done\n" not in p.stdout, (prefix, suffix, p))
    print("clear 15: all 12 aligned, worst 4 flashes and 15 ticks; 6 input errors rejected")


if __name__ == "__main__":
    main(sys.argv[1])
