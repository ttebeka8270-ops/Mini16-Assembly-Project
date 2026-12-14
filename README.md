# Mini16 Assembly (M16ASM)

Mini16 is a small educational 16-bit assembly language with an assembler and simulator. It demonstrates registers, arithmetic, logic, memory, branches, input/output, labels, flags, and fixed-size instruction encoding.

## Requirements

Python 3.10 or newer. No external packages are required.

## Run a program

```bash
python mini16.py examples/add.m16
python mini16.py examples/count.m16
python mini16.py examples/memory.m16
```

The simulator prints values written to output port 0 and the final register state.

## Run the automated tests

```bash
python -m unittest -v
```

The test suite contains 14 tests covering normal behavior and edge cases: arithmetic, wraparound, borrow flags, logic, NOT, branches, input, memory, encoding, invalid registers, invalid immediates, invalid addresses, and missing labels.

## Language summary

- 16-bit words; arithmetic results wrap modulo 65,536.
- Eight registers: `R0` through `R7`.
- 256 memory words: addresses `0x00` through `0xFF`.
- Labels end with `:` and comments begin with `;`.
- Instructions are case-insensitive.
- Flags: `Z` (zero), `N` (negative/high bit), and `C` (carry/borrow).

Supported instructions: `NOP`, `LDI`, `ADD`, `SUB`, `AND`, `OR`, `XOR`, `NOT`, `LOAD`, `STORE`, `JMP`, `JZ`, `CMP`, `IN`, `OUT`, and `HALT`.

## Two required demonstrations

### Example 1: addition

Input program: `LDI R1, 7; LDI R2, 5; ADD R3, R1, R2; OUT R3, 0; HALT`

Expected result: output `12`; final `R3 = 12`.

Actual result: output `12`; final `R3 = 12`.

### Example 2: counting loop

Input program: `examples/count.m16`, which uses a label, `CMP`, `JZ`, `JMP`, and repeated arithmetic.

Expected result: output `1, 2, 3, 4, 5`.

Actual result: output `1, 2, 3, 4, 5`; final `R1 = 5` and `R2 = 5`.

An additional memory demonstration is included in `examples/memory.m16`: it stores 42 at address `0x20`, loads it into `R2`, and outputs 42.

## Repository contents

- `mini16.py` — assembler, instruction encoder, simulator, and command-line runner.
- `examples/` — demonstration programs.
- `test_mini16.py` — automated tests.
- `REPORT.md` — project report draft.
- `PRESENTATION.md` — five-slide presentation content.
- `VIDEO_SCRIPT.md` — script and timing for the five-minute demonstration video.

## Limitations and future work

The current version has no assembler directives, stack, subroutine instructions, debugger UI, or file-based input ports. Future work could add `CALL`/`RET`, breakpoints and single-stepping, signed-number syntax, and a graphical memory/register view.

## Acknowledgments

The language specification and instruction set were based on the group's Part I design document. No external code or packages were used.
