import sys
import types
import unittest
from pathlib import Path


def _instalar_mocks_micropython():
    """Registra módulos falsos de MicroPython para permitir testes em CPython."""
    machine_mod = types.ModuleType("machine")

    class FakePin:
        OUT = 1
        IN = 0
        PULL_UP = 2
        PULL_DOWN = 3

        def __init__(self, pino, modo=None, pull=None):
            self.pino = pino
            self.modo = modo
            self.pull = pull
            self._valor = 0
            self.escritas = []

        def value(self, val=None):
            if val is None:
                return self._valor
            self._valor = val
            self.escritas.append(val)

    class FakeADC:
        ATTN_0DB = 0
        ATTN_2_5DB = 1
        ATTN_6DB = 2
        ATTN_11DB = 3
        valor_padrao = 2048

        def __init__(self, pin):
            self.pin = pin
            self.atenuacao = None
            self.leitura = self.valor_padrao

        def atten(self, val):
            self.atenuacao = val

        def read(self):
            return self.leitura

    machine_mod.Pin = FakePin
    machine_mod.ADC = FakeADC

    onewire_mod = types.ModuleType("onewire")

    class FakeOneWire:
        roms_padrao = [bytearray(b"\x28\x01\x02\x03\x04\x05\x06\x07")]

        def __init__(self, pin):
            self.pin = pin
            self._roms = list(self.roms_padrao)

        def scan(self):
            return list(self._roms)

    onewire_mod.OneWire = FakeOneWire

    ds18x20_mod = types.ModuleType("ds18x20")

    class FakeDS18X20:
        temperatura_padrao = 26.5

        def __init__(self, ow):
            self.ow = ow
            self.convert_chamado = 0
            self.temperatura = self.temperatura_padrao

        def scan(self):
            return self.ow.scan()

        def convert_temp(self):
            self.convert_chamado += 1

        def read_temp(self, rom):
            return self.temperatura

    ds18x20_mod.DS18X20 = FakeDS18X20

    sys.modules["machine"] = machine_mod
    sys.modules["onewire"] = onewire_mod
    sys.modules["ds18x20"] = ds18x20_mod


_instalar_mocks_micropython()

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from conexoes import (  # noqa: E402
    TIPOS_CONEXAO,
    ConexaoADC,
    ConexaoBase,
    ConexaoGPIO,
    ConexaoOneWire,
    criar_conexao,
)
from dispositivos import (  # noqa: E402
    TIPOS_DISPOSITIVO,
    Atuador,
    AtuadorDigital,
    Dispositivo,
    Sensor,
    SensorLuminosidadeLDR,
    SensorTemperaturaDS18X20,
    criar_dispositivo,
)
from hardware import HardwareManager, carregar_hardware  # noqa: E402


class TestConexoes(unittest.TestCase):
    def test_dicionario_tipos_conexao_contem_protocolos_esperados(self):
        self.assertEqual(set(TIPOS_CONEXAO.keys()), {"gpio", "adc", "onewire"})

    def test_criar_conexao_gpio_out_e_escrita(self):
        conn = criar_conexao("gpio", pino=16, modo="OUT")
        self.assertIsInstance(conn, ConexaoGPIO)
        self.assertIsInstance(conn, ConexaoBase)
        conn.escrever(True)
        self.assertEqual(conn.ler(), 1)
        conn.escrever(False)
        self.assertEqual(conn.ler(), 0)

    def test_criar_conexao_gpio_com_pull(self):
        conn = criar_conexao("GPIO", pino=4, modo="IN", pull="UP")
        self.assertEqual(conn._pin.pull, sys.modules["machine"].Pin.PULL_UP)

    def test_criar_conexao_adc(self):
        conn = criar_conexao("adc", pino=33, atenuacao="11DB")
        self.assertIsInstance(conn, ConexaoADC)
        self.assertEqual(conn._adc.atenuacao, sys.modules["machine"].ADC.ATTN_11DB)
        self.assertEqual(conn.ler(), 2048)

    def test_criar_conexao_onewire(self):
        conn = criar_conexao("onewire", pino=13)
        self.assertIsInstance(conn, ConexaoOneWire)
        self.assertEqual(len(conn.scan()), 1)
        self.assertEqual(conn.ler(), conn.scan())

    def test_criar_conexao_tipo_invalido_lanca_erro(self):
        with self.assertRaises(ValueError):
            criar_conexao("i2c_inexistente", pino=21)

    def test_conexao_base_metodos_abstratos(self):
        base = ConexaoBase(pino=1)
        with self.assertRaises(NotImplementedError):
            base.ler()
        with self.assertRaises(NotImplementedError):
            base.escrever(1)


