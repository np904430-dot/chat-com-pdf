"""Busca dos trechos do PDF que mais combinam com a pergunta.

É a parte "R" do RAG (Retrieval-Augmented Generation). Aqui a busca é
lexical: compara palavras, usando o algoritmo BM25, escrito à mão para
ficar fácil de entender. Não usa embeddings (vetores de significado), então
sinônimos que não compartilham palavras não são encontrados.
"""

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

from .pdf import Pagina

# Palavras muito comuns que não ajudam a achar o trecho certo.
STOPWORDS = {
    "a", "o", "as", "os", "um", "uma", "uns", "umas", "de", "do", "da", "dos",
    "das", "em", "no", "na", "nos", "nas", "por", "pelo", "pela", "para", "pra",
    "com", "sem", "e", "ou", "que", "se", "ao", "aos", "como", "mais", "menos",
    "mas", "ja", "nao", "sim", "ser", "foi", "sao", "esta", "este", "essa",
    "esse", "isso", "isto", "qual", "quais", "quem", "onde", "quando", "the",
    "of", "and", "to", "in", "is", "for", "on", "it", "what", "which",
}


def normalizar(texto: str) -> list[str]:
    """Minúsculas, sem acento, só palavras com 2 letras ou mais e sem stopwords."""
    sem_acento = unicodedata.normalize("NFKD", texto.lower())
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    palavras = re.findall(r"[a-z0-9]+", sem_acento)
    return [p for p in palavras if len(p) > 1 and p not in STOPWORDS]


@dataclass(frozen=True)
class Trecho:
    pagina: int
    texto: str


@dataclass(frozen=True)
class Resultado:
    trecho: Trecho
    pontuacao: float


def dividir_em_trechos(
    paginas: list[Pagina], palavras_por_trecho: int = 180, sobreposicao: int = 40
) -> list[Trecho]:
    """Corta cada página em pedaços com um pouco de sobreposição.

    A sobreposição evita que uma frase importante fique partida entre dois
    trechos e não seja encontrada inteira em nenhum deles.
    """
    if sobreposicao >= palavras_por_trecho:
        raise ValueError("A sobreposição precisa ser menor que o tamanho do trecho.")

    passo = palavras_por_trecho - sobreposicao
    trechos = []
    for pagina in paginas:
        palavras = pagina.texto.split()
        for inicio in range(0, len(palavras), passo):
            pedaco = palavras[inicio : inicio + palavras_por_trecho]
            trechos.append(Trecho(pagina=pagina.numero, texto=" ".join(pedaco)))
            if inicio + palavras_por_trecho >= len(palavras):
                break
    return trechos


class IndiceBM25:
    """Índice de busca BM25 sobre os trechos de um documento."""

    def __init__(self, trechos: list[Trecho], k1: float = 1.5, b: float = 0.75):
        self.trechos = trechos
        self.k1 = k1
        self.b = b
        self._termos = [Counter(normalizar(t.texto)) for t in trechos]
        self._tamanhos = [sum(c.values()) for c in self._termos]
        total = len(trechos)
        self._media = (sum(self._tamanhos) / total) if total else 0.0

        documentos_com_termo: Counter[str] = Counter()
        for contagem in self._termos:
            documentos_com_termo.update(contagem.keys())
        # IDF: palavras raras no documento valem mais que palavras que aparecem em todo lugar.
        self._idf = {
            termo: math.log(1 + (total - n + 0.5) / (n + 0.5))
            for termo, n in documentos_com_termo.items()
        }

    def buscar(self, pergunta: str, quantidade: int = 4) -> list[Resultado]:
        termos = normalizar(pergunta)
        if not termos or not self.trechos:
            return []

        resultados = []
        for i, contagem in enumerate(self._termos):
            pontuacao = 0.0
            for termo in termos:
                freq = contagem.get(termo, 0)
                if not freq:
                    continue
                ajuste = 1 - self.b + self.b * self._tamanhos[i] / (self._media or 1)
                pontuacao += self._idf[termo] * freq * (self.k1 + 1) / (freq + self.k1 * ajuste)
            if pontuacao > 0:
                resultados.append(Resultado(self.trechos[i], pontuacao))

        resultados.sort(key=lambda r: r.pontuacao, reverse=True)
        return resultados[:quantidade]
