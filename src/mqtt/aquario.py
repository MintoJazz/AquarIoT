from json import dump, dumps, load

from .main import MQTTBase


class MQTTAquario(MQTTBase):
    def __init__(self, client_id, broker, topicos_sub, arquivo_config='sets.json'):
        super().__init__(client_id, broker, topicos_sub)
        self.arquivo_config = arquivo_config
        
        with open(self.arquivo_config, 'r') as arq: self.dados = load(arq)
            
        self.sub_geral = self.dados['topgeral'] + 'sub/'
        self.pub_geral = self.dados['topgeral'] + 'pub/'

    def processar_mensagem(self, topico, mensagem):
        topico_limpo = topico.replace(self.sub_geral, '').split('/')
        
        if topico_limpo[0] == 'set' and self.dados[topico_limpo[1]][topico_limpo[2]] != mensagem:
            self.dados[topico_limpo[1]][topico_limpo[2]] = eval(mensagem) if topico_limpo[2] == 'hour' else (mensagem if topico_limpo[2] == 'state' and mensagem == 'auto' else int(mensagem))
            
            with open(self.arquivo_config, 'w') as arq: dump(self.dados, arq)
                
        elif topico_limpo[0] == 'status':
            pub_stat = self.pub_geral + (f'status/{topico_limpo[1]}/{mensagem}' if mensagem != 'all' else 'status/all')
            valor = str(self.dados[mensagem]) if mensagem != 'all' else dumps(self.dados)
            
            self.publicar(pub_stat, valor)