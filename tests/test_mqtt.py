import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path


def _instalar_mocks_mqtt():
    """Registra umqtt.simple falso para permitir testes em CPython."""
    umqtt_mod = types.ModuleType("umqtt")
    simple_mod = types.ModuleType("umqtt.simple")

    class FakeMQTTClient:
        def __init__(self, client_id, broker):
            self.client_id = client_id
            self.broker = broker
            self.callback = None
            self.conectado = False
            self.inscricoes = []
            self.publicacoes = []
            self.checks = 0

        def set_callback(self, cb):
            self.callback = cb

        def connect(self):
            self.conectado = True

        def subscribe(self, topico):
            self.inscricoes.append(topico)

        def publish(self, topico, mensagem):
            self.publicacoes.append((topico, mensagem))

        def check_msg(self):
            self.checks += 1

        def simular_mensagem(self, topico, mensagem):
            self.callback(topico.encode("utf-8"), mensagem.encode("utf-8"))

    simple_mod.MQTTClient = FakeMQTTClient
    umqtt_mod.simple = simple_mod
    sys.modules["umqtt"] = umqtt_mod
    sys.modules["umqtt.simple"] = simple_mod

    # Mocks mínimos para importar RETA de sets.py em CPython
    if "network" not in sys.modules:
        network_mod = types.ModuleType("network")
        network_mod.WLAN = object
        network_mod.STA_IF = 0
        sys.modules["network"] = network_mod

    import time as _time

    if not hasattr(_time, "ticks_ms"):
        _time.ticks_ms = lambda: 0
    if not hasattr(_time, "sleep_ms"):
        _time.sleep_ms = lambda ms: None


_instalar_mocks_mqtt()

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
for caminho in (str(SRC_DIR), str(ROOT_DIR)):
    if caminho not in sys.path:
        sys.path.insert(0, caminho)

from mqtt import MQTTAquario, MQTTBase, criar_observadores_aquario  # noqa: E402
from sets import RETA  # noqa: E402


def _dados_padrao():
    return {
        "usuario": "tester",
        "broker": "broker.local",
        "topgeral": "MintoJazz/tccAuto/",
        "plant": {"hour": [0, 480], "mood": "auto", "state": False},
        "fish": {"hour": [60, 540], "mood": "auto", "state": False},
        "pump": {"hour": [0, 1440], "mood": "auto", "state": True},
        "heater": {"state": False, "hs": 0.5, "setpoint": 25},
        "lumni": {"preset": 0, "alert": 1},
    }


class TestMQTTBaseObserver(unittest.TestCase):
    def test_inscrever_notificar_e_desinscrever_callback_e_objeto(self):
        base = MQTTBase("id", "broker", [])
        recebidos = []

        def cb(evento, info):
            recebidos.append(("fn", evento, info))

        class MeuObservador:
            def atualizar(self, evento, info):
                recebidos.append(("obj", evento, info))

        obs_obj = MeuObservador()
        base.inscrever("set/plant/hour", cb)
        base.inscrever("set/*/hour", obs_obj)
        base.notificar("set/plant/hour", {"valor": [100, 200]})

        self.assertEqual(
            recebidos,
            [
                ("fn", "set/plant/hour", {"valor": [100, 200]}),
                ("obj", "set/plant/hour", {"valor": [100, 200]}),
            ],
        )

        recebidos.clear()
        base.desinscrever("set/plant/hour", cb)
        base.notificar("set/plant/hour", {"valor": [300, 400]})
        self.assertEqual(recebidos, [("obj", "set/plant/hour", {"valor": [300, 400]})])

    def test_inscrever_varios_e_coringa_global(self):
        eventos = []

        def obs_a(ev, info):
            eventos.append(("a", ev))

        def obs_b(ev, info):
            eventos.append(("b", ev))

        base = MQTTBase(
            "id",
            "broker",
            [],
            observadores={
                "set/*/hour": [obs_a, obs_b],
                "*": lambda ev, info: eventos.append(("all", ev)),
            },
        )
        base.notificar("set/fish/hour", {})
        self.assertEqual(
            eventos,
            [("a", "set/fish/hour"), ("b", "set/fish/hour"), ("all", "set/fish/hour")],
        )


