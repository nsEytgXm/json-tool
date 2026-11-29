import json
from dataclasses import dataclass
from difflib import SequenceMatcher
from itertools import zip_longest


class Number(str):
    """Keep the original number text, including precision and exponent."""


def reject_constant(value):
    raise ValueError(f"{value} is not valid JSON")


def object_from_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate object key: {json.dumps(key)}")
        result[key] = value
    return result


def parse(source):
    def decode(text):
        return json.loads(
            text,
            parse_int=Number,
            parse_float=Number,
            parse_constant=reject_constant,
            object_pairs_hook=object_from_pairs,
        )

    value = decode(source)
    if type(value) is str and value.lstrip().startswith(("{", "[")):
        try:
            return decode(value)
        except json.JSONDecodeError:
            pass
    return value


def quoted(value):
    # Keep readable Unicode, but emit escaped lone surrogate code points.
    return json.dumps(value, ensure_ascii=False).encode(
        "utf-8", "backslashreplace"
    ).decode("utf-8")


def atom(value):
    if isinstance(value, Number):
        return str(value)
    return quoted(value)


def pretty(value, depth=0):
    if isinstance(value, dict):
        opening, closing = "{", "}"
        parts = (f"{quoted(k)}: {pretty(v, depth + 1)}" for k, v in value.items())
    elif isinstance(value, list):
        opening, closing = "[", "]"
        parts = (pretty(v, depth + 1) for v in value)
    else:
        return atom(value)
    indent = "  " * (depth + 1)
    body = (",\n" + indent).join(parts)
    if not body:
        return opening + closing
    return opening + "\n" + indent + body + "\n" + "  " * depth + closing


ABSENT = object()


def fingerprint(value):
    if isinstance(value, dict):
        return "object", tuple((k, fingerprint(v)) for k, v in sorted(value.items()))
    if isinstance(value, list):
        return "array", tuple(map(fingerprint, value))
    return type(value), value


def array_pairs(left, right):
    if not left or not right:
        yield from ((v, ABSENT) for v in left)
        yield from ((ABSENT, v) for v in right)
        return
    # Bound the worst-case cost for arrays far larger than the normal input.
    if len(left) * len(right) > 2_000_000:
        yield from zip_longest(left, right, fillvalue=ABSENT)
        return
    matcher = SequenceMatcher(
        a=list(map(fingerprint, left)), b=list(map(fingerprint, right)), autojunk=False
    )
    for _, i, i_end, j, j_end in matcher.get_opcodes():
        yield from zip_longest(left[i:i_end], right[j:j_end], fillvalue=ABSENT)


@dataclass
class Branch:
    path: tuple
    left: object
    right: object
    key: object
    children: list
    changed: bool

    @property
    def foldable(self):
        return bool(self.children)


def tree(left, right=ABSENT, comparing=False, path=(), key=ABSENT):
    children = []
    if isinstance(left, dict) and (isinstance(right, dict) or right is ABSENT):
        right_dict = {} if right is ABSENT else right
        for child_key in dict.fromkeys([*left, *right_dict]):
            children.append(tree(
                left.get(child_key, ABSENT), right_dict.get(child_key, ABSENT),
                comparing, (*path, child_key), child_key,
            ))
    elif left is ABSENT and isinstance(right, dict):
        for child_key, value in right.items():
            children.append(tree(
                ABSENT, value, comparing, (*path, child_key), child_key,
            ))
    elif (isinstance(left, list) and (isinstance(right, list) or right is ABSENT)
          or left is ABSENT and isinstance(right, list)):
        for index, (a, b) in enumerate(array_pairs(
            [] if left is ABSENT else left, [] if right is ABSENT else right
        )):
            children.append(tree(a, b, comparing, (*path, index)))
    elif isinstance(left, (dict, list)) or isinstance(right, (dict, list)):
        # Expand both values independently when their structures differ.
        for side, value in enumerate((left, right)):
            if isinstance(value, dict):
                entries = value.items()
            elif isinstance(value, list):
                entries = enumerate(value)
            else:
                continue
            for index, item in entries:
                a, b = (item, ABSENT) if side == 0 else (ABSENT, item)
                label = index if isinstance(value, dict) else ABSENT
                children.append(tree(a, b, comparing, (*path, (side, index)), label))

    if not comparing:
        changed = False
    elif left is ABSENT or right is ABSENT or type(left) is not type(right):
        changed = True
    elif isinstance(left, (dict, list)):
        changed = any(child.changed for child in children)
    else:
        changed = left != right
    return Branch(path, left, right, key, children, changed)


@dataclass
class Row:
    node: Branch
    left: str
    right: str
    marker: str
    closing: bool = False


def rows(node, collapsed, depth=0, commas=(False, False)):
    values = node.left, node.right
    indent = "  " * depth
    label = "" if node.key is ABSENT else f"{quoted(node.key)}: "
    folded = node.path in collapsed
    beginnings, endings = [], []
    for value, comma in zip(values, commas):
        suffix = "," if comma else ""
        if value is ABSENT:
            beginning, ending = "", ""
        elif isinstance(value, (dict, list)):
            opening, closing = ("{", "}") if isinstance(value, dict) else ("[", "]")
            if folded and value:
                beginning, ending = indent + label + opening + "…" + closing + suffix, ""
            elif value:
                beginning, ending = indent + label + opening, indent + closing + suffix
            else:
                beginning, ending = indent + label + opening + closing + suffix, ""
        else:
            beginning, ending = indent + label + atom(value) + suffix, ""
        beginnings.append(beginning)
        endings.append(ending)
    marker = " "
    if node.changed:
        if node.left is ABSENT:
            marker = "+"
        elif node.right is ABSENT:
            marker = "-"
        elif not node.foldable or folded or type(node.left) is not type(node.right):
            marker = "~"
    yield Row(node, *beginnings, marker)
    if node.foldable and not folded:
        last = [None, None]
        for index, child in enumerate(node.children):
            for side, value in enumerate((child.left, child.right)):
                if value is not ABSENT:
                    last[side] = index
        for index, child in enumerate(node.children):
            yield from rows(child, collapsed, depth + 1, tuple(index != end for end in last))
        if any(endings):
            yield Row(node, *endings, marker if marker in "+-" else " ", closing=True)
