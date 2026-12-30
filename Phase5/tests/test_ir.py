"""Tests of Phase 5: three-address code, basic blocks and the CFG."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import vm                                                 # noqa: E402
from cfg import build_blocks, to_dot                      # noqa: E402
from compiler import compile_source, save_outputs         # noqa: E402
from parser import NovaParser                             # noqa: E402

PARSER = NovaParser()


def compiled(source, **options):
    result = compile_source(source, PARSER, **options)
    assert result.ir is not None, result.parse.errors or result.semantic.errors
    return result.ir


def run(source, *inputs):
    answers = iter(inputs)
    return vm.run(compiled(source), read=lambda: next(answers))


def main(body, before=""):
    return run(f"{before}\nfunc main() {{ {body} }}")


class LectureForms(unittest.TestCase):
    def test_lecture_expression(self):
        ir = compiled((ROOT / "samples" / "lecture14.ns").read_text(encoding="utf-8"))
        self.assertEqual([str(q) for q in ir.code if q.op in ("*", "+")
                          or str(q).endswith(", 100, )")],
                         ["(*, 102, 103, 501)", "(+, 101, 501, 502)", "(:=, 502, 100, )"])

    def test_if_else_is_jpf_and_jp(self):
        ir = compiled("int z; func main() { if (1 > 2) { z = 1; } else { z = 2; } }")
        jpf = next(i for i, q in enumerate(ir.code, 1) if q.op == "JPF")
        jp = ir.code[ir.code[jpf - 1].a2 - 2]
        self.assertEqual(jp.op, "JP")                      # just before the else part
        self.assertGreater(jp.a1, ir.code[jpf - 1].a2)

    def test_while_jumps_back_to_the_condition(self):
        ir = compiled("int x; func main() { while (x < 10) { x = x + 1; } }")
        compare = next(i for i, q in enumerate(ir.code, 1) if q.op == "<")
        self.assertIn(f"(JP, {compare}, , )", [str(q) for q in ir.code])

    def test_no_code_for_a_wrong_program(self):
        self.assertIsNone(compile_source("func main() { x = 1; }", PARSER).ir)


class Execution(unittest.TestCase):
    def test_arithmetic_and_conversion(self):
        self.assertEqual(main("float f = 7 / 2; print(f); print(-7 / 2); print(-7 % 2); print(1 + 2.5);"),
                         ["3.0", "-3", "-1", "3.5"])

    def test_if_elif_else(self):
        source = ('func string s(int x) { if (x > 0) { return "p"; } elif (x < 0) { return "n"; } '
                  'else { return "z"; } }')
        self.assertEqual(main("print(s(5)); print(s(-5)); print(s(0));", source), ["p", "n", "z"])

    def test_loops_break_continue(self):
        body = """int i; int s; s = 0;
                  for (i = 0; i < 10; i = i + 1) { if (i == 3) { continue; } if (i == 6) { break; } s = s + i; }
                  print(s); print(i);
                  int j; j = 0;
                  while (j < 3) { int k; for (k = 0; k < 5; k = k + 1) { if (k == 2) { break; } } j = j + k; }
                  print(j);"""
        self.assertEqual(main(body), ["12", "6", "4"])

    def test_foreach_continue_and_float_items(self):
        body = """int a[3]; a[0] = 1; a[1] = 2; a[2] = 3;
                  foreach (float x in a) { if (x == 2) { continue; } print(x); }"""
        self.assertEqual(main(body), ["1.0", "3.0"])

    def test_short_circuit(self):
        before = 'func bool t() { print("called"); return true; }'
        self.assertEqual(main("print(false && t()); print(true || t());", before), ["false", "true"])
        self.assertEqual(main("print(true && t());", before), ["called", "true"])

    def test_recursion(self):
        source = """func int fact(int n) { if (n <= 1) { return 1; } return n * fact(n - 1); }
                    func int fib(int n) { if (n < 2) { return n; } return fib(n - 1) + fib(n - 2); }
                    func int ack(int m, int n) {
                        if (m == 0) { return n + 1; }
                        if (n == 0) { return ack(m - 1, 1); }
                        return ack(m - 1, ack(m, n - 1)); }"""
        self.assertEqual(main("print(fact(6)); print(fib(12)); print(ack(2, 3));", source),
                         ["720", "144", "9"])

    def test_recursion_keeps_local_arrays_and_foreach(self):
        source = """func walk(int n) {
                        int a[2]; a[0] = n; a[1] = n * 10;
                        foreach (int v in a) { if (n > 1) { walk(n - 1); } print(v); } }"""
        self.assertEqual(main("walk(2);", source), ["1", "10", "2", "1", "10", "20"])

    def test_evaluation_order_with_side_effects(self):
        before = """int g;
                    func int bump() { g = g + 1; return g; }
                    func int two(int a, int b) { return a * 10 + b; }"""
        self.assertEqual(main("g = 0; print(g + bump()); print(two(g, bump()));", before), ["1", "12"])

    def test_global_initializer_and_input(self):
        self.assertEqual(run("int g = 2 + 3; func main() { int x; input(x); print(x + g); }", "4"), ["9"])

    def test_bounds_check_at_run_time(self):
        source = "int a[3]; func main() { int i; input(i); a[i] = 1; print(a[i]); }"
        self.assertEqual(run(source, "2"), ["1"])
        for bad in ("3", "-1"):
            with self.assertRaisesRegex(vm.VMError, "out of bounds"):
                run(source, bad)
        self.assertNotIn("ERR", [q.op for q in compiled(source, bounds_check=False).code])

    def test_samples(self):
        expected = {"functions": ["5040", "15.0", "hello from NovaScript+"],
                    "loops_arrays": ["30"], "type_conversions": ["passed", "18.5"],
                    "recursion_cfg": ["1", "2", "3", "5", "13"]}
        for name, output in expected.items():
            with self.subTest(name):
                self.assertEqual(run((ROOT / "samples" / f"{name}.ns").read_text(encoding="utf-8")), output)


class ControlFlowGraph(unittest.TestCase):
    def test_every_sample(self):
        for path in sorted((ROOT / "samples").glob("*.ns")):
            result = compile_source(path.read_text(encoding="utf-8"), PARSER)
            if result.ir is None:
                continue
            with self.subTest(path.name):
                blocks = build_blocks(result.ir)
                covered = [i for b in blocks for i in range(b.first, b.last + 1)]
                self.assertEqual(covered, list(range(1, len(result.ir.code) + 1)))
                for block in blocks:                  # a jump can only be the last instruction
                    for i in range(block.first, block.last):
                        self.assertNotIn(result.ir.code[i - 1].op, ("JP", "JPF", "JPT", "HALT", "ERR"))
                dot = to_dot(result.ir, blocks)
                if shutil.which("dot"):
                    subprocess.run(["dot", "-Tsvg"], input=dot.encode(), check=True, capture_output=True)

    def test_files_are_written(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = save_outputs(compile_source('func main() { print("a\\"b"); }', PARSER), Path(folder), "p")
            self.assertEqual([p.suffix for p in paths], [".json", ".json", ".json", ".tac", ".dot"])


if __name__ == "__main__":
    unittest.main()
