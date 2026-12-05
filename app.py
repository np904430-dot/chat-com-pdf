"""Tela do Chat com PDF (Streamlit). Rode na pasta do projeto: streamlit run app.py"""

import hashlib
import io
import time
from html import escape
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

PASTA = Path(__file__).parent
# Lê o .env da pasta do app, antes de importar a configuração do modelo.
load_dotenv(PASTA / ".env")

from chat_com_pdf.busca import IndiceBM25, dividir_em_trechos  # noqa: E402
from chat_com_pdf.exemplo import EXEMPLO_NOME, EXEMPLO_PERGUNTAS, pdf_de_exemplo  # noqa: E402
from chat_com_pdf.interface import (  # noqa: E402
    destacar,
    formatar_resposta,
    relevancia_relativa,
    rotulo_fontes,
)
from chat_com_pdf.pdf import PdfInvalido, PdfSemTexto, ler_paginas  # noqa: E402
from chat_com_pdf.resposta import MODELO, responder  # noqa: E402

st.set_page_config(page_title="Chat com PDF", page_icon="📄", layout="centered")
st.markdown(f"<style>{(PASTA / 'estilo.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

AVATAR_USUARIO = "🙂"
AVATAR_CLAUDE = "✳️"


@st.cache_resource(show_spinner="Lendo o PDF...")
def indexar(conteudo: bytes, _assinatura: str) -> tuple[IndiceBM25, int]:
    paginas = ler_paginas(io.BytesIO(conteudo))
    return IndiceBM25(dividir_em_trechos(paginas)), len(paginas)


def html(trecho: str) -> None:
    st.markdown(trecho, unsafe_allow_html=True)


def mostrar_fontes(item: dict) -> None:
    fontes = item.get("fontes") or []
    if not fontes:
        return
    larguras = relevancia_relativa([f["pontuacao"] for f in fontes])
    with st.expander(rotulo_fontes(len(fontes))):
        for fonte, largura in zip(fontes, larguras):
            html(
                f'<div class="fonte"><div class="topo"><span class="pag">p. {fonte["pagina"]}</span>'
                f'<span class="barra"><i style="width:{largura}%"></i></span>'
                f'<span class="rel">{fonte["pontuacao"]:.2f}</span></div>'
                f'{destacar(fonte["texto"], item["pergunta"])}</div>'
            )


def mostrar_resposta(item: dict) -> None:
    classe = "resposta aviso" if item["erro"] else "resposta"
    html(f'<div class="{classe}">{formatar_resposta(item["texto"])}</div>')
    if item.get("segundos") is not None and not item["erro"]:
        html(f'<div class="meta">{item["segundos"]:.1f} s · {MODELO}</div>')
    mostrar_fontes(item)


# ---------- Barra lateral ----------
with st.sidebar:
    html('<div class="marca"><span class="icone">PDF</span><b>Chat com PDF</b></div>')
    arquivo = st.file_uploader("Envie um PDF", type="pdf")
    if st.button("Testar com um PDF de exemplo", use_container_width=True, disabled=arquivo is not None):
        st.session_state.usar_exemplo = True
    if st.session_state.get("historico"):
        if st.button("Nova conversa", use_container_width=True):
            st.session_state.historico = []
            st.rerun()
    html(
        '<div class="rodape">A busca acha os trechos com BM25 e só eles vão para o Claude. '
        "A resposta cita a página de cada informação.<br>"
        '<a href="https://github.com/np904430-dot/chat-com-pdf" target="_blank">Código no GitHub</a></div>'
    )

# ---------- Cabeçalho ----------
html(
    '<div class="hero"><div class="sobre">RAG · Claude API</div>'
    '<h1>Chat com <span class="grifo">PDF</span></h1>'
    "<p>Pergunte ao documento. A resposta vem com a página de onde saiu.</p></div>"
)

# ---------- Documento ----------
if arquivo is not None:
    conteudo, nome = arquivo.getvalue(), arquivo.name
    st.session_state.usar_exemplo = False
elif st.session_state.get("usar_exemplo"):
    conteudo, nome = pdf_de_exemplo(), EXEMPLO_NOME
else:
    html(
        '<div class="passos">'
        '<div class="passo"><span class="n">01</span><h4>Envie o PDF</h4>'
        "<p>Na barra ao lado. O texto de cada página é lido e dividido em trechos.</p></div>"
        '<div class="passo"><span class="n">02</span><h4>Pergunte</h4>'
        "<p>A busca BM25 acha os trechos que mais combinam com a sua pergunta.</p></div>"
        '<div class="passo"><span class="n">03</span><h4>Confira a página</h4>'
        "<p>O Claude responde só com esses trechos e cita a página de cada informação.</p></div>"
        "</div>"
    )
    if st.button("Testar agora com um PDF de exemplo", type="primary"):
        st.session_state.usar_exemplo = True
        st.rerun()
    st.stop()

assinatura = hashlib.sha256(conteudo).hexdigest()
try:
    indice, total_paginas = indexar(conteudo, assinatura)
except (PdfSemTexto, PdfInvalido) as erro:
    st.error(str(erro))
    st.stop()

# Um histórico por PDF: trocar de arquivo começa a conversa do zero.
if st.session_state.get("pdf") != assinatura:
    st.session_state.pdf = assinatura
    st.session_state.historico = []

html(
    f'<div class="docbar"><span class="selo">PDF</span><span class="nome">{escape(nome)}</span>'
    f'<span class="dado"><b>{total_paginas}</b> págs · <b>{len(indice.trechos)}</b> trechos</span></div>'
)

for item in st.session_state.historico:
    with st.chat_message("user", avatar=AVATAR_USUARIO):
        html(f'<span class="pergunta">{formatar_resposta(item["pergunta"])}</span>')
    with st.chat_message("assistant", avatar=AVATAR_CLAUDE):
        mostrar_resposta(item)

# Perguntas prontas, só no PDF de exemplo e antes da primeira pergunta
pergunta = None
if nome == EXEMPLO_NOME and not st.session_state.historico:
    html('<div class="dica">Experimente uma destas:</div>')
    colunas = st.columns(len(EXEMPLO_PERGUNTAS))
    for coluna, sugestao in zip(colunas, EXEMPLO_PERGUNTAS):
        if coluna.button(sugestao, use_container_width=True):
            pergunta = sugestao

pergunta = st.chat_input("Pergunte algo sobre o documento") or pergunta
if pergunta:
    with st.chat_message("user", avatar=AVATAR_USUARIO):
        html(f'<span class="pergunta">{formatar_resposta(pergunta)}</span>')
    with st.chat_message("assistant", avatar=AVATAR_CLAUDE):
        with st.status("Procurando no documento...", expanded=False) as status:
            resultados = indice.buscar(pergunta)
            status.update(label=f"{len(resultados)} trechos encontrados. Perguntando ao Claude...")
            inicio = time.perf_counter()
            resposta = responder(pergunta, resultados)
            segundos = time.perf_counter() - inicio
            status.update(label="Pronto", state="error" if resposta.erro else "complete")
        item = {
            "pergunta": pergunta,
            "texto": resposta.texto,
            "erro": resposta.erro,
            "segundos": segundos if resultados else None,
            "fontes": [
                {"pagina": r.trecho.pagina, "texto": r.trecho.texto, "pontuacao": r.pontuacao}
                for r in resultados
            ],
        }
        mostrar_resposta(item)
    st.session_state.historico.append(item)
    st.rerun()