class TestMQTTAquario(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.cfg_path = os.path.join(self.tmpdir.name, "sets.json")
        self.dados = _dados_padrao()
        with open(self.cfg_path, "w") as arq:
            json.dump(self.dados, arq)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_set_atualiza_dados_compartilhado_persiste_e_notifica_observador_reta(self):
        retas = {
            nome: RETA(self.dados[nome]["hour"][0], self.dados[nome]["hour"][1])
            for nome in ("plant", "fish", "pump")
        }
        mqtt = MQTTAquario(
            client_id="tester",
            broker="broker.local",
            topicos_sub=[],
            dados=self.dados,
            observadores=criar_observadores_aquario(retas, RETA),
            arquivo_config=self.cfg_path,
        )

        mqtt.client.simular_mensagem("MintoJazz/tccAuto/sub/set/plant/hour", "[360, 1080]")

        self.assertEqual(self.dados["plant"]["hour"], [360, 1080])
        self.assertEqual(retas["plant"].inicio, 360)
        self.assertEqual(retas["plant"].fim, 1080)

        with open(self.cfg_path, "r") as arq:
            salvo = json.load(arq)
        self.assertEqual(salvo["plant"]["hour"], [360, 1080])

    def test_set_tipos_diversos_e_nao_dispara_se_valor_igual(self):
        eventos = []
        mqtt = MQTTAquario(
            client_id="tester",
            broker="broker.local",
            topicos_sub=[],
            dados=self.dados,
            observadores={"*": lambda ev, info: eventos.append((ev, info))},
            arquivo_config=self.cfg_path,
        )

        mqtt.client.simular_mensagem("MintoJazz/tccAuto/sub/set/heater/hs", "0.75")
        mqtt.client.simular_mensagem("MintoJazz/tccAuto/sub/set/heater/setpoint", "27")
        mqtt.client.simular_mensagem("MintoJazz/tccAuto/sub/set/heater/state", "true")
        mqtt.client.simular_mensagem("MintoJazz/tccAuto/sub/set/plant/mood", "auto")  # igual ao atual

        self.assertEqual(self.dados["heater"]["hs"], 0.75)
        self.assertEqual(self.dados["heater"]["setpoint"], 27)
        self.assertIs(self.dados["heater"]["state"], True)
        self.assertEqual(len(eventos), 3)
        self.assertEqual(eventos[0][0], "set/heater/hs")
        self.assertEqual(eventos[0][1]["anterior"], 0.5)
        self.assertEqual(eventos[0][1]["valor"], 0.75)

    def test_status_individual_e_all(self):
        mqtt = MQTTAquario(
            client_id="tester",
            broker="broker.local",
            topicos_sub=[],
            dados=self.dados,
            arquivo_config=self.cfg_path,
        )

        mqtt.client.simular_mensagem("MintoJazz/tccAuto/sub/status/heater", "heater")
        mqtt.client.simular_mensagem("MintoJazz/tccAuto/sub/status/heater", "all")

        self.assertEqual(len(mqtt.client.publicacoes), 2)
        self.assertEqual(mqtt.client.publicacoes[0][0], b"MintoJazz/tccAuto/pub/status/heater/heater")
        self.assertEqual(mqtt.client.publicacoes[1][0], b"MintoJazz/tccAuto/pub/status/all")
        self.assertEqual(json.loads(mqtt.client.publicacoes[1][1].decode("utf-8"))["heater"]["setpoint"], 25)

    def test_command_dispatcher_extensivel_e_topico_invalido(self):
        chamados = []
        mqtt = MQTTAquario(
            client_id="tester",
            broker="broker.local",
            topicos_sub=[],
            dados=self.dados,
            arquivo_config=self.cfg_path,
        )
        mqtt.registrar_comando("ping", lambda args, msg: chamados.append((args, msg)))

        mqtt.client.simular_mensagem("MintoJazz/tccAuto/sub/ping/esp32", "ok")
        mqtt.client.simular_mensagem("outro/prefixo/set/heater/setpoint", "30")
        mqtt.client.simular_mensagem("MintoJazz/tccAuto/sub/comando_inexistente/x", "1")

        self.assertEqual(chamados, [(["esp32"], "ok")])
        self.assertEqual(self.dados["heater"]["setpoint"], 25)


if __name__ == "__main__":
    unittest.main()
