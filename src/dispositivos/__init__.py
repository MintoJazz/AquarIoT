from .atuadores import Atuador, AtuadorDigital
from .base import Dispositivo
from .sensores import Sensor, SensorLuminosidadeLDR, SensorTemperaturaDS18X20

TIPOS_DISPOSITIVO = {
    "atuador_digital": AtuadorDigital,
    "ds18x20": SensorTemperaturaDS18X20,
    "ldr": SensorLuminosidadeLDR,
}


def criar_dispositivo(nome, modelo, conexao, **params):
    """Instancia polimorficamente um dispositivo a partir do seu modelo registrado."""
    classe = TIPOS_DISPOSITIVO.get(modelo.lower())
    if classe is None:
        raise ValueError(f"Modelo de dispositivo desconhecido: '{modelo}'")
    return classe(nome, conexao, **params)


__all__ = [
    "Dispositivo",
    "Atuador",
    "AtuadorDigital",
    "Sensor",
    "SensorTemperaturaDS18X20",
    "SensorLuminosidadeLDR",
    "TIPOS_DISPOSITIVO",
    "criar_dispositivo",
]
