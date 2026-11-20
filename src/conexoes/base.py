class ConexaoBase:
    """Interface base para abstração de conexões físicas no microcontrolador."""

    def __init__(self, pino):
        self.pino = pino

    def ler(self):
        raise NotImplementedError("A subclasse deve implementar ler().")

    def escrever(self, valor):
        raise NotImplementedError("A subclasse deve implementar escrever().")

    def __repr__(self):
        return f"<{self.__class__.__name__} pino={self.pino}>"
