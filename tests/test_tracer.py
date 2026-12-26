import pathlib
import unittest

from rewind import trace_file

EXAMPLE = pathlib.Path(__file__).parent.parent / "examples" / "buggy_cart.py"


class TracerTest(unittest.TestCase):
    def test_cause_chain_reaches_the_bug(self):
        data = trace_file(EXAMPLE)
        changes = data["changes"]
        last_total = [c for c in changes if c["name"] == "total"][-1]
        queue, lines = [last_total], set()
        while queue:
            change = queue.pop()
            lines.add(change["line"])
            queue.extend(changes[i] for i in change["causes"])
        self.assertIn(2, lines)
        self.assertEqual(last_total["value"], "-3150")


if __name__ == "__main__":
    unittest.main()