class TestDispositivos(unittest.TestCase):
    def test_atuador_digital_heranca_e_idempotencia(self):
        conn = criar_conexao("gpio", pino=16, modo="OUT")
        atuador = criar_dispositivo("plant", "atuador_digital", conn)
        self.assertIsInstance(atuador, Dispositivo)
        self.assertIsInstance(atuador, Atuador)
        self.assertIsInstance(atuador, AtuadorDigital)

        atuador.ligar()
        atuador.ligar()  # não deve escrever novamente no pino
        self.assertTrue(atuador.estado)
        self.assertEqual(conn._pin.escritas, [1])

        atuador.desligar()
        self.assertFalse(atuador.estado)
        self.assertEqual(conn._pin.escritas, [1, 0])

    def test_atuador_digital_logica_invertida(self):
        conn = criar_conexao("gpio", pino=19, modo="OUT")
        rele = AtuadorDigital("heater", conn, logica_invertida=True)
        rele.ligar()
        self.assertTrue(rele.estado)
        self.assertEqual(conn.ler(), 0)
        rele.desligar()
        self.assertFalse(rele.estado)
        self.assertEqual(conn.ler(), 1)

    def test_sensor_temperatura_ds18x20(self):
        conn = criar_conexao("onewire", pino=13)
        sensor = criar_dispositivo("temperature", "ds18x20", conn)
        self.assertIsInstance(sensor, Sensor)
        self.assertIsInstance(sensor, SensorTemperaturaDS18X20)
        self.assertEqual(sensor.ler(), 26.5)
        self.assertEqual(sensor._ds.convert_chamado, 1)

    def test_sensor_temperatura_sem_roms_retorna_none(self):
        conn = criar_conexao("onewire", pino=13)
        conn._barramento._roms = []
        sensor = SensorTemperaturaDS18X20("temperature", conn)
        self.assertIsNone(sensor.ler())

    def test_sensor_luminosidade_ldr(self):
        conn = criar_conexao("adc", pino=33, atenuacao="11DB")
        conn._adc.leitura = 4095
        sensor = criar_dispositivo("light", "ldr", conn, resolucao=4095, tensao_ref=3.3)
        self.assertIsInstance(sensor, Sensor)
        self.assertIsInstance(sensor, SensorLuminosidadeLDR)
        self.assertEqual(sensor.ler(), 3.3)

    def test_criar_dispositivo_modelo_invalido(self):
        conn = criar_conexao("gpio", pino=5, modo="OUT")
        with self.assertRaises(ValueError):
            criar_dispositivo("x", "desconhecido", conn)

    def test_dicionario_tipos_dispositivo(self):
        self.assertEqual(set(TIPOS_DISPOSITIVO.keys()), {"atuador_digital", "ds18x20", "ldr"})


class TestHardwareJson(unittest.TestCase):
    def test_carregar_hardware_json_real(self):
        caminho = SRC_DIR / "hardware.json"
        hw = carregar_hardware(str(caminho))
        self.assertIsInstance(hw, HardwareManager)
        self.assertEqual(set(hw.atuadores.keys()), {"plant", "fish", "pump", "heater"})
        self.assertEqual(set(hw.sensores.keys()), {"temperature", "light"})

        leituras = hw.ler_sensores()
        self.assertEqual(leituras["temperature"], 26.5)
        self.assertEqual(leituras["light"], round((2048 / 4095) * 3.3, 2))

        hw.atualizar_atuadores({"plant": True, "heater": False})
        self.assertTrue(hw.atuadores["plant"].estado)
        self.assertFalse(hw.atuadores["heater"].estado)


if __name__ == "__main__":
    unittest.main()
