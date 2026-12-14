import unittest
from pathlib import Path
from mini16 import Mini16Error, Machine, assemble, run_source

class Mini16Tests(unittest.TestCase):
    def test_add_and_output(self):
        m = run_source('LDI R1, 7\nLDI R2, 5\nADD R3, R1, R2\nOUT R3, 0\nHALT')
        self.assertEqual(m.outputs, [(0, 12)])
        self.assertEqual(m.reg[3], 12)

    def test_count_loop(self):
        path = Path('count.m16') if Path('count.m16').exists() else Path('examples/count.m16')
        with path.open() as f: m = run_source(f.read())
        self.assertEqual([v for p, v in m.outputs], [1, 2, 3, 4, 5])

    def test_store_load(self):
        m = run_source('LDI R1, 42\nSTORE R1, 0x20\nLOAD R2, 0x20\nHALT')
        self.assertEqual(m.memory[0x20], 42); self.assertEqual(m.reg[2], 42)

    def test_add_wraps(self):
        m = run_source('LDI R1, 255\nLDI R2, 1\nADD R3, R1, R2\nHALT')
        self.assertEqual(m.reg[3], 256)

    def test_sub_borrow_flag(self):
        m = Machine(assemble('LDI R1, 1\nLDI R2, 2\nSUB R3, R1, R2\nHALT')); m.run()
        self.assertEqual(m.reg[3], 0xFFFF); self.assertTrue(m.flags['C'])

    def test_logic(self):
        m = run_source('LDI R1, 0xF0\nLDI R2, 0x0F\nXOR R3, R1, R2\nHALT')
        self.assertEqual(m.reg[3], 0xFF)

    def test_not(self):
        m = run_source('LDI R1, 0\nNOT R2, R1\nHALT'); self.assertEqual(m.reg[2], 0xFFFF)

    def test_jump_not_taken(self):
        m = run_source('LDI R1, 1\nCMP R1, R1\nJZ SKIP\nLDI R2, 9\nSKIP:\nHALT')
        self.assertEqual(m.reg[2], 0)

    def test_input(self):
        m = run_source('IN R1, 3\nOUT R1, 0\nHALT', {3: 77}); self.assertEqual(m.outputs, [(0, 77)])

    def test_encoding(self):
        self.assertEqual(assemble('ADD R3, R1, R2')[0], 0x2312)

    def test_bad_register(self):
        with self.assertRaisesRegex(Mini16Error, 'invalid register R8'): assemble('LDI R8, 10')

    def test_bad_immediate(self):
        with self.assertRaisesRegex(Mini16Error, 'immediate value out of range'): assemble('LDI R1, 300')

    def test_bad_memory_address(self):
        with self.assertRaisesRegex(Mini16Error, 'memory address out of range'): assemble('LOAD R1, 0x100')

    def test_missing_label(self):
        with self.assertRaisesRegex(Mini16Error, 'undefined label MISSING'): assemble('JMP MISSING')

if __name__ == '__main__': unittest.main()
