# AquarIoT (ESP32 + MicroPython)

Sistema de automação em MicroPython para controle de atuadores (iluminação, filtro/bomba, aquecedor) e leitura de sensores (temperatura DS18X20 e luminosidade LDR) integrado via MQTT.

## 📁 Estrutura de Arquivos

```text
├── main.py              # Loop principal, leitura de sensores e publicações MQTT
├── sets.py              # Módulo de conexão Wi-Fi e classe de cálculos de horário (RETA)
├── sets.example.json    # Modelo do arquivo de configuração (credenciais e parâmetros)
├── typings/             # Stubs locais (arquivos .pyi) para autocomplete no VS Code
└── .vscode/             # Configurações do Pylance apontando para os stubs

```

## 🛠️ 1. Configuração do Ambiente Local (VS Code)

Para desenvolver sem erros de importação e com autocompletar completo das bibliotecas do microcontrolador:

1. **Crie e ative o ambiente virtual:**

    ```bash
    python3 -m venv .venv
    source .venv/bin/activate

    ```

2. **Instale as ferramentas e os stubs nativos do ESP32:**

    ```bash
    pip install mpremote micropython-esp32-stubs

    ```

_(Nota: Os stubs para `umqtt`, `onewire` e `ds18x20` estão na pasta local `typings/` para suprir a ausência deles no PyPI)._

## ⚙️ 2. Configurando as Credenciais (sets.json)

O projeto requer um arquivo de configuração para inicializar. Nunca versione o arquivo final com suas senhas.

1. Faça uma cópia do arquivo de exemplo:

    ```bash
    cp sets.example.json sets.json

    ```

2. Abra o `sets.json` e preencha:

    - `login` e `senha`: Suas credenciais da rede Wi-Fi.
    - `usuario` e `broker`: Dados do seu servidor MQTT.
    - `pinos`: Mapeamento correto dos GPIOs (pinos) do ESP32 usados no seu circuito.

## 🚀 3. Instalação e Upload para o ESP32

Com o ESP32 conectado na USB (geralmente em `/dev/ttyACM0` ou `/dev/ttyUSB0` no Linux):

**Passo A: Instalar biblioteca MQTT na placa**
O cliente MQTT não vem no firmware padrão. Use o gerenciador de pacotes (`mip`) para baixar direto para o microcontrolador:

```bash
mpremote connect /dev/ttyACM0 mip install umqtt.simple

```

**Passo B: Enviar o código e configurações**
Copie os arquivos necessários para a raiz do ESP32:

```bash
mpremote connect /dev/ttyACM0 fs cp main.py sets.py sets.json :

```

**Passo C: Executar**
Reinicie o ESP32 e abra o terminal interativo (REPL) para ver os logs (prints) de execução:

```bash
mpremote connect /dev/ttyACM0 reset + repl

```
