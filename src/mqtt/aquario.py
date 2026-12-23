from json import dump, dumps, load, loads

from .main import MQTTBase


class MQTTAquario(MQTTBase):
    def __init__(
        self,
        client_id,
        broker,
        topicos_sub,
        dados=None,
        observadores=None,
        arquivo_config="sets.json",
    ):
        super().__init__(client_id, broker, topicos_sub, observadores=observadores)
        self.arquivo_config = arquivo_config

        if dados is not None:
            self.dados = dados
        else:
            with open(self.arquivo_config, "r") as arq:
                self.dados = load(arq)

        self.sub_geral = self.dados["topgeral"] + "sub/"
        self.pub_geral = self.dados["topgeral"] + "pub/"

        self._comandos = {
            "set": self._tratar_set,
            "status": self._tratar_status,
        }

    def registrar_comando(self, acao, handler):
        self._comandos[acao] = handler

    @staticmethod
    def _interpretar_valor(mensagem):
        try:
            return loads(mensagem)
        except ValueError:
            return mensagem

    def processar_mensagem(self, topico, mensagem):
        if not topico.startswith(self.sub_geral):
            return
        partes = topico[len(self.sub_geral):].split("/")
        handler = self._comandos.get(partes[0])
        if handler:
            handler(partes[1:], mensagem)

    def _tratar_set(self, args, mensagem):
        if len(args) != 2:
            return
        dispositivo, parametro = args
        if dispositivo not in self.dados or parametro not in self.dados[dispositivo]:
            return

        novo_valor = self._interpretar_valor(mensagem)
        valor_anterior = self.dados[dispositivo][parametro]
        if valor_anterior == novo_valor:
            return

        self.dados[dispositivo][parametro] = novo_valor
        with open(self.arquivo_config, "w") as arq:
            dump(self.dados, arq)

        self.notificar(
            f"set/{dispositivo}/{parametro}",
            {
                "dispositivo": dispositivo,
                "parametro": parametro,
                "anterior": valor_anterior,
                "valor": novo_valor,
            },
        )

    def _tratar_status(self, args, mensagem):
        if not args:
            return
        if mensagem == "all":
            pub_stat = self.pub_geral + "status/all"
            valor = dumps(self.dados)
        elif mensagem in self.dados:
            pub_stat = self.pub_geral + f"status/{args[0]}/{mensagem}"
            valor = str(self.dados[mensagem])
        else:
            return
        self.publicar(pub_stat, valor)
