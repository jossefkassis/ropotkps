import collections
if not hasattr(collections, 'Mapping'):
    import collections.abc
    collections.Mapping = collections.abc.Mapping

from copy import deepcopy
from facts import State

_sid_counter = [0]


def next_sid():
    _sid_counter[0] += 1
    return _sid_counter[0]


def reset_sid():
    _sid_counter[0] = -1


def carry_total(carrying):
    return sum(carrying.values())


def state_sig(rx, ry, carrying, pavs):
    c = tuple(sorted(carrying.items()))
    p = tuple(
        (pv['id'], tuple(sorted(pv['needs'].items())))
        for pv in sorted(pavs, key=lambda x: x['id'])
    )
    return (rx, ry, c, p)


def make_state(parent_sid, rx, ry, carrying, pavs, action, g, h_val):
    return State(
        sid=next_sid(),
        parent=parent_sid,
        rx=rx,
        ry=ry,
        carrying=deepcopy(carrying),
        pavs=deepcopy(pavs),
        action=action,
        g=g,
        h=h_val,
        f=float(g + h_val),
        expanded=False,
        valid=True,
    )
