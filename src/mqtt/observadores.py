def criar_observadores_aquario(retas, fabrica_reta=None):
    """Cria o dicionário de observadores {padrao_evento: callback} para o AquarIoT."""
    if fabrica_reta is None:
        from sets import RETA

        fabrica_reta = RETA

    def ao_mudar_horario(evento, info):
        nome = info["dispositivo"]
        if nome in retas:
            retas[nome] = fabrica_reta(info["valor"][0], info["valor"][1])

    return {
        "set/*/hour": ao_mudar_horario,
    }
