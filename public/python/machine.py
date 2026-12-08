import json
import re
from dataclasses import dataclass


class MachineError(ValueError):
    """Raised when a machine configuration or execution step is invalid."""


REGISTER_COUNT = 8
MAX_PROCESSORS = 32
NAME_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
INTEGER_PATTERN = re.compile(r"^-?\d+$")
REGISTER_PATTERN = re.compile(r"^R(\d+)$", re.IGNORECASE)
ARITHMETIC_PATTERN = re.compile(r"^(.+?)\s*([+-])\s*(.+)$")


@dataclass(frozen=True)
class Instruction:
    operation: str
    operands: tuple
    line: int
    source: str


def parse_program(source, memory_addresses, processor_name):
    if not isinstance(source, str):
        raise MachineError(f"{processor_name}: el programa debe ser texto.")

    instructions = []
    halted = False
    for line_number, raw_line in enumerate(source.splitlines(), start=1):
        line = raw_line.split(";", 1)[0].strip()
        if not line:
            continue
        if halted:
            raise MachineError(
                f"{processor_name}, linea {line_number}: no puede haber instrucciones despues de HALT."
            )

        if line.upper() == "HALT":
            instruction = Instruction("HALT", (), line_number, line)
            halted = True
        else:
            instruction = _parse_assignment(
                line, memory_addresses, processor_name, line_number
            )

        instructions.append(instruction)

    if not halted:
        raise MachineError(f"{processor_name}: el programa debe terminar con HALT.")
    return instructions


def _parse_assignment(line, memory_addresses, processor_name, line_number):
    if line.count("=") != 1:
        raise MachineError(
            f"{processor_name}, linea {line_number}: sintaxis de asignacion: usa registro = expresion, "
            "direccion = registro o HALT."
        )

    destination, expression = (part.strip() for part in line.split("=", 1))
    if not destination or not expression:
        raise MachineError(
            f"{processor_name}, linea {line_number}: falta el destino o la expresion de asignacion."
        )

    if REGISTER_PATTERN.fullmatch(destination):
        destination = _register(destination, processor_name, line_number)
        arithmetic = ARITHMETIC_PATTERN.fullmatch(expression)
        if arithmetic:
            left = _value_operand(arithmetic.group(1).strip(), processor_name, line_number)
            right = _value_operand(arithmetic.group(3).strip(), processor_name, line_number)
            operation = "ADD" if arithmetic.group(2) == "+" else "SUB"
            return Instruction(
                operation,
                (destination, left, right),
                line_number,
                line,
            )

        if INTEGER_PATTERN.fullmatch(expression):
            return Instruction(
                "ASSIGN", (destination, int(expression)), line_number, line
            )
        if REGISTER_PATTERN.fullmatch(expression):
            source = _register(expression, processor_name, line_number)
            return Instruction(
                "ASSIGN", (destination, source), line_number, line
            )
        if NAME_PATTERN.fullmatch(expression):
            _address(expression, memory_addresses, processor_name, line_number)
            return Instruction(
                "LOAD", (destination, expression), line_number, line
            )
        raise MachineError(
            f"{processor_name}, linea {line_number}: expresion no valida '{expression}'."
        )

    _address(destination, memory_addresses, processor_name, line_number)
    source = _register(expression, processor_name, line_number)
    return Instruction("STORE", (destination, source), line_number, line)


def _register(value, processor_name, line_number):
    match = REGISTER_PATTERN.fullmatch(value)
    if not match or int(match.group(1)) >= REGISTER_COUNT:
        raise MachineError(
            f"{processor_name}, linea {line_number}: registro invalido '{value}'; usa R0-R7."
        )
    return f"R{int(match.group(1))}"


def _address(value, memory_addresses, processor_name, line_number):
    if not NAME_PATTERN.fullmatch(value):
        raise MachineError(
            f"{processor_name}, linea {line_number}: direccion invalida '{value}'."
        )
    register_match = REGISTER_PATTERN.fullmatch(value)
    if register_match:
        raise MachineError(
            f"{processor_name}, linea {line_number}: '{value}' tiene formato de registro; "
            "usa otro nombre para la direccion de memoria."
        )
    if value not in memory_addresses:
        raise MachineError(
            f"{processor_name}, linea {line_number}: la direccion '{value}' no esta inicializada."
        )


def _value_operand(value, processor_name, line_number):
    if INTEGER_PATTERN.fullmatch(value):
        return int(value)
    if REGISTER_PATTERN.fullmatch(value):
        return _register(value, processor_name, line_number)
    raise MachineError(
        f"{processor_name}, linea {line_number}: operando aritmetico invalido '{value}'; "
        "usa un registro o un entero."
    )


