from machine import Pin

from .base import ConexaoBase


class ConexaoGPIO(ConexaoBase):
    """Encapsula uma conexão digital GPIO (entrada ou saída)."""

    def __init__(self, pino, modo="OUT", pull=None):
        super().__init__(pino)
        modos = {
            "OUT": Pin.OUT,
            "IN": Pin.IN,
        }
        modo_upper = modo.upper()
        modo_pin = modos.get(modo_upper)
        if modo_pin is None:
            raise ValueError(f"Modo GPIO inválido: '{modo}'")

        self.modo = modo_upper
        if pull is None:
            self._pin = Pin(pino, modo_pin)
        else:
            pulls = {
                "UP": Pin.PULL_UP,
                "DOWN": Pin.PULL_DOWN,
            }
            pull_pin = pulls.get(pull.upper())
            if pull_pin is None:
                raise ValueError(f"Configuração de pull inválida: '{pull}'")
            self._pin = Pin(pino, modo_pin, pull_pin)

    def ler(self):
        return self._pin.value()

    def escrever(self, valor):
        self._pin.value(1 if valor else 0)
