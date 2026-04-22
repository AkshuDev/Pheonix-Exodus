from datetime import datetime
import random

class RegisterAllocator_x86_64:
    """Simple allocator for register pool."""
    def __init__(self, bits:int=64):
        prefix = "%r"
        if bits == 64:
            pass
        elif bits == 32:
            prefix = "%e"
        else:
            prefix = "%"
        self.available = [f"{prefix}ax", f"{prefix}cx", f"{prefix}dx", f"{prefix}si", f"{prefix}di"]
        if bits == 64:
            self.available.extend(["%r8", "%r9", "%r10", "%r11"])
        self.map = {}

    def get_register(self, var_name):
        if var_name in self.map:
            return self.map[var_name]
        if not self.available:
            raise RuntimeError("No registers left in pool (registers exhausted).")
        reg = self.available.pop(0)
        self.map[var_name] = reg
        return reg

class ASMGenerator_x86_64:
    def __init__(self, ir_instructions, entry_point:str="__global", bits:int=64):
        self.ir = ir_instructions
        self.reg_alloc = RegisterAllocator_x86_64(bits=bits)
        self.entry = entry_point
        self.native_bits = bits
        self.native_regprefix = "%r"
        if bits == 64:
            pass
        elif bits == 32:
            self.native_regprefix = "%e"
        elif bits == 16:
            self.native_regprefix = "%"
        else:
            raise TypeError(f"Unknown bits: {bits}")
            
        self.cur_func = ""
        self.func_ended = True
        self.func_params = []
        self.vars = {}
        self.stack_loc = 0
        self.param_count = 0
            
    def register_var(self, var_name:str, var_type:str, value=None):
        if self.get_var(var_name) != None: return None
        if not self.vars.get(self.cur_func, None):
            self.vars[self.cur_func] = {}
        self.vars[self.cur_func][var_name] = {"value": value, "initialized": True if value else False, "type": var_type, "loc": self.stack_loc}
        self.stack_loc += 8
    
    def get_var(self, var_name:str):
        if not self.vars.get(self.cur_func, None): return None
        if not self.vars[self.cur_func].get(var_name, None): return None
        return self.vars[self.cur_func][var_name]
    
    def get_param_reg(self, idx:int):
        regs = ["ax", "di", "si", "cx", "dx"]
        out = []
        for r in regs:
            out.append(self.native_regprefix + r)
        if idx >= len(out): return None
        return out[idx]
            
    def set_var_from_reg(self, var_name:str, reg:str):
        v = self.get_var(var_name)
        if not v: return f"// Unknown variable: {var_name}"
        if not v.get("loc", None): return f"// Corrupted variable: {var_name}"
        return f"\tmov [{self.native_regprefix}bp - {v["loc"]}], {reg}"
            
    def register_param(self, param:str, param_type:str, idx:int=0):
        self.register_var(param, param_type)
        reg = self.get_param_reg(idx)
        return self.set_var_from_reg(param, f"{reg}")
        
    def generate_metadata(self):
        magic = "0x" + "".join(random.choice("0123456789ABCDEF") for _ in range(8))
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return [
            "// pheonix assembly (native) (PAC syntax)",
            f"// generated: {timestamp}",
            f"// magicStamp: {magic}",
            "",
        ]
        
    def generate_func(self, func:str, alloc:int=8):
        prefix = self.native_regprefix
        if self.vars.get(self.cur_func, None): self.vars.pop(self.cur_func)
        self.cur_func = func
        self.func_ended = False
        self.vars[func] = {}
        self.param_count = 0
        self.stack_loc = 0
        return "\n".join([
            f".func {func}:",
            f"\tpush {prefix}bp",
            f"\tmov {prefix}bp, {prefix}sp",
            f"\tsub {prefix}sp, {alloc}"
        ])
        
    def end_func(self):
        prefix = self.native_regprefix
        self.func_ended = True
        self.cur_func = ""
        return "\n".join([
            f"\tpop {prefix}bp",
            f"\tmov {prefix}sp, {prefix}bp",
            "\tret",
            ".endfunc"
        ])

    def generate_header(self):
        return "\n".join([
            ":section .text",
            f"\t:global {self.entry}"
        ])

    def generate_footer(self):
        return ""
        
    def inject_compiler_funcs64(self):
        return """
.func __runtime:

    // ========================
    // MEMORY
    // ========================
    mem_alloc:
        // rax = size
        // returns rax = ptr
        ret

    mem_free:
        // rax = ptr
        ret

    inc_ref:
        // rax = obj
        ret

    dec_ref:
        // rax = obj
        ret

    gc_collect:
        ret

    // ========================
    // OBJECT CREATION
    // ========================
    new_int:
        // rax = value
        call __runtime.mem_alloc
        ret

    new_str:
        ret

    new_bool:
        ret

    new_none:
        ret

    new_list:
        ret

    // ========================
    // VARIABLES
    // ========================
    set_local:
        // rax = frame
        // rbx = slot
        // rcx = value
        ret

    get_local:
        // rax = frame
        // rbx = slot
        ret

    // ========================
    // ARITHMETIC
    // ========================
    add:
        // rax = a, rbx = b
        ret

    sub:
        ret

    mul:
        ret

    div:
        ret

    // ========================
    // COMPARISON
    // ========================
    cmp_eq:
        ret

    cmp_lt:
        ret

    cmp_gt:
        ret

    // ========================
    // CONTROL FLOW
    // ========================
    is_true:
        ret

    // ========================
    // FUNCTION CALLS
    // ========================
    call:
        ret

    ret_val:
        ret

    // ========================
    // OBJECT MODEL
    // ========================
    get_attr:
        ret

    set_attr:
        ret

.endfunc
"""

    def translate_instruction(self, instr):
        op = instr.op.lower()
        args = instr.args
        target = instr.target

        if op == "load_const":
            if self.get_var(target) == None:
                self.register_var(target, "int")
            reg = self.reg_alloc.get_register(args[0])
            out = f"\tmov {reg}, {args[0]}\n"
            return out + self.set_var_from_reg(target, reg)

        elif op.startswith("binary_"):
            operation = op.replace("binary_", "").lower()
            src1_reg = self.reg_alloc.get_register(args[0])
            src2_reg = self.reg_alloc.get_register(args[1])
            out = f"{operation} {src1_reg}, {src2_reg}\n"
            if self.get_var(target) == None:
                self.register_var(target, "int")
            return out + self.set_var_from_reg(target, src1_reg)

        elif op == "move":
            src_reg = self.reg_alloc.get_register(args[0])
            dest_reg = self.reg_alloc.get_register(target)
            return f"\tmov {dest_reg}, {src_reg}"

        elif op == "call":
            return f"\tcall ${args[0]}"

        elif op == "return":
            if self.func_ended: return f"// Function {self.cur_func} already ended!"
            return self.end_func()
            
        elif op == "func_start":
            out = ""
            if self.func_ended == False:
                out = self.end_func() + "\n"
            return out + self.generate_func(args[0])
            
        elif op == "func_end":
            if self.func_ended: return f"// Function {self.cur_func} already ended!"
            return self.end_func()
            
        elif op == "param":
            self.param_count += 1
            self.register_param(args[0], "int", self.param_count)
            return f"\t// Parameter {args[0]} registered!"
        else:
            return f"// Unrecognized operation: {op}"

    def generate(self):
        output = []
        output.extend(self.generate_metadata())
        output.append(self.generate_header())
        if self.native_bits == 64:
            output.append(self.inject_compiler_funcs64())
        
        for instr in self.ir:
            if self.cur_func == "" and instr.op.lower() != "func_start":
                output.append(self.generate_func("__global"))
            translated = self.translate_instruction(instr)
            output.append(translated)
            
        if not self.func_ended: output.append(self.end_func())
        output.append(self.generate_footer())
        return "\n".join(output)