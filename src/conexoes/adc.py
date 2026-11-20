from machine import ADC, Pin

from .base import ConexaoBase


class ConexaoADC(ConexaoBase):
    """Encapsula uma conexão analógica (ADC) com atenuação configurável."""

    def __init__(self, pino, atenuacao="11DB"):
        super().__init__(pino)
        self._adc = ADC(Pin(pino))

        mapa_atten = {
            "0DB": ADC.ATTN_0DB,
            "2_5DB": ADC.ATTN_2_5DB,
            "6DB": ADC.ATTN_6DB,
            "11DB": ADC.ATTN_11DB,
        }
        atten_upper = atenuacao.upper()
        atten = mapa_atten.get(atten_upper)
        if atten is None:
            raise ValueError(f"Atenuação ADC inválida: '{atenuacao}'")

        self.atenuacao = atten_upper
        self._adc.atten(atten)

    def ler(self):
        return self._adc.read()
