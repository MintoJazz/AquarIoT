from .adc import ConexaoADC
from .base import ConexaoBase
from .gpio import ConexaoGPIO
from .onewire_conn import ConexaoOneWire

TIPOS_CONEXAO = {
    "gpio": ConexaoGPIO,
    "adc": ConexaoADC,
    "onewire": ConexaoOneWire,
}


def criar_conexao(tipo, **params):
    """Instancia polimorficamente uma conexão a partir do seu tipo registrado."""
    classe = TIPOS_CONEXAO.get(tipo.lower())
    if classe is None:
        raise ValueError(f"Tipo de conexão desconhecido: '{tipo}'")
    return classe(**params)


__all__ = [
    "ConexaoBase",
    "ConexaoGPIO",
    "ConexaoADC",
    "ConexaoOneWire",
    "TIPOS_CONEXAO",
    "criar_conexao",
]
