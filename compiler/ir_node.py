class IRNode:
    def __init__(self, op, args=None, target=None):
        self.op = op
        self.args = args or []
        self.target = target

    def __repr__(self):
        return f"{self.op} {', '.join(map(str, self.args))} -> {self.target}"