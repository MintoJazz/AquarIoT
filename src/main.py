import json
from time import localtime, mktime, ticks_ms

from hardware import carregar_hardware
from mqtt import MQTTAquario, criar_observadores_aquario
from sets import RETA

print("--- Iniciando MAIN.PY ---")

####################################################################################################
""" CONFIGURAÇÕES E HORÁRIOS INICIAIS """
####################################################################################################

with open('sets.json', 'r') as arq:
    dados = json.load(arq)

agendados = ['plant', 'fish', 'pump']
data = localtime(mktime(localtime()) + -3*3600)
tempo = data[3] * 60 + data[4]
retas = {
    nome: RETA(dados[nome]['hour'][0], dados[nome]['hour'][1])
    for nome in agendados
}

####################################################################################################
""" MQTT E OBSERVADORES """
####################################################################################################

# Inicializa o cliente MQTT com a classe especializada do AquarIoT e observadores desacoplados
topicos_completos = [dados['topgeral'] + 'sub/' + t for t in dados["topSubs"]]
mqtt = MQTTAquario(
    client_id=dados['usuario'],
    broker=dados['broker'],
    topicos_sub=topicos_completos,
    dados=dados,
    observadores=criar_observadores_aquario(retas, RETA),
)

mqtt.conectar_e_inscrever()

####################################################################################################
""" HARDWARE E VARIÁVEIS AUXILIARES """
####################################################################################################

hw = carregar_hardware('hardware.json')

futuro = [ticks_ms(), ticks_ms()]
luz_preset = [1, 1.75, 2.5]

reads = {nome: 0 for nome in hw.sensores}

####################################################################################################
""" LOOP PRINCIPAL """
####################################################################################################

while True:
    # Processa mensagens recebidas do MQTT (executa a lógica que está na classe MQTTAquario)
    mqtt.checar_mensagens()

    """ LEITURAS E ATUALIZAÇÕES """
    if ticks_ms() > futuro[0]:
        data = localtime(mktime(localtime()) + -3*3600)
        tempo = data[3] * 60 + data[4]

        reads = hw.ler_sensores()

        print(reads.get('light'))

        mqtt.publicar(dados['topgeral'] + 'pub/' + 'temp', json.dumps(reads))
        futuro[0] = ticks_ms() + dados['update']

    """ LÓGICAS DE ATIVAÇÃO E PROCESSAMENTO """

    # AQUECEDOR - CONTROLE
    temp_atual = reads.get('temperature')
    if temp_atual is not None:
        if temp_atual - dados['heater']['hs'] < dados['heater']['setpoint']: dados['heater']['state'] = False
        if temp_atual + dados['heater']['hs'] > dados['heater']['setpoint']: dados['heater']['state'] = True

    # HORÁRIOS (Luz de Planta, Luz de Peixe, Bomba)
    for nome in agendados:
        if dados[nome]['mood'] != 'auto': dados[nome]['state'] = dados[nome]['mood']
        else: dados[nome]['state'] = retas[nome].valor(tempo) <= retas[nome].periodo

    # LUZ EXTERNA - ALERTA
    luz_atual = reads.get('light')
    if luz_atual is not None and luz_atual <= luz_preset[dados['lumni']['preset']] and ticks_ms() > futuro[1]:
        mqtt.publicar(dados['topgeral'] + 'pub/' + 'lumni/light', 'alert')
        futuro[1] = ticks_ms() + (dados['lumni']['alert'] * 60000)

    """ ATIVAÇÕES DE HARDWARE """
    for nome, atuador in hw.atuadores.items():
        if nome in dados: atuador.definir_estado(dados[nome]['state'])