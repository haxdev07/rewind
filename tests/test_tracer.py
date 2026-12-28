import pathlib
import tempfile
import unittest

from rewind import trace_file
from rewind.summary import show

EXAMPLE = pathlib.Path(__file__).parent.parent / "examples" / "buggy_cart.py"


def run(source, **options):
    with tempfile.TemporaryDirectory() as folder:
        path = pathlib.Path(folder) / "script.py"
        path.write_text(source)
        return trace_file(path, **options)


def values(data, name):
    return [c["value"] for c in data["changes"].values() if c["name"] == name]


class TracerTest(unittest.TestCase):
    def test_cause_chain_reaches_the_bug(self):
        changes = trace_file(EXAMPLE)["changes"]
        last = max(i for i, c in changes.items() if c["name"] == "total")
        queue, lines = [last], set()
        while queue:
            change = changes[queue.pop()]
            lines.add(change["line"])
            queue.extend(change["causes"])
        self.assertIn(2, lines)
        self.assertEqual(changes[last]["value"], "-3150")

    def test_keeps_latest_steps_and_old_constants(self):
        data = run("LIMIT = 7\ndef f(x):\n    y = x\n    return y\n"
                   "for i in range(1000):\n    f(i)\nlast = i\n", max_steps=50)
        self.assertEqual(len(data["steps"]), 50)
        self.assertGreater(data["dropped"], 0)
        self.assertEqual(values(data, "last"), ["999"])
        self.assertEqual(values(data, "LIMIT"), ["7"])
        self.assertLess(len(data["changes"]), 120)
        ids = data["changes"].keys()
        self.assertTrue(all(set(c["causes"]) <= ids for c in data["changes"].values()))

    def test_exit_and_interrupt_still_report(self):
        data = run("import sys\na = 1\nsys.exit(3)\n")
        self.assertEqual(data["error"], "SystemExit: 3")
        self.assertEqual(values(data, "a"), ["1"])
        data = run("a = 1\nraise KeyboardInterrupt\n")
        self.assertEqual(data["error"], "stopped with Ctrl+C")

    def test_script_arguments(self):
        data = run("import sys\nfirst = sys.argv[1]\n", args=["hi"])
        self.assertEqual(values(data, "first"), ["'hi'"])

    def test_arrays_are_summarised(self):
        class Fake:
            shape, dtype = (720, 1280, 3), "uint8"

        self.assertEqual(show(Fake()), "Fake (720, 1280, 3) uint8")
        self.assertTrue(show(list(range(100))).startswith("list(len=100)"))


if __name__ == "__main__":
    unittest.main()
