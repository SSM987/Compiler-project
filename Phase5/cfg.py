"""NovaScript+ - Phase 5: basic blocks and the control-flow graph (Graphviz .dot).

Leaders (first instruction of a basic block):
    1. the first instruction,
    2. every target of a jump (this includes function entries),
    3. every instruction right after a jump, HALT or ERR.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple

from ir_generator import IRProgram

_ENDS_BLOCK = ("JP", "JPF", "JPT", "HALT", "ERR")


@dataclass
class BasicBlock:
    number: int
    first: int                     # PB indexes, both included
    last: int
    function: str = ""             # "" for the start-up code
    successors: List[Tuple[int, str]] = field(default_factory=list)   # (block, edge kind)
    reachable: bool = False

    @property
    def name(self) -> str:
        return f"B{self.number}"


def build_blocks(ir: IRProgram) -> List[BasicBlock]:
    code, size = ir.code, len(ir.code)
    leaders = {1}
    for index, quad in enumerate(code, start=1):
        if isinstance(quad.target, int):
            leaders.add(quad.target)
        if quad.op in _ENDS_BLOCK:
            leaders.add(index + 1)
    starts = sorted(x for x in leaders if x <= size)

    blocks = []
    for number, first in enumerate(starts, start=1):
        last = starts[number] - 1 if number < len(starts) else size
        owner = next((f.name for f in ir.functions.values() if f.entry <= first <= f.end), "")
        blocks.append(BasicBlock(number, first, last, owner))
    block_at = {b.first: b.number for b in blocks}

    calls = {index: f for f in ir.functions.values() for index in f.call_jumps}
    for block in blocks:
        quad = code[block.last - 1]
        following = block_at.get(block.last + 1)
        if block.last in calls:                                  # call
            block.successors.append((block_at[quad.target], "call"))
        elif quad.op == "JP" and isinstance(quad.target, int):
            block.successors.append((block_at[quad.target], "jump"))
        elif quad.op == "JP":                                    # return
            info = ir.functions[block.function]
            block.successors += [(block_at[site], "return") for site in info.return_sites]
        elif quad.op in ("JPF", "JPT"):
            taken, other = ("false", "true") if quad.op == "JPF" else ("true", "false")
            block.successors.append((block_at[quad.target], taken))
            if following:
                block.successors.append((following, other))
        elif quad.op not in ("HALT", "ERR") and following:
            block.successors.append((following, "next"))

    pending = [1] if blocks else []
    while pending:
        block = blocks[pending.pop() - 1]
        if not block.reachable:
            block.reachable = True
            pending += [n for n, _ in block.successors]
    return blocks


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


_EDGE_STYLE = {
    "next": "", "jump": "",
    "true": ' [label="true", color="#2da44e", fontcolor="#2da44e"]',
    "false": ' [label="false", color="#cf222e", fontcolor="#cf222e"]',
    "call": ' [label="call", style=dashed, color="#0969da", fontcolor="#0969da"]',
    "return": ' [label="return", style=dashed, color="#8250df", fontcolor="#8250df"]',
}


def to_dot(ir: IRProgram, blocks: List[BasicBlock] = None) -> str:
    blocks = build_blocks(ir) if blocks is None else blocks
    out = ["digraph CFG {",
           '  node [shape=box, fontname="Consolas", fontsize=10];',
           '  edge [fontname="Consolas", fontsize=9];']

    def node(block, indent):
        lines = "".join(_escape(f"{i:>3}: {ir.code[i - 1]}") + "\\l"
                        for i in range(block.first, block.last + 1))
        style = "" if block.reachable else ', style=filled, fillcolor="#eeeeee", fontcolor="#777777"'
        title = block.name if block.reachable else f"{block.name} (unreachable)"
        out.append(f'{indent}{block.name} [label="{title}\\l{lines}"{style}];')

    for block in blocks:
        if not block.function:
            node(block, "  ")
    for name in ir.functions:
        out += [f'  subgraph "cluster_{name}" {{', f'    label="function {name}";',
                '    color="#8c959f";']
        for block in blocks:
            if block.function == name:
                node(block, "    ")
        out.append("  }")
    for block in blocks:
        for target, kind in block.successors:
            out.append(f"  {block.name} -> B{target}{_EDGE_STYLE[kind]};")
    out.append("}")
    return "\n".join(out) + "\n"
