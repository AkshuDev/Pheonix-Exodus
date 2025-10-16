import ast
from .ir_node import IRNode

class IRBuilder(ast.NodeVisitor):
    def __init__(self):
        self.instructions = []

    def visit_Assign(self, node):
        # e.g. x = 5
        target = node.targets[0].id
        value = node.value.n if isinstance(node.value, ast.Constant) else None
        self.instructions.append(IRNode('LOAD_CONST', [value], target))
    
    def visit_BinOp(self, node):
        # e.g. a + b
        left = self.visit(node.left)
        right = self.visit(node.right)
        op = type(node.op).__name__.upper()
        temp = f"t{len(self.instructions)}"
        self.instructions.append(IRNode(f'BINARY_{op}', [left, right], temp))
        return temp