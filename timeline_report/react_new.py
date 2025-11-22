import dataclasses
import json
from collections import Counter
from enum import IntEnum
from itertools import pairwise
from pprint import pprint
from typing import List, Generator, Optional, Dict

Data = dict
"""
Draft implementation for React profile parsing.
This module contains experimental code for analyzing React Profiler data.
"""


def load_react_profile(file_path: str) -> Data:
    """Load React profile JSON data."""
    with open(file_path) as file:
        return json.load(file)


class ActionType(IntEnum):
    """Enumeration of React tree operation types."""
    TREE_OPERATION_ADD = 1
    TREE_OPERATION_REMOVE = 2
    TREE_OPERATION_REORDER_CHILDREN = 3
    TREE_OPERATION_UPDATE_TREE_BASE_DURATION = 4
    TREE_OPERATION_UPDATE_ERRORS_OR_WARNINGS = 5
    TREE_OPERATION_REMOVE_ROOT = 6
    TREE_OPERATION_SET_SUBTREE_MODE = 7


@dataclasses.dataclass
class Action:
    """Represents a React tree operation action."""
    type: ActionType
    node_id: int
    key_id: Optional[int] = None
    display_name: str = None
    owner_id: Optional[int] = None
    parent_id: Optional[int] = None
    duration: Optional[int] = None

    def short_name(self) -> str:
        return self.display_name.split(' ')[0]


@dataclasses.dataclass
class Changes:
    """Represents changes that triggered a render."""
    state: List[str]
    props: List[str]
    hooks: List[int]
    isFirstMount: bool
    context: bool

    def __str__(self):
        res = []
        if self.isFirstMount:
            res.append('появления')
        if self.state:
            res.append('состояний {}'.format(', '.join(self.state)))
        if self.props:
            res.append('пропсов {}'.format(', '.join(self.props)))
        if self.hooks:
            res.append('хуков {}'.format(', '.join(map(str, self.hooks))))
        if self.context:
            res.append('контекста')
        if res:
            return 'изменения ' + ', '.join(res)
        return ''


@dataclasses.dataclass
class RerenderInfo:
    """Detailed information about a specific rerender."""
    duration: float
    delta: float
    timestamp: float
    top_item: Action
    changes: Changes
    node_renders: List[Action]

    def __repr__(self):
        return f'{self.top_item.short_name()}: end={self.timestamp:.2f} duration={self.duration:.2f}'

    def print(self):
        return 'Перерисовка {}' \
               '\n\tзавершилась спустя {:.2f} мс от первого рендера' \
               '\n\tзавершилась спустя {:.2f} мс от предыдущего рендера' \
               '\n\tзаняла {:.2f} мс'.format(
            self.top_item.short_name(),
            self.timestamp,
            self.delta,
            self.duration,
        ) + self.__top_render() + self.__state_text()

    def __top_render(self):
        if not self.node_renders:
            return ''
        return '\n\tсамым долгим была перерисовка {}, которая заняла {:.2f} мс'.format(
            self.node_renders[0].short_name(),
            self.node_renders[0].duration
        )

    def __state_text(self):
        if self.changes is None:
            return ''

        changes = list(filter(None, (
                ('изменением опций ' + ', '.join(self.changes.props) if self.changes.props else None),
                ('изменением состояния ' + ', '.join(self.changes.state) if self.changes.state else None),
                ('изменением контекста ' if self.changes.context else None),
                ('исполнением хуков ' + ', '.join(map(str, self.changes.hooks)) if self.changes.hooks else None),
                ('первой отрисовкой ' if self.changes.isFirstMount else None)
            )))

        if len(changes) > 1:
            changes = list(map(lambda x: '\n\t\t' +x, changes))

        return '\n\tБыла вызвана{}{}'.format(
            ':' if len(changes) > 1 else ' ',
            ' и '.join(changes)
        )


