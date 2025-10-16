from datetime import datetime
import random

class RegisterAllocator:
    """Simple allocator for G0–G15 register pool."""
    def __init__(self):
        self.available = [f"G{i}" for i in range(16)]
        self.map = {}

    def get_register(self, var_name):
        if var_name in self.map:
            return self.map[var_name]
        if not self.available:
            raise RuntimeError("No registers left in pool (G0–G15 exhausted).")
        reg = self.available.pop(0)
        self.map[var_name] = reg
        return reg


class VASMGenerator:
    def __init__(self, ir_instructions, funcs:list, func_count=1, entry_point:str="__main", bits:int=64):
        self.ir = ir_instructions
        self.func_count = func_count
        self.reg_alloc = RegisterAllocator()
        self.funcs = funcs
        self.entry = entry_point
        self.native_bits = bits
        self.native_regprefix = "q"
        if bits == 64:
            pass
        elif bits == 32:
            self.native_regprefix = "d"
        elif bits == 16:
            self.native_regprefix = "w"
        elif bits == 8:
            self.native_regprefix = "b"
        else:
            raise TypeError(f"Unknown bits: {bits}")

    def generate_metadata(self):
        magic = "0x" + "".join(random.choice("0123456789ABCDEF") for _ in range(8))
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return [
            "; phoenix virtual assembly (native) (vasm)",
            f"; generated: {timestamp}",
            f"; vsmd_magicStamp: {magic}",
            f"; func_count: {self.func_count}",
            "; reserved: 0000 0000 0000 0000",
            "",
        ]
        
    def generate_func(self, func:str, alloc:int=8):
        prefix = self.native_regprefix
        return "\n".join([
            f"{func}:",
            f"push {prefix}SF",
            f"move {prefix}SF, {prefix}SP",
            f"sub {prefix}SP, {alloc}"
        ])
        
    def end_func(self):
        prefix = self.native_regprefix
        return "\n".join([
            f"pop {prefix}SF",
            f"move {prefix}SP, {prefix}SF",
            "return",
            "endfunc"
        ])

    def generate_header(self):
        return "\n".join([
            "section .text",
            f"global {self.entry}"
        ])

    def generate_footer(self):
        return ""

    def translate_instruction(self, instr):
        op = instr.op.lower()
        args = instr.args
        target = instr.target

        if op == "load_const":
            reg = self.reg_alloc.get_register(target)
            return f"move d{reg}, !{args[0]}"

        elif op.startswith("binary_"):
            operation = op.replace("binary_", "").lower()
            src1_reg = self.reg_alloc.get_register(args[0])
            src2_reg = self.reg_alloc.get_register(args[1])
            dest_reg = self.reg_alloc.get_register(target)
            return f"{operation} {dest_reg}, {src1_reg}, {src2_reg}"

        elif op == "move":
            src_reg = self.reg_alloc.get_register(args[0])
            dest_reg = self.reg_alloc.get_register(target)
            return f"move {dest_reg}, {src_reg}"

        elif op == "call":
            return f"call {args[0]}"

        elif op == "return":
            return "ret"

        else:
            return f"; unrecognized op {op}"

    def generate(self):
        output = []
        output.extend(self.generate_metadata())
        output.append(self.generate_header())
        
        for func in self.funcs:
            output.append("\t" + self.generate_func(func))
            for instr in self.ir:
                translated = self.translate_instruction(instr)
                output.append("\t" + translated)
            output.append("\t" + self.end_func())

        output.append(self.generate_footer())
        return "\n".join(output)