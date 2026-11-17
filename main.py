from machine import Pin, ADC
from sets import Wifi, RETA
from umqtt.simple import MQTTClient
from ds18x20 import DS18X20
from onewire import OneWire
from time import ticks_ms, localtime, mktime
from json import load, dump, dumps
from ntptime import settime

####################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################
""" CALLBACK """

with open('sets.json','r') as arq:
    dados = load(arq)

sub_geral = dados['topgeral'] + 'sub/'
pub_geral = dados['topgeral'] + 'pub/'

def process(tpc,msg):
    global client, dados, sub_geral, pub_geral

    topic = tpc.decode().replace(sub_geral,'').split('/')
    message = msg.decode()

    if topic[0] == 'set' and dados[topic[1]][topic[2]] != message:
        dados[topic[1]][topic[2]] = eval(message) if topic[2] == 'hour' else (message if topic[2] == 'state' and message == 'auto' else int(message))
        with open('sets.json','w') as arq:
            dump(dados,arq)

    elif topic[0] == 'status':
        pub_stat = pub_geral + (f'status/{topic[1]}/{message}' if message != 'all' else 'status/all')
        client.publish(pub_stat.encode(),(str(dados[message]) if message != 'all' else dados.dumps()).encode())

####################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################
""" VARTIÁVEIS AUXILIARES E PINOS""" 

futuro = [ticks_ms(),ticks_ms()]

ppf = ['plant','fish','pump','heater']

gpio = []

for i in range(0,6):
    gpio.append(Pin(dados['pinos'][i],Pin.OUT if i <= 3 else Pin.IN))

rd = DS18X20(OneWire(gpio[4]))
ins = rd.scan()

ldr = ADC(gpio[5])
ldr.atten(ADC.ATTN_11DB)

luz_preset = [1,1.75,2.5]

reads = {
    "temperature"   : 0,
    "light"         : 0
}

####################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################
""" WIFI, HORA E MQTT """

Wifi(dados["login"],dados["senha"])

settime()
data = localtime(mktime(localtime()) + -3*3600)
tempo = data[3] * 60 + data[4]
reta = []

for i in range(0,3): reta.append(RETA(dados[ppf[i]]['hour'][0],dados[ppf[i]]['hour'][1]))

client = MQTTClient(dados['usuario'],dados['broker'])
client.set_callback(process)
client.connect()
for i in dados["topSubs"]:
    print(sub_geral + i)
    client.subscribe((sub_geral + i).encode())

while True:
    client.check_msg()

    ####################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################
    """ LEITURAS E ATUALIZAÇÕES """

    if ticks_ms() > futuro[0]:
        data = localtime(mktime(localtime()) + -3*3600)
        tempo = data[3] * 60 + data[4]
        rd.convert_temp()
        reads['temperature'] = rd.read_temp(ins[0])
        reads['light'] = round((ldr.read()/4095) * 3.3,2)
        print(reads['light'])
        client.publish((pub_geral + 'temp').encode(),dumps(reads).encode())
        futuro[0] = ticks_ms() + dados['update']

    ####################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################
    """ LÓGICAS DE ATIVAÇÃO E PROCESSAMENTO"""

    """ AQUECEDOR - CONTROLE """

    if reads['temperature'] - dados['heater']['hs'] < dados['heater']['setpoint']:
        dados['heater']['state'] = False
    if reads['temperature'] + dados['heater']['hs'] > dados['heater']['setpoint']:
        dados['heater']['state'] = True

    """ HORÁRIOS """

    for i in range(0,3): dados[ppf[i]]['state'] = dados[ppf[i]]['mood'] if dados[ppf[i]]['mood'] != 'auto' else (True if reta[i].valor(tempo) <= reta[i].periodo else False)

    """ LUZ EXTERNA - ALERTA"""

    if reads['light'] <= luz_preset[dados['lumni']['preset']] and ticks_ms() > futuro[1]:
        client.publish((pub_geral + 'lumni/light').encode(),'alert'.encode())
        futuro[1] = ticks_ms() + (dados['lumni']['alert'] * 60000)


    ####################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################################
    """ ATIVAÇÕES """  

    for i in range(0,4):
        if gpio[i].value() != dados[ppf[i]]['state']:
            gpio[i].value(dados[ppf[i]]['state'])