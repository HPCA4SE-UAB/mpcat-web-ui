import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "public" / "python"))
from machine import Machine, MachineError


def sample_config():
    return {
        "memory": {"counter": 0},
        "processors": [
            {"name": "P0", "program": "R0 = counter\nR0 = R0 + 1\ncounter = R0\nHALT"},
            {"name": "P1", "program": "R0 = counter\nR0 = R0 + 2\ncounter = R0\nHALT"},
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
                {"name": "writer", "program": "R0 = 9\nvalue = R0\nHALT"},
                {"name": "reader", "program": "R1 = value\nHALT"},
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
            "processors": [{"name": "P0", "program": "R8 = value\nHALT"}],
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
            Machine({"value": 0}, [{"name": "P0", "program": "HALT\nR0 = value"}])

    def test_snapshot_reports_source_line_after_blank_and_comment_lines(self):
        machine = Machine(
            {"value": 0},
            [{"name": "P0", "program": "; comment\n\nR0 = R0 + 1\nHALT"}],
        )
        self.assertEqual(machine.snapshot()["processors"][0]["nextLine"], 3)
        machine.step(0)
        self.assertEqual(machine.snapshot()["processors"][0]["nextLine"], 4)

    def test_assignment_syntax_reads_writes_and_computes(self):
        machine = Machine(
            {"counter": 4},
            [{
                "name": "P0",
                "program": "R0 = counter\nR1 = R0 + 3\nR0 = R1 - 2\ncounter = R0\nHALT",
            }],
        )
        for _ in range(4):
            machine.step(0)
        snapshot = machine.snapshot()
        self.assertEqual(snapshot["memory"]["counter"], 5)
        self.assertEqual(snapshot["processors"][0]["registers"]["R0"], 5)
        self.assertEqual(snapshot["processors"][0]["registers"]["R1"], 7)

    def test_register_assignment_accepts_integer_literal(self):
        machine = Machine({"cell": 0}, [{"name": "P0", "program": "R0 = -12\ncell = R0\nHALT"}])
        machine.step(0)
        machine.step(0)
        self.assertEqual(machine.snapshot()["memory"]["cell"], -12)

    def test_memory_assignment_requires_register_source(self):
        with self.assertRaisesRegex(MachineError, "registro invalido"):
            Machine({"cell": 0}, [{"name": "P0", "program": "cell = 5\nHALT"}])

    def test_legacy_mnemonic_syntax_is_rejected(self):
        with self.assertRaisesRegex(MachineError, "asignacion"):
            Machine({"cell": 0}, [{"name": "P0", "program": "LOAD R0, cell\nHALT"}])

    def test_register_names_are_reserved_for_memory(self):
        with self.assertRaisesRegex(MachineError, "registro reservado"):
            Machine({"R0": 0}, [{"name": "P0", "program": "HALT"}])

    def test_out_of_range_register_shaped_memory_name_is_rejected(self):
        with self.assertRaisesRegex(MachineError, "formato de registro reservado"):
            Machine({"R8": 0}, [{"name": "P0", "program": "HALT"}])


if __name__ == "__main__":
    unittest.main()
