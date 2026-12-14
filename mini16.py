#!/usr/bin/env python3
"""Mini16 Assembly (M16ASM): a tiny assembler and simulator."""
from dataclasses import dataclass
import re
import sys

MASK16 = 0xFFFF

class Mini16Error(Exception):
    pass

REG_RE = re.compile(r"R([0-7])$", re.I)

def parse_number(token, what="value"):
    try:
        value = int(token, 0)
    except ValueError:
        raise Mini16Error(f"invalid {what}: {token}")
    return value

def check_range(value, low, high, message):
    if not low <= value <= high:
        raise Mini16Error(message)
    return value

def register(token):
    match = REG_RE.fullmatch(token.strip())
    if not match:
        raise Mini16Error(f"invalid register {token.strip()}")
    return int(match.group(1))

def clean_lines(source):
    result = []
    for line_no, raw in enumerate(source.splitlines(), 1):
        text = raw.split(";", 1)[0].strip()
        if text:
            result.append((line_no, text))
    return result

OPCODES = {
    "NOP": 0x0, "LDI": 0x1, "ADD": 0x2, "SUB": 0x3,
    "AND": 0x4, "OR": 0x5, "XOR": 0x6, "NOT": 0x7,
    "LOAD": 0x8, "STORE": 0x9, "JMP": 0xA, "JZ": 0xB,
    "CMP": 0xC, "IN": 0xD, "OUT": 0xE, "HALT": 0xF,
}

R3 = {"ADD", "SUB", "AND", "OR", "XOR"}

def parse_operands(text):
    parts = text.split(None, 1)
    op = parts[0].upper()
    args = [] if len(parts) == 1 else [x.strip() for x in parts[1].split(",")]
    return op, args

def assemble(source):
    lines = clean_lines(source)
    labels = {}
    instructions = []
    for line_no, text in lines:
        while ":" in text:
            label, rest = text.split(":", 1)
            label = label.strip()
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", label):
                raise Mini16Error(f"invalid label: {label}")
            if label.upper() in labels:
                raise Mini16Error(f"duplicate label: {label}")
            labels[label.upper()] = len(instructions)
            text = rest.strip()
            if not text:
                break
        if text:
            instructions.append((line_no, text))

    words = []
    for line_no, text in instructions:
        op, args = parse_operands(text)
        if op not in OPCODES:
            raise Mini16Error(f"unknown instruction {op}")
        try:
            if op == "NOP" or op == "HALT":
                if args: raise Mini16Error(f"{op} takes no operands")
                word = OPCODES[op] << 12
            elif op == "LDI":
                if len(args) != 2: raise Mini16Error("LDI requires register and immediate")
                rd = register(args[0]); imm = parse_number(args[1], "immediate")
                check_range(imm, 0, 255, f"immediate value out of range: {imm}")
                word = (OPCODES[op] << 12) | (rd << 8) | imm
            elif op in R3:
                if len(args) != 3: raise Mini16Error(f"{op} requires 3 registers")
                rd, rs, rt = map(register, args)
                word = (OPCODES[op] << 12) | (rd << 8) | (rs << 4) | rt
            elif op == "NOT":
                if len(args) != 2: raise Mini16Error("NOT requires 2 registers")
                rd, rs = map(register, args)
                word = (OPCODES[op] << 12) | (rd << 8) | (rs << 4)
            elif op in {"LOAD", "STORE"}:
                if len(args) != 2: raise Mini16Error(f"{op} requires register and address")
                reg = register(args[0]); addr = parse_number(args[1], "memory address")
                check_range(addr, 0, 255, f"memory address out of range: {args[1]}")
                word = (OPCODES[op] << 12) | (reg << 8) | addr
            elif op in {"JMP", "JZ"}:
                if len(args) != 1: raise Mini16Error(f"{op} requires a label or address")
                target = args[0].upper()
                if target in labels:
                    addr = labels[target]
                else:
                    try:
                        addr = parse_number(args[0], "jump address")
                    except Mini16Error:
                        raise Mini16Error(f"undefined label {args[0]}")
                check_range(addr, 0, 255, f"jump address out of range: {args[0]}")
                condition = 0 if op == "JMP" else 1
                word = (OPCODES[op] << 12) | (condition << 8) | addr
            elif op == "CMP":
                if len(args) != 2: raise Mini16Error("CMP requires 2 registers")
                rs, rt = map(register, args)
                word = (OPCODES[op] << 12) | (rs << 4) | rt
            elif op in {"IN", "OUT"}:
                if len(args) != 2: raise Mini16Error(f"{op} requires register and port")
                reg = register(args[0]); port = parse_number(args[1], "port")
                check_range(port, 0, 255, f"port out of range: {port}")
                word = (OPCODES[op] << 12) | (reg << 8) | port
            words.append(word)
        except Mini16Error as exc:
            raise Mini16Error(f"line {line_no}: {exc}") from exc
    # Resolve labels after the first pass, with clearer errors than int().
    for i, (line_no, text) in enumerate(instructions):
        op, args = parse_operands(text)
        if op in {"JMP", "JZ"} and args and args[0].upper() in labels:
            addr = labels[args[0].upper()]
            words[i] = (words[i] & 0xFF00) | addr
        elif op in {"JMP", "JZ"} and args:
            try: parse_number(args[0], "jump address")
            except Mini16Error: raise Mini16Error(f"line {line_no}: undefined label {args[0]}")
    return words

