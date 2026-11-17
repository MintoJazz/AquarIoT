import json
from time import localtime, mktime, ticks_ms

from ds18x20 import DS18X20
from machine import ADC, Pin
from onewire import OneWire

from sets import RETA
from src.mqtt import MQTTAquario

print("--- Iniciando MAIN.PY ---")

####################################################################################################
""" CONFIGURAÇÕES E MQTT """
####################################################################################################

with open('sets.json', 'r') as arq:
    dados = json.load(arq)

# Inicializa o cliente MQTT com a classe especializada do AquarIoT
topicos_completos = [dados['topgeral'] + 'sub/' + t for t in dados["topSubs"]]
mqtt = MQTTAquario(
    client_id=dados['usuario'],
    broker=dados['broker'],
    topicos_sub=topicos_completos
)

mqtt.conectar_e_inscrever()

####################################################################################################
""" VARIÁVEIS AUXILIARES E PINOS """
####################################################################################################

futuro = [ticks_ms(), ticks_ms()]
ppf = ['plant', 'fish', 'pump', 'heater']
gpio = []

# Configura os GPIOs: Pinos 0 a 3 são saída (atuadores), o resto é entrada (sensores)
for index, pino in enumerate(dados['pinos']): 
    gpio.append(Pin(pino, Pin.OUT if index <= 3 else Pin.IN))

# Configura o sensor de temperatura DS18X20 (usa o quinto pino da lista de GPIOs)
rd = DS18X20(OneWire(gpio[4]))
ins = rd.scan()

# Configura o sensor de luminosidade LDR (usa o sexto pino)
ldr = ADC(gpio[5])
ldr.atten(ADC.ATTN_11DB)
luz_preset = [1, 1.75, 2.5]

reads = {
    "temperature": 0,
    "light": 0
}

####################################################################################################
""" LÓGICA DE HORÁRIOS INICIAL """
####################################################################################################

data = localtime(mktime(localtime()) + -3*3600)
tempo = data[3] * 60 + data[4]
reta = []

for i in range(3): 
    reta.append(RETA(dados[ppf[i]]['hour'][0], dados[ppf[i]]['hour'][1]))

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
        
        rd.convert_temp()
        reads['temperature'] = rd.read_temp(ins[0])
        reads['light'] = round((ldr.read()/4095) * 3.3, 2)
        
        print(reads['light'])
        
        mqtt.publicar(dados['topgeral'] + 'pub/' + 'temp', json.dumps(reads))
        futuro[0] = ticks_ms() + dados['update']

    """ LÓGICAS DE ATIVAÇÃO E PROCESSAMENTO """
    
    # AQUECEDOR - CONTROLE
    if reads['temperature'] - dados['heater']['hs'] < dados['heater']['setpoint']:
        dados['heater']['state'] = False
    if reads['temperature'] + dados['heater']['hs'] > dados['heater']['setpoint']:
        dados['heater']['state'] = True

    # HORÁRIOS (Luz de Planta, Luz de Peixe, Bomba)
    for i in range(3): 
        dados[ppf[i]]['state'] = dados[ppf[i]]['mood'] if dados[ppf[i]]['mood'] != 'auto' else (True if reta[i].valor(tempo) <= reta[i].periodo else False)

    # LUZ EXTERNA - ALERTA
    if reads['light'] <= luz_preset[dados['lumni']['preset']] and ticks_ms() > futuro[1]:
        mqtt.publicar(dados['topgeral'] + 'pub/' + 'lumni/light', 'alert')
        futuro[1] = ticks_ms() + (dados['lumni']['alert'] * 60000)

    """ ATIVAÇÕES DE HARDWARE """  
    for i in range(4): 
        if gpio[i].value() != dados[ppf[i]]['state']: 
            gpio[i].value(dados[ppf[i]]['state'])