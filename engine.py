import collections
if not hasattr(collections, 'Mapping'):
    import collections.abc
    collections.Mapping = collections.abc.Mapping

import heapq
import itertools
from experta import *
from copy import deepcopy

from config import *
from facts import State
from utils import next_sid, reset_sid, state_sig, make_state


class Selected(Fact):
    pass


class FlowerExhibitionRobot(KnowledgeEngine):

    _visited = set()
    _all_nodes = {}
    _open_heap = []

    def _compute_h(self, rx, ry, carrying, pavilions):
        unsatisfied = [
            pavilion
            for pavilion in pavilions
            if sum(pavilion['needs'].values()) > 0
        ]
        if not unsatisfied:
            return 0.0

        warehouse_distances = [
            abs(WAREHOUSE_X - pavilion['x'])
            + abs(WAREHOUSE_Y - pavilion['y'])
            for pavilion in unsatisfied
        ]
        pavilion_count = len(unsatisfied)
        travel = 2 * sum(warehouse_distances) - max(warehouse_distances)

        if not carrying:
            approach = abs(rx - WAREHOUSE_X) + abs(ry - WAREHOUSE_Y)
            loads = pavilion_count
        else:
            approach = min(
                abs(rx - pavilion['x']) + abs(ry - pavilion['y'])
                for pavilion in unsatisfied
            )
            loads = pavilion_count - 1
            carried_types = {flower_type for flower_type, _ in carrying}
            matching_distances = [
                distance
                for pavilion, distance in zip(
                    unsatisfied, warehouse_distances
                )
                if pavilion['type'] in carried_types
            ]
            if matching_distances:
                travel -= min(matching_distances)

        return float(loads + pavilion_count + travel + approach)

    def _push_child(self, state, rx, ry, carrying, pavilions, action):
        signature = state_sig(rx, ry, carrying, pavilions)
        if signature in self._visited:
            return

        self._visited.add(signature)
        heuristic = self._compute_h(rx, ry, carrying, pavilions)
        child = make_state(
            state['sid'],
            rx,
            ry,
            carrying,
            pavilions,
            action,
            state['g'] + 1,
            heuristic,
        )
        self._all_nodes[child['sid']] = dict(child.items())
        heapq.heappush(
            self._open_heap,
            (child['f'], child['sid']),
        )
        self.declare(child)

    def _remaining_bouquets(self, pavilions, carrying):
        remaining = {}
        for pavilion in pavilions:
            for color, required_count in pavilion['needs'].items():
                key = (pavilion['type'], color)
                carried_count = carrying.get(key, 0)
                available_count = max(0, required_count - carried_count)
                if available_count:
                    remaining[key] = (
                        remaining.get(key, 0) + available_count
                    )
        return remaining

    def _generate_loads(self, state, group_index):
        carrying = dict(state['carrying'])
        pavilions = [dict(pavilion) for pavilion in state['pavs']]
        free_space = MAX_LOAD - sum(carrying.values())
        remaining = self._remaining_bouquets(pavilions, carrying)

        groups = sorted({key[group_index] for key in remaining})
        for group in groups:
            candidates = [
                item
                for item in remaining.items()
                if item[0][group_index] == group
            ]
            for size in range(1, len(candidates) + 1):
                for combination in itertools.combinations(candidates, size):
                    new_carrying = dict(carrying)
                    loaded_count = 0

                    for key, available_count in combination:
                        amount = min(
                            available_count,
                            free_space - loaded_count,
                        )
                        if amount <= 0:
                            break
                        new_carrying[key] = (
                            new_carrying.get(key, 0) + amount
                        )
                        loaded_count += amount

                    values = {
                        key[group_index]
                        for key in new_carrying
                    }
                    if loaded_count == 0 or len(values) != 1:
                        continue

                    load_description = ", ".join(
                        f"{count}x{flower_type}({color})"
                        for (flower_type, color), count
                        in sorted(new_carrying.items())
                    )
                    self._push_child(
                        state,
                        state['rx'],
                        state['ry'],
                        new_carrying,
                        pavilions,
                        f"load {load_description}",
                    )

    # ── Q1 : Initial State ─────────────────────────────────────

    @DefFacts()
    def define_initial_state(self):
        reset_sid()
        self._visited = set()
        self._all_nodes = {}
        self._open_heap = []

        carrying0 = {}
        pavs0 = deepcopy(PAVILIONS_INIT)

        h0 = self._compute_h(
            ROBOT_START_X,
            ROBOT_START_Y,
            carrying0,
            pavs0,
        )

        self._visited.add(state_sig(ROBOT_START_X, ROBOT_START_Y, carrying0, pavs0))

        initial = State(
            sid=next_sid(),
            parent=-1,
            rx=ROBOT_START_X,
            ry=ROBOT_START_Y,
            carrying=carrying0,
            pavs=pavs0,
            action="initial",
            g=0,
            h=h0,
            f=float(h0),
            expanded=False,
            valid=True,
        )

        self._all_nodes[0] = {k: v for k, v in initial.items()}
        heapq.heappush(self._open_heap, (float(h0), 0))
        yield initial

    # ── Q3 : Constraint Violation Rules ────────────────────────

    @Rule(
        AS.s << State(valid=True, expanded=False),
        TEST(lambda s: sum(dict(s['carrying']).values()) > MAX_LOAD),
        salience=10
    )
    def constraint_max_load(self, s):
        self._all_nodes[s['sid']]['valid'] = False
        self.modify(s, valid=False)

    @Rule(
        AS.s << State(valid=True, expanded=False),
        TEST(lambda s: len({t for t, _ in dict(s['carrying'])}) > 1
                       and len({c for _, c in dict(s['carrying'])}) > 1),
        salience=10
    )
    def constraint_carrying_type(self, s):
        self._all_nodes[s['sid']]['valid'] = False
        self.modify(s, valid=False)

    @Rule(
        AS.s << State(valid=True, expanded=False),
        TEST(lambda s: not (1 <= s['rx'] <= GRID_W and 1 <= s['ry'] <= GRID_H)),
        salience=10
    )
    def constraint_bounds(self, s):
        self._all_nodes[s['sid']]['valid'] = False
        self.modify(s, valid=False)

    # ── Q4 : Goal Detection ────────────────────────────────────

    @Rule(
        AS.s << State(valid=True, expanded=False),
        TEST(lambda s: all(sum(p['needs'].values()) == 0 for p in s['pavs'])
                       and sum(dict(s['carrying']).values()) == 0),
        NOT(Fact(goal_sid=W())),
        salience=5
    )
    def goal_reached(self, s):
        self._all_nodes[s['sid']] = {k: v for k, v in s.items()}
        self._all_nodes[s['sid']]['expanded'] = True
        self.modify(s, expanded=True)
        self.declare(Fact(goal_sid=s['sid'], goal_g=s['g']))

    # ── Q4 : Print Solution Path ───────────────────────────────

    @Rule(
        Fact(goal_sid=MATCH.goal_sid, goal_g=MATCH.goal_g),
        salience=4
    )
    def print_solution(self, goal_sid, goal_g):
        print("\n" + "=" * 50)
        print(f"GOAL REACHED — Total Cost: {goal_g}")
        print("=" * 50)

        # reconstruct path by walking parent pointers
        path = []
        current = goal_sid
        while current != -1:
            node = self._all_nodes.get(current)
            if node is None:
                break
            path.append(node)
            current = node['parent']
        path.reverse()

        print("\nSolution Path:")
        print("-" * 50)
        for step, node in enumerate(path):
            # format carrying
            c_dict = dict(node['carrying'])
            if not c_dict:
                carry_str = "empty"
            else:
                carry_str = ", ".join(
                    f"{cnt}x{t}({col})"
                    for (t, col), cnt in sorted(c_dict.items())
                )
            # format pavilions
            pav_parts = []
            for p in sorted(list(node['pavs']), key=lambda x: x['id']):
                remaining = {c: n for c, n in dict(p['needs']).items() if n > 0}
                pav_parts.append(f"P{p['id']}[{remaining if remaining else 'OK'}]")
            pav_str = "  ".join(pav_parts)

            print(f"Step {step:2d} | action : {node['action']}")
            print(f"       | robot  : ({node['rx']}, {node['ry']})")
            print(f"       | carry  : {carry_str}")
            print(f"       | pavs   : {pav_str}")
            print(f"       | g={node['g']}  h={node['h']:.1f}  f={node['f']:.1f}")
            print()

    # ── Q5 : Print Search Tree ─────────────────────────────────

    @Rule(
        Fact(goal_sid=MATCH.goal_sid),
        salience=3
    )
    def print_search_tree(self, goal_sid):
        print("\n" + "=" * 50)
        print("SEARCH TREE")
        print("=" * 50)

        nodes = sorted(self._all_nodes.values(), key=lambda x: x['sid'])
        for node in nodes:
            # compute depth inline (was _get_depth)
            depth = 0
            cur = node['sid']
            while cur != -1:
                nd = self._all_nodes.get(cur)
                if nd is None:
                    break
                cur = nd['parent']
                depth += 1
            depth -= 1

            prefix = "  " * depth
            if node['sid'] == goal_sid:
                status = "← GOAL"
            elif not node['valid']:
                status = "← INVALID"
            else:
                status = ""

            print(f"{prefix}[sid={node['sid']:3d} parent={node['parent']:3d}] "
                  f"{node['action']:<30s} "
                  f"robot=({node['rx']},{node['ry']}) "
                  f"g={node['g']:3d} h={node['h']:5.1f} f={node['f']:5.1f} "
                  f"{status}")

    # ── Halt ───────────────────────────────────────────────────

    @Rule(
        Fact(goal_sid=MATCH.goal_sid),
        salience=-10
    )
    def halt_engine(self, goal_sid):
        self.halt()

    # ── Q6 : A* Selection Rule ─────────────────────────────────

    @Rule(
        NOT(Selected()),
        NOT(Fact(goal_sid=W())),
        salience=1
    )
    def select_best_state(self):
        while self._open_heap:
            _f, sid = heapq.heappop(self._open_heap)
            node = self._all_nodes.get(sid)
            if node and node.get('valid') and not node.get('expanded'):
                self.declare(Selected(sid=sid))
                return
        self.halt()

    # ── Q2/Q6 : Movement Rules ─────────────────────────────────

    @Rule(
        Selected(sid=MATCH.sid),
        AS.s << State(sid=MATCH.sid, valid=True, expanded=False),
        TEST(lambda s: s['rx'] < GRID_W),
        salience=5,
    )
    def move_right(self, s):
        self._push_child(
            s,
            s['rx'] + 1,
            s['ry'],
            dict(s['carrying']),
            list(s['pavs']),
            "move_right",
        )

    @Rule(
        Selected(sid=MATCH.sid),
        AS.s << State(sid=MATCH.sid, valid=True, expanded=False),
        TEST(lambda s: s['rx'] > 1),
        salience=5,
    )
    def move_left(self, s):
        self._push_child(
            s,
            s['rx'] - 1,
            s['ry'],
            dict(s['carrying']),
            list(s['pavs']),
            "move_left",
        )

    @Rule(
        Selected(sid=MATCH.sid),
        AS.s << State(sid=MATCH.sid, valid=True, expanded=False),
        TEST(lambda s: s['ry'] > 1),
        salience=5,
    )
    def move_up(self, s):
        self._push_child(
            s,
            s['rx'],
            s['ry'] - 1,
            dict(s['carrying']),
            list(s['pavs']),
            "move_up",
        )

    @Rule(
        Selected(sid=MATCH.sid),
        AS.s << State(sid=MATCH.sid, valid=True, expanded=False),
        TEST(lambda s: s['ry'] < GRID_H),
        salience=5,
    )
    def move_down(self, s):
        self._push_child(
            s,
            s['rx'],
            s['ry'] + 1,
            dict(s['carrying']),
            list(s['pavs']),
            "move_down",
        )

    # ── Q2/Q6 : Loading Rules ──────────────────────────────────

    @Rule(
        Selected(sid=MATCH.sid),
        AS.s << State(
            sid=MATCH.sid,
            rx=WAREHOUSE_X,
            ry=WAREHOUSE_Y,
            valid=True,
            expanded=False,
        ),
        TEST(lambda s: sum(dict(s['carrying']).values()) < MAX_LOAD),
        salience=5,
    )
    def load_same_flower_type(self, s):
        self._generate_loads(s, group_index=0)

    @Rule(
        Selected(sid=MATCH.sid),
        AS.s << State(
            sid=MATCH.sid,
            rx=WAREHOUSE_X,
            ry=WAREHOUSE_Y,
            valid=True,
            expanded=False,
        ),
        TEST(lambda s: sum(dict(s['carrying']).values()) < MAX_LOAD),
        salience=5,
    )
    def load_same_color(self, s):
        self._generate_loads(s, group_index=1)

    # ── Q2/Q6 : Unloading Rule ─────────────────────────────────

    @Rule(
        Selected(sid=MATCH.sid),
        AS.s << State(sid=MATCH.sid, valid=True, expanded=False),
        TEST(lambda s: bool(dict(s['carrying']))),
        salience=5,
    )
    def unload_at_pavilion(self, s):
        carrying = dict(s['carrying'])
        pavilions = [dict(pavilion) for pavilion in s['pavs']]

        for index, pavilion in enumerate(pavilions):
            if (pavilion['x'], pavilion['y']) != (s['rx'], s['ry']):
                continue

            new_carrying = dict(carrying)
            new_pavilions = deepcopy(pavilions)
            delivered = False

            for (flower_type, color), carried_count in carrying.items():
                required_count = new_pavilions[index]['needs'].get(color, 0)
                can_deliver = (
                    flower_type == pavilion['type']
                    and required_count > 0
                    and carried_count >= required_count
                )
                if not can_deliver:
                    continue

                new_pavilions[index]['needs'] = dict(
                    new_pavilions[index]['needs']
                )
                new_pavilions[index]['needs'][color] -= required_count
                new_carrying[(flower_type, color)] -= required_count
                if new_carrying[(flower_type, color)] == 0:
                    del new_carrying[(flower_type, color)]
                delivered = True

            if delivered:
                self._push_child(
                    s,
                    s['rx'],
                    s['ry'],
                    new_carrying,
                    new_pavilions,
                    f"unload at P{pavilion['id']}",
                )

    # ── Finish Selected State Expansion ────────────────────────

    @Rule(
        AS.selected << Selected(sid=MATCH.sid),
        AS.s << State(sid=MATCH.sid, valid=True, expanded=False),
        salience=4,
    )
    def finish_expansion(self, selected, s):
        self._all_nodes[s['sid']]['expanded'] = True
        self.retract(selected)
        self.modify(s, expanded=True)
