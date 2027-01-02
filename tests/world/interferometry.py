import subprocess
import sys


def require(actual, expected, label):
    if actual != expected:
        raise SystemExit(f"{label} expected {expected!r} but got {actual!r}")


def check(command, deferred):
    args = command + (["defer"] if deferred else [])
    result = subprocess.run(args, text=True, stdout=subprocess.PIPE, check=True, timeout=30)
    records = iter(result.stdout.splitlines())
    mode = "deferred" if deferred else "race"
    learning = []
    forecasts = []
    history = []
    pending, done, canceled, expired = range(4)
    lost = int(not deferred)

    def read(kind, length):
        line = next(records, "").split()
        require(line[:1], [kind], mode + " record")
        require(len(line), length + 1, mode + " record width")
        return tuple(map(int, line[1:]))

    def tick(epoch, commits, count, answers):
        header = f"tick {epoch} commits {commits} band 9 frames {count}"
        require(next(records, None), header, mode)
        history.append(count)
        errors, changes, size = read("learning", 3)
        require(size, answers, f"{mode} tick {epoch} answered probes")
        if epoch == 1:
            require(errors, 0, mode + " consistent lessons")
        if epoch == 2:
            require(errors > 0, True, mode + " contradictory lesson detected")
        if epoch > 2:
            require((errors, changes, size), learning[-1], mode + " no further lessons")
        learning.append((errors, changes, size))

    def scan(actor, status, reply, conflicts=0, slot=0):
        phase = int(reply is not None)
        expected = (actor, status, phase, conflicts, reply or 0, slot)
        require(read("scan", 6), expected, f"{mode} tick {len(history)} scan {actor}")

    def forecast(actor, allowed):
        observer, status, prediction = read("forecast", 3)
        require((observer, status), (actor, done), mode + " forecast completion")
        require(prediction in allowed, True, f"{mode} forecast {actor} got {prediction} outside {allowed}")
        forecasts.append(prediction)
        return prediction

    tick(1, 5, 0, 2)
    require(read("retune", 1), (done,), mode + " retune")
    if not deferred:
        scan(6, pending, None, conflicts=1)
    scan(7, pending, 2)
    scan(8, pending, 0)
    scan(10, pending, 2)
    forecast(9, {0})

    tick(2, 4, 0, 4)
    scan(6, pending, 2, conflicts=lost)
    scan(7, pending, 2)
    scan(8, canceled, 0)
    scan(9, pending, 1)
    scan(10, expired, 2)
    forecast(7, {2})

    tick(3, 4, 1, 4)
    scan(6, done, 2, conflicts=lost, slot=1)
    scan(7, pending, 2, conflicts=1)
    scan(9, canceled, 1)
    disputed = forecast(5, {0, 1, 2})
    forecast(8, {disputed})

    tick(4, 1, 2, 4)
    scan(7, done, 2, conflicts=1, slot=2)
    require(read("history", 4), tuple(history), mode + " revision history")
    require(list(records), [], mode + " extra output")
    return learning, forecasts


def main():
    command = sys.argv[1:] or ["./interferometry"]
    race = check(command, False)
    control = check(command, True)
    require(race, control, "rejected probe changed learning or forecasts")
    print("PASS race and deferred control agree")
    print("Forecasts", *race[1])


if __name__ == "__main__":
    main()
