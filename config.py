GRID_W = 5
GRID_H = 5
WAREHOUSE_X = 3
WAREHOUSE_Y = 2
ROBOT_START_X = 3
ROBOT_START_Y = 1

PAVILIONS_INIT = [
    {'id': 1, 'x': 4, 'y': 2, 'type': 'rose',
     'needs': {'red': 2, 'pink': 1, 'white': 1}},
    {'id': 2, 'x': 3, 'y': 4, 'type': 'tulip',
     'needs': {'red': 3, 'yellow': 1}},
    {'id': 3, 'x': 5, 'y': 4, 'type': 'orchid',
     'needs': {'purple': 2, 'pink': 1}},
    {'id': 4, 'x': 2, 'y': 5, 'type': 'juliet_rose',
     'needs': {'gold': 2, 'light_pink': 2}},
]

MAX_LOAD = max(sum(p['needs'].values()) for p in PAVILIONS_INIT)
