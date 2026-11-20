from machine import Pin
from onewire import OneWire

from .base import ConexaoBase


class ConexaoOneWire(ConexaoBase):
    """Encapsula o barramento 1-Wire sobre um pino GPIO."""

    def __init__(self, pino):
        super().__init__(pino)
        self._barramento = OneWire(Pin(pino))

    @property
    def barramento(self):
        return self._barramento

    def scan(self):
        return self._barramento.scan()

    def ler(self):
        return self.scan()
