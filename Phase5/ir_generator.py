"""NovaScript+ - Phase 5: intermediate code generation (three-address code).

The instructions, the names of the semantic routines and the memory model are
the ones of Lecture 14:

    PB[i]           program block, i = 1, 2, 3, ...
    100 .. 499      data memory (variables)
    500 ..          temporaries, given out by gettemp()
    ss              the semantic stack
    (op, A1, A2, A3)    one instruction;   #5 is a constant
    JP / JPF / JPT      jumps; unknown targets are filled later (backpatching)

``IRGenerator`` is a Visitor over the AST that Phase 4 has already checked.
Every routine (#pid, #save, #jpf_save, #jp, #label, #while, #assign ...) is one
method, called at the place where its action symbol stands in the grammar.

Additions for the parts of NovaScript+ that the lecture does not cover:

    @x                       indirect address (array elements, return address)
    (ITOF, a, t, )           the implicit int -> float conversion
    (PRINT, a, , )  (INPUT, a, , )
    (HALT, , , )             end of the program
    (ERR, "message", , )     run-time error (array index out of bounds)

Functions need no new instruction: memory is static (as in the lecture), so a
call is "copy the arguments, store the return address, jump". Only a recursive
call saves the frame of the function on a stack, with := , + , - and @.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, fields
from typing import Dict, List, Optional

import type_system as ts
from ast_nodes import ArrayAccess, FunctionCall, Node, Program, VariableDeclaration
from semantic import SemanticResult, always_returns, constant_value, source_of
from symbol_table import ARRAY, FUNCTION, Symbol
from visitor import Visitor

DATA_START, TEMP_START, STACK_START = 100, 500, 100_000

_JUMP_FIELD = {"JP": "a1", "JPF": "a2", "JPT": "a2"}


@dataclass(frozen=True)
class Operand:
    mode: str                  # addr (direct) | imm (constant) | ind (indirect)
    value: object
    type: str = ts.INT

    def __str__(self) -> str:
        if self.mode == "addr":
            return str(self.value)
        if self.mode == "ind":
            return f"@{self.value}"
        if self.type == ts.BOOL:
            return "#true" if self.value else "#false"
        if self.type in (ts.CHAR, ts.STRING):
            text = json.dumps(self.value, ensure_ascii=False)
            if self.type == ts.CHAR:
                text = "'" + text[1:-1].replace("'", "\\'") + "'"
            return "#" + text
        return f"#{self.value}"


def imm(value, type_name: str = ts.INT) -> Operand:
    return Operand("imm", value, type_name)


@dataclass
class Quad:
    """(op, a1, a2, a3). A jump target is a plain int (an index of PB)."""
    op: str
    a1: object = None
    a2: object = None
    a3: object = None
    note: str = ""             # readable comment (source names)

    def __str__(self) -> str:
        parts = ["" if x is None else str(x) for x in (self.a1, self.a2, self.a3)]
        return f"({self.op}, {', '.join(parts)})"

    @property
    def target(self):
        """Target of a jump (int, or an indirect Operand for a return), else None."""
        name = _JUMP_FIELD.get(self.op)
        return getattr(self, name) if name else None


@dataclass
class FunctionInfo:
    name: str
    entry: int = 0
    end: int = 0
    params: List[int] = field(default_factory=list)
    frame: List[int] = field(default_factory=list)     # cells owned by the function
    return_address: int = 0
    return_value: int = 0
    return_sites: List[int] = field(default_factory=list)
    call_jumps: List[int] = field(default_factory=list)


@dataclass
class Loop:
    breaks: List[int] = field(default_factory=list)
    continues: List[int] = field(default_factory=list)


@dataclass
class IRProgram:
    code: List[Quad]
    functions: Dict[str, FunctionInfo]
    memory_map: List[dict]                             # address, size, name, type, scope
    input_types: Dict[int, str]                        # PB index of INPUT -> type

    def listing(self, notes: bool = True) -> str:
        entries = {f.entry: f.name for f in self.functions.values()}
        lines = []
        for i, quad in enumerate(self.code, start=1):
            if i in entries:
                lines.append(f"; ---- function {entries[i]} ----")
            text = f"{i:4}  {str(quad):<28}"
            lines.append(f"{text}; {quad.note}" if notes and quad.note else text.rstrip())
        return "\n".join(lines) + "\n"


def _has_call(node) -> bool:
    if isinstance(node, FunctionCall):
        return True
    if not isinstance(node, Node):
        return False
    for f in fields(node):
        value = getattr(node, f.name)
        for child in value if isinstance(value, list) else [value]:
            if isinstance(child, Node) and _has_call(child):
                return True
    return False


class IRGenerator(Visitor):
    """Use:  ir = IRGenerator(semantic_result).generate(ast)

    Every visit_* of an expression leaves its operand on top of ``ss``.
    """

    def __init__(self, semantic: SemanticResult, bounds_check: bool = True):
        if not semantic.ok:
            raise ValueError("code is only generated for a program without semantic errors")
        self.semantic = semantic
        self.bounds_check = bounds_check

    # ================================================================ program
    def generate(self, program: Program) -> IRProgram:
        self.PB: List[Quad] = []
        self.ss: list = []
        self.loops: List[Loop] = []
        self.functions: Dict[str, FunctionInfo] = {}
        self.current: Optional[FunctionInfo] = None
        self.function_temps: List[int] = []
        self.input_types: Dict[int, str] = {}
        self.names: Dict[int, str] = {}
        self._allocate_memory()
        self.visit(program)
        assert not self.ss, "semantic stack must be empty at the end"
        for quad in self.PB:
            quad.note = quad.note or self._note(quad)
        return IRProgram(self.PB, self.functions, self.memory_map, self.input_types)

    def _allocate_memory(self):
        """Static allocation: one cell per variable, ``size`` cells per array."""
        self.address: Dict[int, int] = {}              # id(symbol) -> address
        self.declared: Dict[tuple, Symbol] = {}        # (line, column) -> symbol
        self.memory_map: List[dict] = []
        self.next_data = DATA_START
        for scope in self.semantic.table.all_scopes():
            for symbol in scope.symbols.values():
                if symbol.kind == FUNCTION:
                    continue
                size = symbol.size if symbol.kind == ARRAY else 1
                self.address[id(symbol)] = self.next_data
                self.declared[(symbol.line, symbol.column)] = symbol
                self.memory_map.append({"address": self.next_data, "size": size, "name": symbol.name,
                                        "type": symbol.value_type, "scope": scope.path})
                self.names[self.next_data] = symbol.name
                self.next_data += size
        self.next_temp = max(TEMP_START, self.next_data)

    def _new_cell(self, name: str, type_name: str = ts.INT) -> int:
        """A hidden cell of the compiler (foreach index, return address, ...)."""
        address = self.gettemp()
        self.names[address] = name
        self.memory_map.append({"address": address, "size": 1, "name": name, "type": type_name,
                                "scope": "compiler"})
        return address

    # ============================================================= primitives
    @property
    def i(self) -> int:
        """Index of the first empty cell of PB."""
        return len(self.PB) + 1

    def emit(self, op, a1=None, a2=None, a3=None, note="") -> int:
        index = self.i
        self.PB.append(Quad(op, a1, a2, a3, note))
        return index

    def backpatch(self, index: int, op, a1=None, a2=None):
        self.PB[index - 1] = Quad(op, a1, a2)

    def gettemp(self) -> int:
        address = self.next_temp
        self.next_temp += 1
        self.function_temps.append(address)
        return address

    def temp(self, type_name: str) -> Operand:
        return Operand("addr", self.gettemp(), type_name)

    def push(self, item):
        self.ss.append(item)

    def pop(self):
        return self.ss.pop()

    def findaddr(self, node: Node) -> int:
        return self.address[id(self.semantic.node_symbols[id(node)])]

    def type_of(self, node: Node) -> str:
        return self.semantic.node_types[id(node)]

    def value(self, node: Node) -> Operand:
        """Generate the code of an expression and take its operand from ss."""
        self.visit(node)
        return self.pop()

    def convert(self, operand: Operand, target: str) -> Operand:
        if not ts.needs_conversion(target, operand.type):
            return operand
        t = self.temp(ts.FLOAT)
        self.emit("ITOF", operand, t)
        return t

    def keep(self, operand: Operand) -> Operand:
        """Copy a variable to a temporary, so that a later call cannot change it."""
        if operand.mode == "imm":
            return operand
        t = self.temp(operand.type)
        self.emit(":=", operand, t)
        return t

    # ======================================================= semantic routines
    def pid(self, node: Node):
        self.push(Operand("addr", self.findaddr(node), self.type_of(node)))

    def binary(self, op: str, result_type: str):
        """#add, #mult and the same routine for every other operator."""
        right, left = self.pop(), self.pop()
        t = self.temp(result_type)
        self.emit(op, left, right, t)
        self.push(t)

    def assign(self):
        """#assign:  ss(top) is the value, ss(top-1) is the destination."""
        value, target = self.pop(), self.pop()
        self.emit(":=", self.convert(value, target.type), target)

    def save(self):
        self.push(self.emit("?"))                      # empty cell, patched later

    def label(self):
        self.push(self.i)

    def jpf(self):
        hole, condition = self.pop(), self.pop()
        self.backpatch(hole, "JPF", condition, self.i)

    def jpf_save(self):
        hole, condition = self.pop(), self.pop()
        self.backpatch(hole, "JPF", condition, self.i + 1)
        self.save()

    def jp(self):
        self.backpatch(self.pop(), "JP", self.i)

    def while_(self):
        """#while:  ss = [label, condition, hole]"""
        hole, condition, start = self.pop(), self.pop(), self.pop()
        self.backpatch(hole, "JPF", condition, self.i + 1)
        self.emit("JP", start)

    def patch_loop(self, loop: Loop, continue_target: int):
        for index in loop.continues:
            self.backpatch(index, "JP", continue_target)
        for index in loop.breaks:
            self.backpatch(index, "JP", self.i)

    # =========================================================== declarations
    def visit_Program(self, node):
        variables = [d for d in node.declarations if isinstance(d, VariableDeclaration)]
        recursive = any(self._calls_itself(d) for d in node.declarations
                        if not isinstance(d, VariableDeclaration))
        if recursive:
            self.sp = self._new_cell("sp")
            self.emit(":=", imm(STACK_START), Operand("addr", self.sp), note="stack for recursion")
        for declaration in node.declarations:          # memory of the functions first
            if not isinstance(declaration, VariableDeclaration):
                self._prepare_function(declaration)
        for declaration in variables:                  # then the global initializers
            self.visit(declaration)
        main = self.functions.get("main")
        if main is not None:
            self._jump_to_function(main)
        self.emit("HALT")
        for declaration in node.declarations:
            if not isinstance(declaration, VariableDeclaration):
                self.visit(declaration)
        for info in self.functions.values():
            for index in info.call_jumps:
                self.backpatch(index, "JP", info.entry)
                self.PB[index - 1].note = f"call {info.name}"

    def _calls_itself(self, function) -> bool:
        def search(node) -> bool:
            if isinstance(node, FunctionCall) and node.name == function.name:
                return True
            for f in fields(node):
                value = getattr(node, f.name)
                for child in value if isinstance(value, list) else [value]:
                    if isinstance(child, Node) and search(child):
                        return True
            return False
        return search(function.body)

    def _prepare_function(self, node):
        info = FunctionInfo(node.name)
        info.params = [self.address[id(self.declared[(p.line, p.column)])] for p in node.parameters]
        scope = next(s for s in self.semantic.table.global_scope.children
                     if s.kind == "function" and s.name == f"function {node.name}")
        for inner in scope.walk():
            for symbol in inner.symbols.values():
                start = self.address[id(symbol)]
                info.frame += range(start, start + (symbol.size if symbol.kind == ARRAY else 1))
        info.return_address = self._new_cell(f"ra_{node.name}")
        if node.return_type != ts.VOID:
            info.return_value = self._new_cell(f"ret_{node.name}", node.return_type)
        self.functions[node.name] = info

    def visit_FunctionDeclaration(self, node):
        info = self.functions[node.name]
        self.current, self.function_temps = info, []
        self.return_type = node.return_type
        info.entry = self.i
        for statement in node.body.statements:
            self.visit(statement)
        # the final return: needed if control can reach it (or a jump points here)
        if not always_returns(node.body) or any(q.target == self.i for q in self.PB):
            self._return_jump()
        info.end = self.i - 1
        self.current = None

    def visit_Parameter(self, node):
        pass                                           # its cell is already reserved

    def visit_VariableDeclaration(self, node):
        if node.initializer is None:
            return
        symbol = self.declared[(node.line, node.column)]
        self.push(Operand("addr", self.address[id(symbol)], node.var_type))
        self.visit(node.initializer)
        self.assign()

    # ============================================================= statements
    def visit_Block(self, node):
        for statement in node.statements:
            self.visit(statement)

    def visit_Assignment(self, node):
        self.visit(node.target)                        # #pid (or the array address)
        self.visit(node.value)
        self.assign()

    def visit_IfStatement(self, node):
        branches = [(node.condition, node.then_block)]
        branches += [(b.condition, b.body) for b in node.elif_branches]
        self._if(branches, node.else_block)

    def _if(self, branches, else_block):
        (condition, body), rest = branches[0], branches[1:]
        self.visit(condition)
        self.save()
        self.visit(body)
        if not rest and else_block is None:
            self.jpf()                                 # if without else
            return
        self.jpf_save()
        if rest:
            self._if(rest, else_block)                 # elif = an if inside the else part
        else:
            self.visit(else_block)
        self.jp()

    def visit_ElifBranch(self, node):
        raise AssertionError("elif branches are handled by visit_IfStatement")

    def _loop(self, condition, body, update=None):
        self.label()
        self.visit(condition)
        self.save()
        self.loops.append(Loop())
        self.visit(body)
        loop = self.loops.pop()
        continue_target = self.ss[-3]                  # while: back to the condition
        if update is not None:
            continue_target = self.i                   # for: the update runs first
            self.visit(update)
        self.while_()
        self.patch_loop(loop, continue_target)

    def visit_WhileStatement(self, node):
        self._loop(node.condition, node.body)

    def visit_ForStatement(self, node):
        self.visit(node.initializer)
        self._loop(node.condition, node.body, node.update)

    def visit_ForeachStatement(self, node):
        array = self.semantic.node_symbols[id(node.collection)]
        item = self.declared[(node.line, node.column)]
        base = self.address[id(array)]
        index = Operand("addr", self._new_cell(f"index_{node.variable}"))
        self.emit(":=", imm(0), index)
        self.label()
        test = self.temp(ts.BOOL)
        self.emit("<", index, imm(array.size), test)
        self.push(test)
        self.save()
        address = self.temp(ts.INT)
        self.emit("+", imm(base), index, address)
        element = Operand("ind", address.value, array.type)
        target = Operand("addr", self.address[id(item)], item.type)
        self.emit(":=", self.convert(element, item.type), target)
        self.loops.append(Loop())
        self.visit(node.body)
        loop = self.loops.pop()
        continue_target = self.i
        self.emit("+", index, imm(1), index)
        self.while_()
        self.patch_loop(loop, continue_target)

    def visit_BreakStatement(self, node):
        self.loops[-1].breaks.append(self.emit("?"))

    def visit_ContinueStatement(self, node):
        self.loops[-1].continues.append(self.emit("?"))

    def visit_PrintStatement(self, node):
        self.emit("PRINT", self.value(node.expression))

    def visit_InputStatement(self, node):
        self.pid(node.target)
        target = self.pop()
        self.input_types[self.emit("INPUT", target)] = target.type

    def visit_ReturnStatement(self, node):
        if node.value is not None:
            result = self.convert(self.value(node.value), self.return_type)
            self.emit(":=", result, Operand("addr", self.current.return_value, self.return_type))
        self._return_jump()

    def _return_jump(self):
        self.emit("JP", Operand("ind", self.current.return_address),
                  note=f"return from {self.current.name}")

    def visit_ExpressionStatement(self, node):
        self._call(node.expression, want_value=False)

    # ============================================================ expressions
    def visit_Literal(self, node):
        value = node.value
        if node.literal_type == ts.FLOAT:
            value = float(value)                       # 1e999 is kept as text by the parser
        self.push(imm(value, node.literal_type))

    def visit_Identifier(self, node):
        self.pid(node)

    def visit_ArrayAccess(self, node: ArrayAccess):
        symbol = self.semantic.node_symbols[id(node)]
        index = self.value(node.index)
        if self.bounds_check and constant_value(node.index) is None:
            self._bounds(node, index, symbol.size)
        address = self.temp(ts.INT)
        self.emit("+", imm(self.address[id(symbol)]), index, address,
                  note=f"address of {source_of(node)}")
        self.push(Operand("ind", address.value, symbol.type))

    def _bounds(self, node, index: Operand, size: int):
        """0 <= index < size, otherwise stop with an error."""
        low = self.temp(ts.BOOL)
        self.emit(">=", index, imm(0), low)
        low_fail = self.emit("?")
        high = self.temp(ts.BOOL)
        self.emit("<", index, imm(size), high)
        self.emit("JPT", high, self.i + 2)
        self.backpatch(low_fail, "JPF", low, self.i)
        self.emit("ERR", imm(f"line {node.line}: index out of bounds for '{node.name}'", ts.STRING))

    def visit_UnaryExpression(self, node):
        operand = self.value(node.operand)
        t = self.temp(self.type_of(node))
        if node.operator == "-":
            zero = imm(0.0, ts.FLOAT) if operand.type == ts.FLOAT else imm(0)
            self.emit("-", zero, operand, t)
        else:
            self.emit("!", operand, None, t)
        self.push(t)

    def visit_BinaryExpression(self, node):
        if node.operator in ts.LOGICAL_OPERATORS:
            return self._short_circuit(node)
        self.visit(node.left)
        if _has_call(node.right):
            self.push(self.keep(self.pop()))
        self.visit(node.right)
        left_type, right_type = self.ss[-2].type, self.ss[-1].type
        if ts.FLOAT in (left_type, right_type):        # mixed int / float
            right, left = self.pop(), self.pop()
            self.push(self.convert(left, ts.FLOAT))
            self.push(self.convert(right, ts.FLOAT))
        self.binary(node.operator, self.type_of(node))

    def _short_circuit(self, node):
        """a && b : b is only evaluated when a is true (|| : when a is false)."""
        result = self.temp(ts.BOOL)
        self.emit(":=", self.value(node.left), result)
        hole = self.emit("?")
        self.emit(":=", self.value(node.right), result)
        self.backpatch(hole, "JPF" if node.operator == "&&" else "JPT", result, self.i)
        self.push(result)

    def visit_FunctionCall(self, node):
        self._call(node, want_value=True)

    def _jump_to_function(self, info: FunctionInfo):
        """Store the return address, then jump. The entry is patched at the end."""
        self.emit(":=", imm(self.i + 2), Operand("addr", info.return_address),
                  note=f"return address for {info.name}")
        info.call_jumps.append(self.emit("?"))
        info.return_sites.append(self.i)

    def _call(self, node: FunctionCall, want_value: bool):
        info = self.functions[node.name]
        symbol = self.semantic.node_symbols[id(node)]
        arguments = []
        for position, (argument, (param_type, _)) in enumerate(zip(node.arguments, symbol.parameters)):
            operand = self.convert(self.value(argument), param_type)
            if any(_has_call(later) for later in node.arguments[position + 1:]):
                operand = self.keep(operand)
            arguments.append(operand)

        recursive = self.current is info
        saved: List[int] = []
        if recursive:
            # copy the arguments first: they may use the parameters themselves
            arguments = [self.keep(a) for a in arguments]
            saved = info.frame + [info.return_address] + list(self.function_temps)
            sp = Operand("addr", self.sp)
            for cell in saved:
                self.emit(":=", Operand("addr", cell), Operand("ind", self.sp), note="push")
                self.emit("+", sp, imm(1), sp, note="push")
        for operand, cell, (param_type, _) in zip(arguments, info.params, symbol.parameters):
            self.emit(":=", operand, Operand("addr", cell, param_type))
        self._jump_to_function(info)
        for cell in reversed(saved):
            sp = Operand("addr", self.sp)
            self.emit("-", sp, imm(1), sp, note="pop")
            self.emit(":=", Operand("ind", self.sp), Operand("addr", cell), note="pop")
        if want_value:
            result = self.temp(symbol.type)
            self.emit(":=", Operand("addr", info.return_value, symbol.type), result)
            self.push(result)

    # ================================================================= notes
    def _name(self, x) -> str:
        if not isinstance(x, Operand):
            return ""
        if x.mode == "imm":
            return str(x)[1:]
        name = self.names.get(x.value, f"t{x.value}")
        return f"*{name}" if x.mode == "ind" else name

    def _note(self, q: Quad) -> str:
        n = self._name
        if q.op == ":=":
            return f"{n(q.a2)} = {n(q.a1)}"
        if q.op == "!":
            return f"{n(q.a3)} = !{n(q.a1)}"
        if q.a3 is not None:
            return f"{n(q.a3)} = {n(q.a1)} {q.op} {n(q.a2)}"
        if q.op == "ITOF":
            return f"{n(q.a2)} = float({n(q.a1)})"
        if q.op in ("JPF", "JPT"):
            return f"if {'not ' if q.op == 'JPF' else ''}{n(q.a1)} goto {q.a2}"
        if q.op == "JP":
            return f"goto {q.a1}"
        if q.op in ("PRINT", "INPUT"):
            return f"{q.op.lower()} {n(q.a1)}"
        return ""


def generate(program: Program, semantic: SemanticResult, bounds_check: bool = True) -> IRProgram:
    """Convenience wrapper."""
    return IRGenerator(semantic, bounds_check).generate(program)
