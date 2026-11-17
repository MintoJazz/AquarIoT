from umqtt.simple import MQTTClient


class MQTTBase:
    def __init__(self, client_id, broker, topicos_sub):
        self.client_id = client_id
        self.broker = broker
        self.topicos_sub = topicos_sub
        
        self.client = MQTTClient(self.client_id, self.broker)
        self.client.set_callback(self._callback_interno)

    def processar_mensagem(self, topico, mensagem):
        raise NotImplementedError("A classe filha deve implementar o processar_mensagem!")

    def _callback_interno(self, topic, msg):
        topico_str = topic.decode('utf-8')
        msg_str = msg.decode('utf-8')
        self.processar_mensagem(topico_str, msg_str)

    def conectar_e_inscrever(self):
        print(f"[{self.client_id}] Conectando ao broker {self.broker}...")
        self.client.connect()
        print("Conectado!")
        
        for topico in self.topicos_sub:
            self.client.subscribe(topico.encode('utf-8'))
            print(f"Inscrito em: {topico}")

    def publicar(self, topico, mensagem):
        self.client.publish(topico.encode('utf-8'), mensagem.encode('utf-8'))

    def checar_mensagens(self):
        self.client.check_msg()