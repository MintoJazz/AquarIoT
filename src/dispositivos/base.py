class Dispositivo:
    """Classe base para dispositivos físicos que operam sobre uma conexão."""

    def __init__(self, nome, conexao):
        self.nome = nome
        self.conexao = conexao

    def __repr__(self):
        return f"<{self.__class__.__name__} nome='{self.nome}' pino={self.conexao.pino}>"
