from json import load

from ntptime import settime

from sets import Wifi

print("--- Iniciando BOOT.PY ---")

try:
    with open('sets.json', 'r') as arq:
        dados = load(arq)
    
    print("Conectando ao Wi-Fi...")
    conexao = Wifi(dados["login"], dados["senha"])
    
    if conexao:
        print(f"Conectado! IP: {conexao.ifconfig()[0]}")
        
        print("Sincronizando relógio...")
        try:
            settime()
            print("Hora atualizada!")
        except OSError as e:
            print(f"Erro no settime: {e}")
    else:
        print("Falha na conexão Wi-Fi.")

except OSError:
    print("ERRO: Arquivo sets.json não encontrado!")