import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "public" / "python"))
from machine import Machine, MachineError


def sample_config():
    return {
        "memory": {"counter": 0},
        "processors": [
            {"name": "P0", "program": "LOAD R0, counter\nADD R0, R0, 1\nSTORE counter, R0\nHALT"},
            {"name": "P1", "program": "LOAD R0, counter\nADD R0, R0, 2\nSTORE counter, R0\nHALT"},
        ],
    }


class MachineTests(unittest.TestCase):
    def test_manual_interleaving_exposes_lost_update(self):
        machine = Machine.from_json(__import__("json").dumps(sample_config()))
        for index in (0, 1, 0, 1, 0, 1):
            machine.step(index)
        self.assertEqual(machine.snapshot()["memory"], {"counter": 2})

    def test_store_is_visible_to_a_later_load(self):
        config = {
            "memory": {"value": 0},
            "processors": [
                {"name": "writer", "program": "ADD R0, R0, 9\nSTORE value, R0\nHALT"},
                {"name": "reader", "program": "LOAD R1, value\nHALT"},
            ],
        }
        machine = Machine(**config)
        machine.step(0)
        machine.step(0)
        machine.step(1)
        self.assertEqual(machine.snapshot()["processors"][1]["registers"]["R1"], 9)

    def test_invalid_program_is_rejected_before_machine_creation(self):
        config = {
            "memory": {"value": 0},
            "processors": [{"name": "P0", "program": "LOAD R8, value\nHALT"}],
        }
        with self.assertRaisesRegex(MachineError, "R0-R7"):
            Machine(**config)

    def test_halted_processor_cannot_advance_again(self):
        machine = Machine({"value": 1}, [{"name": "P0", "program": "HALT"}])
        machine.step(0)
        with self.assertRaisesRegex(MachineError, "ya ha terminado"):
            machine.step(0)
        self.assertEqual(machine.snapshot()["steps"], 1)

    def test_instruction_after_halt_is_rejected(self):
        with self.assertRaisesRegex(MachineError, "despues de HALT"):
            Machine({"value": 0}, [{"name": "P0", "program": "HALT\nLOAD R0, value"}])

    def test_snapshot_reports_source_line_after_blank_and_comment_lines(self):
        machine = Machine(
            {"value": 0},
            [{"name": "P0", "program": "; comment\n\nADD R0, R0, 1\nHALT"}],
        )
        self.assertEqual(machine.snapshot()["processors"][0]["nextLine"], 3)
        machine.step(0)
        self.assertEqual(machine.snapshot()["processors"][0]["nextLine"], 4)


if __name__ == "__main__":
    unittest.main()
