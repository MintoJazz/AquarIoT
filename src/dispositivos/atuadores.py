from .base import Dispositivo


class Atuador(Dispositivo):
    """Especialização de Dispositivo para elementos acionáveis (saídas)."""

    def ligar(self):
        self.definir_estado(True)

    def desligar(self):
        self.definir_estado(False)

    def definir_estado(self, estado):
        raise NotImplementedError("A subclasse deve implementar definir_estado().")

    @property
    def estado(self):
        raise NotImplementedError("A subclasse deve implementar a propriedade estado.")


class AtuadorDigital(Atuador):
    """Atuador binário (liga/desliga) sobre conexão digital (ex.: relés, LEDs)."""

    def __init__(self, nome, conexao, logica_invertida=False):
        super().__init__(nome, conexao)
        self.logica_invertida = logica_invertida
        self._estado = None

    @property
    def estado(self):
        if self._estado is None:
            valor_fisico = bool(self.conexao.ler())
            return (not valor_fisico) if self.logica_invertida else valor_fisico
        return self._estado

    def definir_estado(self, estado):
        novo_estado = bool(estado)
        if self._estado == novo_estado:
            return
        sinal = (not novo_estado) if self.logica_invertida else novo_estado
        self.conexao.escrever(1 if sinal else 0)
        self._estado = novo_estado
