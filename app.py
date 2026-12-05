"""Tela do Chat com PDF (Streamlit). Rode com: streamlit run app.py"""

import hashlib
import io
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

# Lê o .env da pasta do app (não da pasta de onde o comando foi rodado),
# antes de importar a configuração do modelo.
load_dotenv(Path(__file__).parent / ".env")

from chat_com_pdf.busca import IndiceBM25, dividir_em_trechos  # noqa: E402
from chat_com_pdf.pdf import PdfInvalido, PdfSemTexto, ler_paginas  # noqa: E402
from chat_com_pdf.resposta import MODELO, responder  # noqa: E402

st.set_page_config(page_title="Chat com PDF", page_icon="📄")
st.title("📄 Chat com PDF")
st.caption("Envie um PDF e faça perguntas. A resposta cita a página de onde saiu.")


@st.cache_resource(show_spinner="Lendo o PDF...")
def indexar(conteudo: bytes, _assinatura: str) -> tuple[IndiceBM25, int]:
    paginas = ler_paginas(io.BytesIO(conteudo))
    return IndiceBM25(dividir_em_trechos(paginas)), len(paginas)


with st.sidebar:
    arquivo = st.file_uploader("Seu PDF", type="pdf")
    st.caption(f"Modelo: `{MODELO}`")

if not arquivo:
    st.info("Comece enviando um PDF na barra lateral.")
    st.stop()

conteudo = arquivo.getvalue()
assinatura = hashlib.sha256(conteudo).hexdigest()
try:
    indice, total_paginas = indexar(conteudo, assinatura)
except (PdfSemTexto, PdfInvalido) as erro:
    st.error(str(erro))
    st.stop()

st.sidebar.success(f"{total_paginas} páginas com texto, {len(indice.trechos)} trechos.")

# Um histórico por PDF: trocar de arquivo começa a conversa do zero.
if st.session_state.get("pdf") != assinatura:
    st.session_state.pdf = assinatura
    st.session_state.historico = []

for item in st.session_state.historico:
    with st.chat_message(item["papel"]):
        st.markdown(item["texto"])

pergunta = st.chat_input("Pergunte algo sobre o documento")
if pergunta:
    with st.chat_message("user"):
        st.markdown(pergunta)

    resultados = indice.buscar(pergunta)
    with st.chat_message("assistant"):
        with st.spinner("Pensando..."):
            resposta = responder(pergunta, resultados)
        (st.warning if resposta.erro else st.markdown)(resposta.texto)

        # Os trechos aparecem mesmo sem resposta do modelo: dá para conferir a busca.
        if resultados:
            with st.expander(f"Trechos usados ({len(resultados)})"):
                for r in resultados:
                    st.markdown(f"**Página {r.trecho.pagina}** · relevância {r.pontuacao:.2f}")
                    st.text(r.trecho.texto)

    st.session_state.historico.append({"papel": "user", "texto": pergunta})
    st.session_state.historico.append({"papel": "assistant", "texto": resposta.texto})
