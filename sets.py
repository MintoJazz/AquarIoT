from network import WLAN, STA_IF
from time import ticks_ms, sleep_ms

######################################################################################
""" FUNÇÃO WIFI """

def Wifi(login,senha):
    wifi = WLAN(STA_IF)
    wifi.active(True)
    if not wifi.isconnected():
        wifi.connect(login,senha)
        tentativas = 0
        while not wifi.isconnected() and tentativas < 10:
            sleep_ms(1000)
            tentativas += 1
    return wifi if wifi.isconnected() else None

######################################################################################
""" RETA NUMÉRICA """

class RETA:
    conf = False
    def __init__(self,x,y):
        self.h0 = x
        self.h23 = (x + 23 * 60) % (24 * 60) 
        self.inicio = x
        self.fim = y
        self.deslocamento = (24 * 60 - self.h0) % (24 * 60)
        self.conf = True
        self.periodo = self.valor(y)
        self.conf = False

    def valor(self,x):
        return (x + self.deslocamento) % (24 * 60)
