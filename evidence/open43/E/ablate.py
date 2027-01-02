"""Fixed design control. Same 14 points, then the predetermined tie order."""
import policy
def fixed(xs, probes, covers, limit):
    return [x for x in policy.ORDERX if x not in xs][:limit]
policy.choose=fixed
learn=policy.learn
