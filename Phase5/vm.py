"""A small machine that runs the three-address code of Phase 5.

It is not part of the compiler; it shows (and lets the tests prove) that the
generated code really does what the source program says.
"""
from __future__ import annotations

import operator
from typing import Callable, List

import type_system as ts
from ir_generator import IRProgram, Operand


class VMError(Exception):
    pass


def _divide(a, b):
    if b == 0:
        raise VMError("division by zero")
    if isinstance(a, float):
        return a / b
    quotient = abs(a) // abs(b)                  # toward zero, like C
    return -quotient if (a < 0) != (b < 0) else quotient


def _remainder(a, b):
    return a - b * _divide(a, b)


_BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": _divide,
           "%": _remainder, "<": operator.lt, "<=": operator.le, ">": operator.gt,
           ">=": operator.ge, "==": operator.eq, "!=": operator.ne}


def show(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def read_value(text: str, type_name: str):
    try:
        if type_name == ts.INT:
            return int(text.strip(), 0) if text.strip().lower().startswith(("0x", "-0x")) else int(text)
        if type_name == ts.FLOAT:
            return float(text)
    except ValueError:
        raise VMError(f"'{text}' is not a valid {type_name}") from None
    if type_name == ts.BOOL:
        if text.strip() not in ("true", "false"):
            raise VMError(f"'{text}' is not a valid bool")
        return text.strip() == "true"
    if type_name == ts.CHAR and len(text) != 1:
        raise VMError(f"'{text}' is not a single char")
    return text


def run(ir: IRProgram, read: Callable[[], str] = input, max_steps: int = 1_000_000,
        write: Callable[[str], None] = None) -> List[str]:
    """Execute PB from instruction 1. Returns the printed lines."""
    memory, output, pc = {}, [], 1

    def load(x: Operand):
        if x.mode == "imm":
            return x.value
        address = memory.get(x.value, 0) if x.mode == "ind" else x.value
        return memory.get(address, 0)

    def store(x: Operand, value):
        memory[memory.get(x.value, 0) if x.mode == "ind" else x.value] = value

    for _ in range(max_steps):
        if not 1 <= pc <= len(ir.code):
            raise VMError(f"jump outside the program: {pc}")
        q, at, pc = ir.code[pc - 1], pc, pc + 1
        if q.op == ":=":
            store(q.a2, load(q.a1))
        elif q.op in _BINARY:
            store(q.a3, _BINARY[q.op](load(q.a1), load(q.a2)))
        elif q.op == "!":
            store(q.a3, not load(q.a1))
        elif q.op == "ITOF":
            store(q.a2, float(load(q.a1)))
        elif q.op == "JP":
            pc = q.a1 if isinstance(q.a1, int) else memory.get(q.a1.value, 0)
        elif q.op in ("JPF", "JPT"):
            if bool(load(q.a1)) == (q.op == "JPT"):
                pc = q.a2
        elif q.op == "PRINT":
            output.append(show(load(q.a1)))
            if write:
                write(output[-1])
        elif q.op == "INPUT":
            store(q.a1, read_value(read(), ir.input_types[at]))
        elif q.op == "ERR":
            raise VMError(load(q.a1))
        elif q.op == "HALT":
            return output
        else:
            raise VMError(f"unknown instruction {q}")
    raise VMError(f"stopped after {max_steps} instructions (infinite loop?)")
