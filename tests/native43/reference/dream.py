"""Adapter for the upstream DreamCoder recognition model, isolated from Goodboy."""
import argparse
import math
import operator
import os
from pathlib import Path
import random
import sys
import time

START = time.perf_counter()
for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS",
             "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(sys.prefix).parent / "ec"))

import numpy as np
import torch
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
from dreamcoder.frontier import Frontier, FrontierEntry
from dreamcoder.grammar import Grammar
from dreamcoder.program import Index, Primitive
from dreamcoder.recognition import RecognitionModel, RecurrentFeatureExtractor
from dreamcoder.task import Task
from dreamcoder.type import Context, arrow, tint

REQUEST = arrow(tint, tint, tint)
EXAMPLES = 12
SYMBOLS = "*+-mna"


def binary(symbol, operation):
    return Primitive(symbol, REQUEST, lambda x: lambda y: operation(x, y))


OPS = [binary(symbol, fn) for symbol, fn in
       zip(SYMBOLS[:-1], (operator.mul, operator.add, operator.sub, max, min))]
OPS.append(Primitive("a", arrow(tint, tint), abs))
CONSTANTS = [Primitive(str(i), tint, i) for i in (0, 1)]
GRAMMAR = Grammar.uniform(OPS + CONSTANTS)


class DecimalExamples(RecurrentFeatureExtractor):
    # The upstream extractor takes sequences of symbols. Supply decimal
    # digits with a sign, leaving the GRU and example pooling unchanged.
    def tokenize(self, examples):
        return [((str(x), str(y)), str(z)) for (x, y), z in examples]


def model():
    encoder = DecimalExamples(tasks=[], lexicon=list("-0123456789"),
                              H=32, bidirectional=True, cuda=False)
    return RecognitionModel(encoder, GRAMMAR, hidden=[64], contextual=False, cuda=False)


def synthetic(index):
    # Independent integer functions from the same typed grammar. Reject
    # examples with no output variation, including constant-only programs.
    while True:
        p = GRAMMAR.sample(REQUEST, maximumDepth=random.randint(2, 5))
        f = p.evaluate([])
        bound = random.choice((3, 9, 31, 99))
        inputs = [(random.randint(-bound, bound), random.randint(-bound, bound))
                  for _ in range(EXAMPLES)]
        examples = [((x, y), f(x)(y)) for x, y in inputs]
        if len({y for _, y in examples}) > 1:
            break
    t = Task("generated-%d" % index, REQUEST, examples)
    entry = FrontierEntry(p, logLikelihood=0., logPrior=GRAMMAR.logLikelihood(REQUEST, p))
    return Frontier([entry], t)


def train(args):
    if not 0 < args.steps <= 100000:
        raise SystemExit("steps must be in 1..100000")
    random.seed(args.seed)
    np.random.seed(args.seed % (1 << 32))
    torch.manual_seed(args.seed)
    net = model()
    count = min(args.steps, 1024)
    t0 = time.perf_counter()
    frontiers = [synthetic(i) for i in range(count)]
    t1 = time.perf_counter()
    # The upstream stop test is totalGradientSteps > steps, not >=.
    net.train(frontiers, steps=args.steps - 1, CPUs=1, lr=.001,
              helmholtzRatio=0., biasOptimal=False, vectorized=True)
    t2 = time.perf_counter()
    with args.model.open("xb") as stream:
        torch.save(net.state_dict(), stream)
    print("seed=%d tasks=%d steps=%d params=%d sample_s=%.6f train_s=%.6f total_s=%.6f" %
          (args.seed, count, args.steps, sum(p.numel() for p in net.parameters()),
           t1-t0, t2-t1, time.perf_counter()-START), file=sys.stderr)


def batches():
    examples = []
    for line in sys.stdin:
        if not line.strip():
            continue
        x, y, z = map(int, line.split())
        examples.append(((x, y), z))
        if len(examples) == EXAMPLES:
            yield examples
            examples = []
    if examples:
        raise SystemExit("incomplete task: expected 12 triples")


def rank(args):
    net = model()
    net.load_state_dict(torch.load(args.model, map_location="cpu", weights_only=True))
    # RecognitionModel.train implements optimization rather than the usual
    # PyTorch mode switch. Set evaluation mode through its base class.
    torch.nn.Module.train(net, False)
    order = OPS + [Index(1), Index(0)] + CONSTANTS
    count = 0
    elapsed = 0.
    ready = time.perf_counter()
    with torch.no_grad():
        for examples in batches():
            t = time.perf_counter()
            g = net.grammarOfTask(Task("input", REQUEST, examples))
            table = g.buildCandidates(tint, Context.EMPTY, [tint, tint],
                                      normalize=True, returnTable=True)
            values = [table[term][0].item() for term in order]
            if not all(map(math.isfinite, values)) or abs(sum(map(math.exp, values))-1) > 1e-5:
                raise ValueError("invalid grammar probabilities")
            elapsed += time.perf_counter()-t
            count += 1
            print(" ".join("%.10g" % x for x in values[:10 if args.leaves else 6]), flush=True)
    if not count:
        raise SystemExit("no tasks on stdin")
    print("tasks=%d load_s=%.6f predict_s=%.6f us_per_task=%.2f total_s=%.6f" %
          (count, ready-START, elapsed, elapsed*1e6/count, time.perf_counter()-START),
          file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    tr = commands.add_parser("train")
    tr.add_argument("model", type=Path)
    tr.add_argument("seed", type=int)
    tr.add_argument("steps", type=int, nargs="?", default=3072)
    pr = commands.add_parser("rank")
    pr.add_argument("model", type=Path)
    pr.add_argument("--leaves", action="store_true")
    args = parser.parse_args()
    (train if args.action == "train" else rank)(args)
