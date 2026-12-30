"""NovaScript+ compiler, phases 2 -> 5, from the command line.

    python compiler.py samples/functions.ns              # compile + write the output files
    python compiler.py samples/functions.ns --tac        # also print the three-address code
    python compiler.py samples/functions.ns --run        # also execute that code
    python compiler.py samples/functions.ns --symbols    # also print the symbol tables
    python compiler.py samples/functions.ns --types      # also print every type check

``compile_source`` and ``save_outputs`` are also used by the UI, so the window
and the terminal always give the same answer.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import vm
from cfg import build_blocks, to_dot
from ir_generator import IRGenerator, IRProgram
from parser import NovaParser, ParseResult
from semantic import SemanticAnalyzer, SemanticResult, TypedASTVisitor
from symbol_table import SymbolTable

# the visitors are recursive: a very long expression such as 1 + 1 + ... + 1
# makes a deep tree, deeper than Python's default limit of 1000 calls
sys.setrecursionlimit(10_000)


@dataclass
class CompileResult:
    parse: ParseResult
    semantic: Optional[SemanticResult]     # None when lexing / parsing failed
    ir: Optional[IRProgram] = None         # None when there is any error

    @property
    def ok(self) -> bool:
        return self.semantic is not None and self.semantic.ok


def compile_source(source: str, parser: Optional[NovaParser] = None,
                   bounds_check: bool = True) -> CompileResult:
    parsed = (parser or NovaParser()).parse(source)
    semantic = SemanticAnalyzer().analyze(parsed.ast) if parsed.ok else None
    ir = None
    if semantic is not None and semantic.ok:
        ir = IRGenerator(semantic, bounds_check).generate(parsed.ast)
    return CompileResult(parsed, semantic, ir)


def save_outputs(result: CompileResult, folder: Path, name: str) -> List[Path]:
    """Write <name>.ast.json (types included), .symbols.json and .semantic.json,
    and for a correct program also <name>.tac and <name>.dot.

    Old files of the same name are removed first, so the folder never shows the
    result of an earlier version of the program.
    """
    folder.mkdir(parents=True, exist_ok=True)
    paths = [folder / f"{name}.{kind}.json" for kind in ("ast", "symbols", "semantic")]
    code_paths = [folder / f"{name}.tac", folder / f"{name}.dot"]
    for path in paths + code_paths:
        path.unlink(missing_ok=True)
    if result.semantic is None:
        return []
    data = [TypedASTVisitor(result.semantic).to_dict(result.parse.ast),
            result.semantic.table.to_dict(),
            result.semantic.report_dict()]
    for path, content in zip(paths, data):
        path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if result.ir is not None:
        for path, text in zip(code_paths, (result.ir.listing(), to_dot(result.ir))):
            path.write_text(text, encoding="utf-8")
        paths += code_paths
    return paths


# ---------------------------------------------------------------- printing
def _print_table(headings, rows):
    widths = [max(len(str(x)) for x in column) for column in zip(headings, *rows)]
    line = "+".join("-" * (w + 2) for w in widths)
    for number, row in enumerate([headings, *rows]):
        print("|".join(f" {str(cell):<{w}} " for cell, w in zip(row, widths)))
        if number == 0:
            print(line)


def print_symbols(table: SymbolTable):
    for scope in table.all_scopes():
        if not scope.symbols:
            continue
        print(f"\n[{scope.path}]  level {scope.level}")
        _print_table(("name", "kind", "type", "details", "line", "uses"),
                     [(s.name, s.kind, s.type, s.details, s.line, s.uses) for s in scope.symbols.values()])


def print_checks(result: SemanticResult):
    print()
    _print_table(("line", "col", "rule", "code", "expected", "found", "status"),
                 [(c.line, c.column, c.rule, c.code, c.expected, c.found, c.status) for c in result.checks])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Compile a NovaScript+ file to three-address code and a CFG")
    ap.add_argument("source", help="NovaScript+ source file (.ns)")
    ap.add_argument("--symbols", action="store_true", help="print the symbol tables")
    ap.add_argument("--types", action="store_true", help="print the type-check report")
    ap.add_argument("--tac", action="store_true", help="print the three-address code")
    ap.add_argument("--run", action="store_true", help="execute the three-address code")
    ap.add_argument("--no-bounds-check", action="store_true", help="no run-time array checks")
    ap.add_argument("-d", "--out-dir", help="folder for the output files (default: output/)")
    args = ap.parse_args(argv)

    path = Path(args.source)
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        print(f"Cannot read {path}: {error}", file=sys.stderr)
        return 2

    result = compile_source(source, bounds_check=not args.no_bounds_check)
    out_dir = Path(args.out_dir) if args.out_dir else Path(__file__).resolve().parent / "output"
    written = save_outputs(result, out_dir, path.stem)

    if result.semantic is None:
        for error in result.parse.errors:
            print(error)
        print(f"\nFAILED before semantic analysis: {len(result.parse.lex_errors)} lexical and "
              f"{len(result.parse.syntax_errors)} syntax error(s).")
        return 1

    semantic = result.semantic
    for diagnostic in semantic.diagnostics:
        print(diagnostic)
    if args.symbols:
        print_symbols(semantic.table)
    if args.types:
        print_checks(semantic)
    verdict = "PASSED" if semantic.ok else "FAILED"
    print(f"\nSemantic analysis {verdict}: {len(semantic.errors)} error(s), "
          f"{len(semantic.warnings)} warning(s), {len(semantic.checks)} check(s).")
    if result.ir is not None:
        if args.tac:
            print("\n" + result.ir.listing(), end="")
        print(f"Code generation: {len(result.ir.code)} instructions, "
              f"{len(build_blocks(result.ir))} basic blocks.")
    print("Written: " + ", ".join(p.name for p in written))
    if args.run and result.ir is not None:
        print("\n--- run ---")
        try:
            vm.run(result.ir, write=print)
        except (vm.VMError, EOFError) as error:
            print(f"Run-time error: {error}", file=sys.stderr)
            return 1
    return 0 if semantic.ok else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):          # Persian text on a Windows console
        sys.stdout.reconfigure(errors="replace")
    sys.exit(main())