def get_pending_operations(operations: List[int], names: List[str]):
    """Generator that yields Action objects from raw operation codes."""
    cursor = 0

    def _get_name(_node_id, _key_id=None) -> str:
        return ' key='.join(map(lambda key: names[key - 1], filter(None, [_node_id, _key_id])))

    while cursor < len(operations):
        action_type = operations[cursor]
        if action_type == ActionType.TREE_OPERATION_ADD:
            node_id = operations[cursor + 1]
            node_type = operations[cursor + 2]
            cursor += 3
            if node_type == 11:
                # is_strict_mode_compliant = operations[cursor + 3]
                # supports_profiling = operations[cursor + 4]
                # supports_strict_mode = operations[cursor + 5]
                # has_owner_metadata = operations[cursor + 6]
                cursor += 7
                yield Action(
                    ActionType.TREE_OPERATION_ADD,
                    node_id,
                    display_name='root',
                )
            else:
                parent_id = operations[cursor]
                owner_id = operations[cursor + 1]
                display_name_string_id = operations[cursor + 2]
                key_id = operations[cursor + 3]
                cursor += 4
                yield Action(
                    ActionType.TREE_OPERATION_ADD,
                    node_id,
                    key_id,
                    _get_name(display_name_string_id, key_id),
                    owner_id,
                    parent_id
                )
        elif action_type == ActionType.TREE_OPERATION_REMOVE:
            remove_length = operations[cursor + 1]
            for i in range(remove_length):
                removed_id = operations[cursor + 2 + i]
                yield Action(
                    ActionType.TREE_OPERATION_REMOVE,
                    removed_id,
                )
            cursor += 1 + remove_length + 1
        elif action_type == ActionType.TREE_OPERATION_REMOVE_ROOT:
            yield Action(
                ActionType.TREE_OPERATION_REMOVE_ROOT,
                0,
            )
            cursor += 1
        elif action_type == ActionType.TREE_OPERATION_SET_SUBTREE_MODE:
            yield Action(
                ActionType.TREE_OPERATION_SET_SUBTREE_MODE,
                operations[cursor + 1]
            )
            cursor += 3
        elif action_type == ActionType.TREE_OPERATION_REORDER_CHILDREN:
            node_id = operations[cursor + 1]
            num_children = operations[cursor + 2]
            cursor += 3
            # children = operations[cursor: cursor + num_children]
            cursor += num_children
            yield Action(
                ActionType.TREE_OPERATION_REORDER_CHILDREN,
                node_id,
            )
        elif action_type == ActionType.TREE_OPERATION_UPDATE_TREE_BASE_DURATION:
            yield Action(
                ActionType.TREE_OPERATION_UPDATE_TREE_BASE_DURATION,
                operations[cursor + 1],
                duration=operations[cursor + 2]
            )
            cursor += 3
        elif action_type == ActionType.TREE_OPERATION_UPDATE_ERRORS_OR_WARNINGS:
            node_id = operations[cursor + 1]
            # num_errors = operations[cursor + 2]
            # num_warnings = operations[cursor + 3]
            cursor += 4
            yield Action(
                ActionType.TREE_OPERATION_UPDATE_ERRORS_OR_WARNINGS,
                node_id
            )
        else:
            cursor += 1


def get_names(operations: List[int]) -> Generator[str, None, None]:
    """Extract component names from the operations list."""
    index = 0
    while index < len(operations):
        count = operations[index]
        name = ''.join(map(chr, operations[index + 1: index + 1 + count]))

        yield name

        index += 1 + count


TREE_OPERATION_REMOVE = 2


def _operations(ops: List[int]):
    """Parse operations for a commit."""
    i = 0

    # renderer_id = ops[i]
    i += 1

    # root_id = ops[i]
    i += 1

    pending_string_table_length = ops[i]
    i += 1

    names = list(get_names(ops[i:i + pending_string_table_length]))

    i += pending_string_table_length
    unmount_ids = []
    if len(ops) > i:
        action = ops[i]
        if action == TREE_OPERATION_REMOVE:
            i += 1
            num_unmount_i_ds = ops[i]
            i += 1
            unmount_ids = _get_unmount(ops[i: i + num_unmount_i_ds])
            i += num_unmount_i_ds

    operations = list(get_pending_operations(ops[i:], names))
    real_names = {
        i: op.display_name
        for i, op in enumerate(filter(lambda x: x.type == ActionType.TREE_OPERATION_ADD, operations), 1)
    }

    return unmount_ids, operations, real_names


