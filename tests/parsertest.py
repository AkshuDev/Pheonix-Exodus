import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from compiler.parser import PythonParser
from compiler.ir_builder import IRBuilder
from compiler.vasm_generator import VASMGenerator

code = """
x = 5
y = 10
result = x + y
"""

parser = PythonParser(code)
builder = IRBuilder()
builder.visit(parser.get_ast())

vasm = VASMGenerator(builder.instructions, ["__main"])
print(vasm.generate())