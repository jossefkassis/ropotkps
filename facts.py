import collections
if not hasattr(collections, 'Mapping'):
    import collections.abc
    collections.Mapping = collections.abc.Mapping

from experta import Fact


class State(Fact):
    """
    One node in the search tree.

    sid      : unique node ID
    parent   : parent node sid (-1 for root)
    rx, ry   : robot position
    carrying : dict  {(flower_type, color): count}
    pavs     : list of pavilion dicts {id, x, y, type, needs{color:count}}
    action   : action that produced this node
    g        : actual cost from root to this node
    h        : heuristic estimate of remaining cost
    f        : g + h
    expanded : True once all children have been generated
    valid    : False if a constraint is violated
    """
    pass