def _get_unmount(ops):
    return ops


def _get_changes(changes, item_id: int):
    if not changes:
        return None

    for change in changes:
        if change[0] == item_id:
            return Changes(
                props=change[1]['props'] or [],
                state=list(map(lambda x: 'this.'+x.split('$this$ ')[-1] if x.startswith('$this$') else x, change[1]['state'])) if change[1]['state'] else [],
                hooks=change[1]['hooks'] or [],
                isFirstMount=change[1]['isFirstMount'],
                context=change[1]['context']
            )


def parse_rerenders(data: Data) -> Generator[RerenderInfo, None, None]:
    """Analyze the profile data and yield rerender information."""
    names = dict()
    items = []
    items_by_node: Dict[int, Action] = dict()
    # names = list(get_names(data['dataForRoots'][0]['operations'][0][1:]))
    prev_ts = 0
    for i, rerender in enumerate(data['dataForRoots'][0]['commitData']):
        _, operations, _names = _operations(data['dataForRoots'][0]['operations'][i])
        items.extend([op for op in operations if op.type == ActionType.TREE_OPERATION_ADD])
        names.update(_names)
        items_by_node.update({
            op.node_id: op
            for op in operations
            if op.type == ActionType.TREE_OPERATION_ADD
        })
        durations = rerender['fiberActualDurations']
        self_durations = {node_id: duration for (node_id, duration) in rerender['fiberSelfDurations']}
        top_durration = sorted(durations, key=lambda x: (x[1], -x[0]), reverse=True)[0][0]
        top_item = items_by_node[top_durration]
        timestamp = rerender['timestamp']
        yield RerenderInfo(
            duration=rerender['duration'],
            delta=timestamp - prev_ts,
            timestamp=timestamp,
            top_item=top_item,
            changes=_get_changes(rerender.get('changeDescriptions'), top_durration),
            node_renders=sorted([
                Action(
                    op.type,
                    node_id=op.node_id,
                    key_id=op.key_id,
                    display_name=items_by_node[op.node_id].display_name,
                    duration=self_durations[op.node_id],
                )
                for op in operations
                if op.node_id in self_durations
            ], key=lambda op: op.duration, reverse=True)
        )
        prev_ts = timestamp


def report(rerenders: list[RerenderInfo], whole_report=False):
    """Print a report of the rerenders."""
    total_time = max((r.timestamp for r in rerenders))
    print(f'Общее время перерисовок: {round(total_time, 2)} мс')

    bigest_rerender = max(rerenders[1:], key=lambda r: r.duration)

    print(f'Самая долгая перерисовка была № {rerenders.index(bigest_rerender)} {round(bigest_rerender.duration, 2)} мс '
          f'\n\tи была начата с {bigest_rerender.top_item.short_name()} \n\tиз-за {bigest_rerender.changes}')

    bigest_delay = max(pairwise(rerenders), key=lambda x: x[1].timestamp - x[0].timestamp)
    bigest_delay_item = bigest_delay[1]
    delay_time = bigest_delay[1].timestamp - bigest_delay[0].timestamp

    print(f'Самая долгая задержка была у перерисовки №{rerenders.index(bigest_delay_item)} составила {round(delay_time, 2)} мс '
          f'\n\tи была начата с {bigest_delay_item.top_item.short_name()} \n\tиз-за {bigest_delay_item.changes}')

    c = Counter([r.top_item.short_name() for r in rerenders if not r.changes or not r.changes.isFirstMount])
    for key, count in c.items():
        if count > 1:
            print(f'Компонент {key} перерисовывался {count} раз')

    if whole_report:
        for s in map(RerenderInfo.print, rerenders):
            print(s)


if __name__ == '__main__':
    a = load_react_profile('C:/Saby/har_logs/profiling-data.27.11.2023.00-47-01.json')
    report(list(parse_rerenders(a)), whole_report=False)
