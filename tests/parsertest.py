import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from compiler.parser import PythonParser
from compiler.ir_builder import IRBuilder
from compiler.asm_generator import ASMGenerator_x86_64

code = """
def print(h):
    return h + 1
x=print(5)
"""

parser = PythonParser(code)
builder = IRBuilder()
builder.build(parser.get_ast())
print(builder.instructions)

vasm = ASMGenerator_x86_64(builder.instructions)
print(vasm.generate())