class Machine:
    def __init__(self, memory, processors):
        if not isinstance(memory, dict):
            raise MachineError("La memoria debe ser un objeto JSON de direccion a valor entero.")
        if not isinstance(processors, list) or not 1 <= len(processors) <= MAX_PROCESSORS:
            raise MachineError(f"El sistema debe tener entre 1 y {MAX_PROCESSORS} procesadores.")

        validated_memory = {}
        for address, value in memory.items():
            if not isinstance(address, str) or not NAME_PATTERN.fullmatch(address):
                raise MachineError(f"Direccion de memoria invalida: '{address}'.")
            if REGISTER_PATTERN.fullmatch(address):
                raise MachineError(
                    f"'{address}' tiene formato de registro reservado; usa otro nombre para la memoria."
                )
            if isinstance(value, bool) or not isinstance(value, int):
                raise MachineError(f"El valor inicial de '{address}' debe ser un entero.")
            validated_memory[address] = value

        validated_processors = []
        names = set()
        for index, config in enumerate(processors):
            if not isinstance(config, dict):
                raise MachineError(f"El procesador {index} debe ser un objeto.")
            name = config.get("name", f"P{index}")
            if not isinstance(name, str) or not NAME_PATTERN.fullmatch(name):
                raise MachineError(f"Nombre de procesador invalido en el indice {index}.")
            if name in names:
                raise MachineError(f"El nombre de procesador '{name}' esta repetido.")
            names.add(name)
            program = parse_program(config.get("program"), validated_memory, name)
            validated_processors.append(
                {
                    "name": name,
                    "program": program,
                    "pc": 0,
                    "registers": [0] * REGISTER_COUNT,
                    "halted": False,
                }
            )

        self.memory = validated_memory
        self.processors = validated_processors
        self.steps = 0

    @classmethod
    def from_json(cls, source):
        try:
            config = json.loads(source)
        except (TypeError, json.JSONDecodeError) as error:
            raise MachineError(f"JSON no valido: {error}.") from error
        if not isinstance(config, dict):
            raise MachineError("La configuracion debe ser un objeto JSON.")
        return cls(config.get("memory"), config.get("processors"))

    def step(self, processor_index):
        if isinstance(processor_index, bool) or not isinstance(processor_index, int):
            raise MachineError("El indice de procesador debe ser un entero.")
        if processor_index < 0 or processor_index >= len(self.processors):
            raise MachineError(f"No existe el procesador con indice {processor_index}.")

        processor = self.processors[processor_index]
        if processor["halted"]:
            raise MachineError(f"{processor['name']} ya ha terminado.")

        instruction = processor["program"][processor["pc"]]
        operation, operands = instruction.operation, instruction.operands
        registers = processor["registers"]

        if operation == "LOAD":
            register, address = operands
            value = self.memory[address]
            registers[int(register[1:])] = value
        elif operation == "STORE":
            address, register = operands
            value = registers[int(register[1:])]
            self.memory[address] = value
        elif operation == "ADD":
            destination, left, right = operands
            value = self._read_operand(left, registers) + self._read_operand(right, registers)
            registers[int(destination[1:])] = value
        elif operation == "SUB":
            destination, left, right = operands
            value = self._read_operand(left, registers) - self._read_operand(right, registers)
            registers[int(destination[1:])] = value
        elif operation == "ASSIGN":
            destination, source = operands
            registers[int(destination[1:])] = self._read_operand(source, registers)
        elif operation == "HALT":
            processor["halted"] = True

        processor["pc"] += 1
        self.steps += 1
        return self.snapshot()

    @staticmethod
    def _read_operand(operand, registers):
        if isinstance(operand, int):
            return operand
        return registers[int(operand[1:])]

    def snapshot(self):
        return {
            "memory": dict(self.memory),
            "processors": [
                {
                    "name": processor["name"],
                    "pc": processor["pc"],
                    "registers": {
                        f"R{index}": value
                        for index, value in enumerate(processor["registers"])
                    },
                    "halted": processor["halted"],
                    "nextInstruction": (
                        None
                        if processor["halted"]
                        else processor["program"][processor["pc"]].source
                    ),
                    "nextLine": (
                        None
                        if processor["halted"]
                        else processor["program"][processor["pc"]].line
                    ),
                }
                for processor in self.processors
            ],
            "steps": self.steps,
            "finished": all(processor["halted"] for processor in self.processors),
        }

    def snapshot_json(self):
        return json.dumps(self.snapshot())
