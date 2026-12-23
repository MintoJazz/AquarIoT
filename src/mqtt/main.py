from umqtt.simple import MQTTClient


class MQTTBase:
    def __init__(self, client_id, broker, topicos_sub, observadores=None):
        self.client_id = client_id
        self.broker = broker
        self.topicos_sub = topicos_sub
        self._observadores = {}

        if observadores:
            self.inscrever_varios(observadores)

        self.client = MQTTClient(self.client_id, self.broker)
        self.client.set_callback(self._callback_interno)

    def inscrever(self, evento, observador):
        lista = self._observadores.setdefault(evento, [])
        if observador not in lista:
            lista.append(observador)

    def inscrever_varios(self, mapa_observadores):
        """Registra um dicionário {padrao_evento: callback_ou_lista}."""
        for evento, obs in mapa_observadores.items():
            if isinstance(obs, (list, tuple)):
                for item in obs:
                    self.inscrever(evento, item)
            else:
                self.inscrever(evento, obs)

    def desinscrever(self, evento, observador):
        if evento in self._observadores and observador in self._observadores[evento]:
            self._observadores[evento].remove(observador)
            if not self._observadores[evento]:
                del self._observadores[evento]

    def notificar(self, evento, dados_evento):
        for padrao, observadores in list(self._observadores.items()):
            if self._combina_evento(padrao, evento):
                for obs in list(observadores):
                    if hasattr(obs, "atualizar"):
                        obs.atualizar(evento, dados_evento)
                    else:
                        obs(evento, dados_evento)

    @staticmethod
    def _combina_evento(padrao, evento):
        if padrao == "*" or padrao == evento:
            return True
        partes_p = padrao.split("/")
        partes_e = evento.split("/")
        if len(partes_p) != len(partes_e):
            return False
        for p, e in zip(partes_p, partes_e):
            if p != "*" and p != e:
                return False
        return True

    def processar_mensagem(self, topico, mensagem):
        raise NotImplementedError("A classe filha deve implementar o processar_mensagem!")

    def _callback_interno(self, topic, msg):
        topico_str = topic.decode("utf-8")
        msg_str = msg.decode("utf-8")
        self.processar_mensagem(topico_str, msg_str)

    def conectar_e_inscrever(self):
        print(f"[{self.client_id}] Conectando ao broker {self.broker}...")
        self.client.connect()
        print("Conectado!")

        for topico in self.topicos_sub:
            self.client.subscribe(topico.encode("utf-8"))
            print(f"Inscrito em: {topico}")

    def publicar(self, topico, mensagem):
        self.client.publish(topico.encode("utf-8"), mensagem.encode("utf-8"))

    def checar_mensagens(self):
        self.client.check_msg()
