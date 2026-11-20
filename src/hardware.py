import json

from conexoes import criar_conexao
from dispositivos import criar_dispositivo


class HardwareManager:
    """Carrega e gerencia sensores e atuadores definidos em configuração JSON."""

    def __init__(self, config):
        self.atuadores = {}
        self.sensores = {}

        for nome, spec in config.get("atuadores", {}).items(): self.atuadores[nome] = self._montar_dispositivo(nome, spec)
        for nome, spec in config.get("sensores", {}).items(): self.sensores[nome] = self._montar_dispositivo(nome, spec)

    def _montar_dispositivo(self, nome, spec):
        conexao_cfg = dict(spec["conexao"])
        tipo_conexao = conexao_cfg.pop("tipo")
        conexao = criar_conexao(tipo_conexao, **conexao_cfg)
        params = spec.get("params", {})
        return criar_dispositivo(nome, spec["modelo"], conexao, **params)

    def ler_sensores(self):
        return {nome: sensor.ler() for nome, sensor in self.sensores.items()}

    def atualizar_atuadores(self, estados):
        for nome, atuador in self.atuadores.items():
            if nome in estados: atuador.definir_estado(estados[nome])


def carregar_hardware(caminho="hardware.json"):
    with open(caminho, "r") as arq: config = json.load(arq)
    return HardwareManager(config)