@dataclass
class Machine:
    program: list
    inputs: dict | None = None
    max_steps: int = 10000

    def __post_init__(self):
        self.reg = [0] * 8
        self.memory = [0] * 256
        self.pc = 0
        self.flags = {"Z": False, "N": False, "C": False}
        self.inputs = self.inputs or {}
        self.outputs = []
        self.halted = False
        self.steps = 0

    def set_flags(self, result, carry=False):
        result &= MASK16
        self.flags = {"Z": result == 0, "N": bool(result & 0x8000), "C": carry}

    def run(self):
        while not self.halted:
            if self.steps >= self.max_steps: raise Mini16Error("execution limit exceeded")
            self.step()
        return self.outputs

    def step(self):
        if not 0 <= self.pc < len(self.program): raise Mini16Error(f"PC out of range: {self.pc}")
        word = self.program[self.pc]; self.pc += 1; self.steps += 1
        op = (word >> 12) & 0xF; a = (word >> 8) & 0xF; b = (word >> 4) & 0xF; c = word & 0xF; imm = word & 0xFF
        if op == 0x0: return
        if op == 0xF: self.halted = True; return
        if op == 0x1: self.reg[a] = imm; return
        if op in (0x2, 0x3, 0x4, 0x5, 0x6):
            x, y = self.reg[b], self.reg[c]
            if op == 0x2: result, carry = x + y, x + y > MASK16
            elif op == 0x3: result, carry = x - y, x < y
            elif op == 0x4: result, carry = x & y, False
            elif op == 0x5: result, carry = x | y, False
            else: result, carry = x ^ y, False
            self.reg[a] = result & MASK16; self.set_flags(result, carry); return
        if op == 0x7:
            result = (~self.reg[b]) & MASK16; self.reg[a] = result; self.set_flags(result); return
        if op == 0x8: self.reg[a] = self.memory[imm]; return
        if op == 0x9: self.memory[imm] = self.reg[a]; return
        if op == 0xA: self.pc = imm; return
        if op == 0xB:
            if self.flags["Z"]: self.pc = imm
            return
        if op == 0xC:
            x, y = self.reg[b], self.reg[c]; self.set_flags(x - y, x < y); return
        if op == 0xD: self.reg[a] = self.inputs.get(imm, 0) & MASK16; return
        if op == 0xE: self.outputs.append((imm, self.reg[a])); return
        raise Mini16Error(f"invalid opcode: {op}")

def run_source(source, inputs=None):
    machine = Machine(assemble(source), inputs=inputs)
    machine.run()
    return machine

def main(argv):
    if len(argv) != 2:
        print("Usage: python mini16.py PROGRAM.m16", file=sys.stderr); return 2
    try:
        with open(argv[1], encoding="utf-8") as f: machine = run_source(f.read())
        for port, value in machine.outputs:
            print(value if port == 0 else f"PORT {port}: {value}")
        print("Registers:", " ".join(f"R{i}={v}" for i, v in enumerate(machine.reg)))
        return 0
    except (OSError, Mini16Error) as exc:
        print(f"Error: {exc}", file=sys.stderr); return 1

if __name__ == "__main__": sys.exit(main(sys.argv))
