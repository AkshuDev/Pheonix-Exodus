import ast
from .ir_node import IRNode

class IRBuilder(ast.NodeVisitor):
    def __init__(self):
        self.instructions = []
        self.temp_index = 0

    def new_temp(self):
        t = f"t{self.temp_index}"
        self.temp_index += 1
        return t

    def build(self, node):
        self.visit(node)
        return self.instructions

    def visit_Module(self, node):
        for stmt in node.body:
            self.visit(stmt)

    def visit_Expr(self, node):
        self.visit(node.value)

    def visit_Assign(self, node):
        value = self.visit(node.value)
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.instructions.append(IRNode("MOVE", [value], target.id))

    def visit_Name(self, node):
        return node.id

    def visit_Constant(self, node):
        temp = self.new_temp()
        self.instructions.append(IRNode("LOAD_CONST", [node.value], temp))
        return temp

    def visit_BinOp(self, node):
        left = self.visit(node.left)
        right = self.visit(node.right)
        op = type(node.op).__name__.upper()
        temp = self.new_temp()
        self.instructions.append(IRNode(f"BINARY_{op}", [left, right], temp))
        return temp

    def visit_UnaryOp(self, node):
        operand = self.visit(node.operand)
        op = type(node.op).__name__.upper()
        temp = self.new_temp()
        self.instructions.append(IRNode(f"UNARY_{op}", [operand], temp))
        return temp

    def visit_Compare(self, node):
        left = self.visit(node.left)
        right = self.visit(node.comparators[0])
        op = type(node.ops[0]).__name__.upper()
        temp = self.new_temp()
        self.instructions.append(IRNode(f"COMPARE_{op}", [left, right], temp))
        return temp

    def visit_Call(self, node):
        args = [self.visit(arg) for arg in node.args]
        func = node.func.id if isinstance(node.func, ast.Name) else None
        temp = self.new_temp()
        self.instructions.append(IRNode("CALL", [func] + args, temp))
        return temp

    def visit_Return(self, node):
        value = self.visit(node.value) if node.value else None
        self.instructions.append(IRNode("RETURN", [value], None))

    def visit_If(self, node):
        cond = self.visit(node.test)
        label_else = f"L{self.temp_index}"
        label_end = f"L{self.temp_index + 1}"
        self.temp_index += 2

        self.instructions.append(IRNode("JUMP_IF_FALSE", [cond], label_else))
        for stmt in node.body:
            self.visit(stmt)
        self.instructions.append(IRNode("JUMP", [], label_end))
        self.instructions.append(IRNode("LABEL", [], label_else))

        for stmt in node.orelse:
            self.visit(stmt)
        self.instructions.append(IRNode("LABEL", [], label_end))

    def visit_While(self, node):
        label_start = f"L{self.temp_index}"
        label_end = f"L{self.temp_index + 1}"
        self.temp_index += 2

        self.instructions.append(IRNode("LABEL", [], label_start))
        cond = self.visit(node.test)
        self.instructions.append(IRNode("JUMP_IF_FALSE", [cond], label_end))

        for stmt in node.body:
            self.visit(stmt)

        self.instructions.append(IRNode("JUMP", [], label_start))
        self.instructions.append(IRNode("LABEL", [], label_end))
        
    def visit_AugAssign(self, node):
        target = self.visit(node.target)
        value = self.visit(node.value)
        op = type(node.op).__name__.upper()
        temp = self.new_temp()
        self.instructions.append(IRNode(f"BINARY_{op}", [target, value], temp))
        self.instructions.append(IRNode("MOVE", [temp], target))

    def visit_FunctionDef(self, node):
        self.instructions.append(IRNode("FUNC_START", [node.name], None))
        for arg in node.args.args:
            self.instructions.append(IRNode("PARAM", [arg.arg], None))
        for stmt in node.body:
            self.visit(stmt)
        self.instructions.append(IRNode("FUNC_END", [node.name], None))

    def visit_For(self, node):
        iter_obj = self.visit(node.iter)
        loop_var = node.target.id

        label_start = f"L{self.temp_index}"
        label_end = f"L{self.temp_index + 1}"
        self.temp_index += 2

        self.instructions.append(IRNode("ITER_INIT", [iter_obj], loop_var))
        self.instructions.append(IRNode("LABEL", [], label_start))

        cond_temp = self.new_temp()
        self.instructions.append(IRNode("ITER_HASNEXT", [loop_var], cond_temp))
        self.instructions.append(IRNode("JUMP_IF_FALSE", [cond_temp], label_end))

        next_temp = self.new_temp()
        self.instructions.append(IRNode("ITER_NEXT", [loop_var], next_temp))
        self.instructions.append(IRNode("MOVE", [next_temp], loop_var))

        for stmt in node.body:
            self.visit(stmt)

        self.instructions.append(IRNode("JUMP", [], label_start))
        self.instructions.append(IRNode("LABEL", [], label_end))

    def visit_Break(self, node):
        self.instructions.append(IRNode("BREAK", [], None))

    def visit_Continue(self, node):
        self.instructions.append(IRNode("CONTINUE", [], None))

    def visit_BoolOp(self, node):
        left = self.visit(node.values[0])
        for value in node.values[1:]:
            right = self.visit(value)
            op = type(node.op).__name__.upper()
            temp = self.new_temp()
            self.instructions.append(IRNode(f"BOOL_{op}", [left, right], temp))
            left = temp
        return left

    def visit_List(self, node):
        elements = [self.visit(el) for el in node.elts]
        temp = self.new_temp()
        self.instructions.append(IRNode("BUILD_LIST", elements, temp))
        return temp

    def visit_Dict(self, node):
        keys = [self.visit(k) for k in node.keys]
        values = [self.visit(v) for v in node.values]
        temp = self.new_temp()
        self.instructions.append(IRNode("BUILD_DICT", keys + values, temp))
        return temp

    def generic_visit(self, node):
        super().generic_visit(node)
        
    def visit_Tuple(self, node):
        elements = [self.visit(el) for el in node.elts]
        temp = self.new_temp()
        self.instructions.append(IRNode("BUILD_TUPLE", elements, temp))
        return temp

    def visit_Subscript(self, node):
        value = self.visit(node.value)
        index = self.visit(node.slice)
        temp = self.new_temp()
        self.instructions.append(IRNode("GET_ITEM", [value, index], temp))
        return temp

    def visit_Slice(self, node):
        lower = self.visit(node.lower) if node.lower else None
        upper = self.visit(node.upper) if node.upper else None
        step = self.visit(node.step) if node.step else None
        temp = self.new_temp()
        self.instructions.append(IRNode("BUILD_SLICE", [lower, upper, step], temp))
        return temp

    def visit_Attribute(self, node):
        value = self.visit(node.value)
        temp = self.new_temp()
        self.instructions.append(IRNode("GET_ATTR", [value, node.attr], temp))
        return temp

    def visit_Lambda(self, node):
        name = f"lambda_{self.temp_index}"
        self.temp_index += 1
        self.instructions.append(IRNode("FUNC_START", [name], None))
        for arg in node.args.args:
            self.instructions.append(IRNode("PARAM", [arg.arg], None))
        result = self.visit(node.body)
        self.instructions.append(IRNode("RETURN", [result], None))
        self.instructions.append(IRNode("FUNC_END", [name], None))
        return name

    def visit_ListComp(self, node):
        temp_list = self.new_temp()
        self.instructions.append(IRNode("BUILD_LIST", [], temp_list))

        gen = node.generators[0]
        iter_obj = self.visit(gen.iter)
        loop_var = gen.target.id

        label_start = f"L{self.temp_index}"
        label_end = f"L{self.temp_index + 1}"
        self.temp_index += 2

        self.instructions.append(IRNode("ITER_INIT", [iter_obj], loop_var))
        self.instructions.append(IRNode("LABEL", [], label_start))

        cond_temp = self.new_temp()
        self.instructions.append(IRNode("ITER_HASNEXT", [loop_var], cond_temp))
        self.instructions.append(IRNode("JUMP_IF_FALSE", [cond_temp], label_end))

        next_temp = self.new_temp()
        self.instructions.append(IRNode("ITER_NEXT", [loop_var], next_temp))
        self.instructions.append(IRNode("MOVE", [next_temp], loop_var))

        if gen.ifs:
            for cond in gen.ifs:
                cond_val = self.visit(cond)
                skip_label = f"L{self.temp_index}"
                self.temp_index += 1
                self.instructions.append(IRNode("JUMP_IF_FALSE", [cond_val], skip_label))

        value = self.visit(node.elt)
        self.instructions.append(IRNode("LIST_APPEND", [temp_list, value], None))

        if gen.ifs:
            self.instructions.append(IRNode("LABEL", [], skip_label))

        self.instructions.append(IRNode("JUMP", [], label_start))
        self.instructions.append(IRNode("LABEL", [], label_end))

        return temp_list

    def visit_Pass(self, node):
        self.instructions.append(IRNode("NOP", [], None))