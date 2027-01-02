"""Sealed benchmark. Import only after the learner has been frozen."""
from random import Random


def make():
    # An offer arriving at t can be accepted immediately or passed up.
    # Starting work earns all its value, even if it finishes beyond the trace.
    reward = (1, 4, 2, 6, 3, 7)

    def query(word):
        # First selected offer in a suffix. Future values beyond the horizon
        # are zero. This oracle never uses the streaming machine below.
        best = [0] * (len(word) + 6)
        for t in range(len(word) - 1, -1, -1):
            a = word[t]
            take = reward[a] + best[t + a + 1]
            skip = best[t + 1]
            best[t] = take if take > skip else skip
        return best[0]

    # After t arrivals, lag[j] is the loss relative to the unrestricted
    # optimum if the worker must be available by t+j. At t+5 the loss is
    # always zero. Removing the last accepted offer suffices to free the
    # worker now, so 7 >= lag[0] >= ... >= lag[4] >= 0 (at most C(12,5)
    # vectors). No unbounded score is stored in the machine.
    start = (0, 0, 0, 0, 0)

    def step(lag, symbol):
        # Relative profit of accepting this offer from a free schedule.
        take = reward[symbol] - lag[0]
        delta = max(0, take)
        # A previous schedule gains one tick of slack. The newly accepted
        # offer may also compete for every deadline at or after its finish.
        released = lag[1:] + (0,)
        following = tuple(delta + (old if j < symbol else min(old, -take))
                          for j, old in enumerate(released))
        return following, delta

    goodboy = """fn main() {
    let work = new u32[8u];
    let fees = "142637";
    while true {
        let line = read_line();
        if eof() { break; }
        each i in 8u { work[i] = 0u; }
        var t = len(line);
        var best = 0u;
        while t > 0u {
            t = t - 1u;
            let a = line[t] - 48u;
            let candidate = work[(t + a + 1u) & 7u] + (fees[a] - 48u);
            if candidate > best { best = candidate; }
            work[t & 7u] = best;
        }
        print(show(best));
    }
}
"""

    def sample(seed, n, mode):
        r = Random(seed)
        if mode == 0:
            return [r.randrange(6) for _ in range(n)]
        if mode == 1:
            out = []
            while len(out) < n:
                out.extend([r.randrange(6)] * min(n - len(out), r.randint(3, 43)))
            return out
        if mode == 2:
            # Busy periods with rival start times, interrupted by quiet offers.
            out = []
            while len(out) < n:
                out.extend((r.choice((3, 5)), 1, r.choice((0, 2, 4)), 1))
                out.extend(r.choices((0, 2, 4), k=r.randrange(5)))
            return out[:n]
        raise ValueError('unknown distribution')

    note = (
        '单机预约。每个时刻 t 到达一份只能立即接单的工作。类型 a 占用半开区间 '
        '[t,t+a+1)，六种报酬依次为 1、4、2、6、3、7。求互不重叠的工作集合的'
        '最大总报酬。接单就计全款，结束可以晚于最后一次到达。空串为零。'
        '基线从右向左进行后缀动态规划，输入行以外只需 8 个 u32 环形槽和常数个标量。'
        '每个符号读取报酬及一个未来最优值，加上报酬后与跳过时的最优值取较大者，'
        '写回一个槽。每行另清零 8 个槽。'
    )
    return len(reward), query, start, step, goodboy, sample, note
