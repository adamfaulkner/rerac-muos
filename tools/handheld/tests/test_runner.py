"""Negative CPU probes must distinguish an ISA trap from a broken harness."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cpu import expected_sigill


class FaultEvidence(unittest.TestCase):
    def test_sigill_requires_started_probe(self):
        self.assertTrue(expected_sigill(132, "lse-probe-start\nlse-sigill\n"))
        self.assertTrue(expected_sigill(255, "lse-probe-start\nproot info: pid 7: terminated with signal 4\n"))
        self.assertFalse(expected_sigill(132, "missing dynamic loader"))

    def test_missing_library_is_not_an_isa_rejection(self):
        self.assertFalse(expected_sigill(255, "error loading libc.so.6"))
        self.assertFalse(expected_sigill(255, "lse-probe-start\nother failure"))
        self.assertFalse(expected_sigill(132, "lse-probe-start\n"))

    def test_executed_lse_is_rejected_even_with_later_error(self):
        self.assertFalse(expected_sigill(132, "lse-probe-start\nlse-wrongly-executed\n"))
