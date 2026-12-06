"""Limites de uso do app público, para quem visita não gastar a conta de quem publicou.

Os valores vêm de variáveis de ambiente (no Streamlit Cloud, dos "Secrets"):
- LIMITE_POR_VISITANTE: perguntas por sessão do navegador (padrão 8)
- LIMITE_DIARIO: perguntas por dia somando todos os visitantes (padrão 100)
- MAX_MB e MAX_PAGINAS: tamanho máximo do PDF enviado (padrão 5 MB e 50 páginas)
- MAX_CARACTERES: tamanho máximo da pergunta (padrão 300)

O contador diário fica na memória do servidor e zera se o app reiniciar. Por isso ele
não substitui o limite de gasto da chave, que se configura no Claude Console.
"""

import os
import threading
from datetime import date


def _inteiro(nome: str, padrao: int) -> int:
    try:
        return int(os.getenv(nome, padrao))
    except ValueError:
        return padrao


LIMITE_POR_VISITANTE = _inteiro("LIMITE_POR_VISITANTE", 8)
LIMITE_DIARIO = _inteiro("LIMITE_DIARIO", 100)
MAX_MB = _inteiro("MAX_MB", 5)
MAX_PAGINAS = _inteiro("MAX_PAGINAS", 50)
MAX_CARACTERES = _inteiro("MAX_CARACTERES", 300)


class ContadorDiario:
    """Conta as perguntas do dia, de todos os visitantes, com trava para acessos ao mesmo tempo."""

    def __init__(self, limite: int, hoje=date.today):
        self.limite = limite
        self._hoje = hoje
        self._dia = hoje()
        self._usadas = 0
        self._trava = threading.Lock()

    def tentar(self) -> bool:
        """Reserva uma pergunta. Devolve False se o limite do dia já acabou."""
        with self._trava:
            if self._hoje() != self._dia:
                self._dia, self._usadas = self._hoje(), 0
            if self._usadas >= self.limite:
                return False
            self._usadas += 1
            return True

    @property
    def restantes(self) -> int:
        with self._trava:
            if self._hoje() != self._dia:
                return self.limite
            return max(0, self.limite - self._usadas)


def pdf_grande_demais(tamanho_bytes: int) -> bool:
    return tamanho_bytes > MAX_MB * 1024 * 1024
