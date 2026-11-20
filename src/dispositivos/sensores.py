from ds18x20 import DS18X20

from .base import Dispositivo


class Sensor(Dispositivo):
    """Especialização de Dispositivo para leitura de grandezas físicas."""

    def ler(self):
        raise NotImplementedError("A subclasse deve implementar ler().")


class SensorTemperaturaDS18X20(Sensor):
    """Sensor de temperatura DS18X20 operando sobre ConexaoOneWire."""

    def __init__(self, nome, conexao, indice=0):
        super().__init__(nome, conexao)
        self.indice = indice
        self._ds = DS18X20(conexao.barramento)
        self._roms = self._ds.scan()

    def ler(self):
        if not self._roms:
            self._roms = self._ds.scan()
        if not self._roms or self.indice >= len(self._roms):
            return None
        self._ds.convert_temp()
        return self._ds.read_temp(self._roms[self.indice])


class SensorLuminosidadeLDR(Sensor):
    """Sensor de luminosidade LDR operando sobre ConexaoADC."""

    def __init__(self, nome, conexao, resolucao=4095, tensao_ref=3.3, casas_decimais=2):
        super().__init__(nome, conexao)
        self.resolucao = resolucao
        self.tensao_ref = tensao_ref
        self.casas_decimais = casas_decimais

    def ler(self):
        bruto = self.conexao.ler()
        return round((bruto / self.resolucao) * self.tensao_ref, self.casas_decimais)
