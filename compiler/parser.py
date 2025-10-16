import ast

class PythonParser:
    def __init__(self, source_code: str):
        self.source = source_code
        self.tree = ast.parse(source_code)
    
    def get_ast(self):
        return self.tree