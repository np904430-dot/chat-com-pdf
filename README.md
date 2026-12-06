# 📄 Chat com PDF

![Chat com PDF: o PDF é lido, a busca marca o trecho certo e a resposta vem com a página citada](docs/banner.gif)

Envie um PDF e faça perguntas sobre ele. A resposta vem do Claude, baseada só no que está no documento, e cita a página de onde cada informação saiu.

É um projeto de **RAG** (Retrieval-Augmented Generation, ou geração aumentada por busca): em vez de mandar o documento inteiro para o modelo, o programa primeiro busca os trechos que importam e só eles vão junto com a pergunta.

## Veja funcionando

![Demonstração: o PDF de exemplo é aberto, a pergunta sobre a bolsa é respondida com a página 3 citada, a fonte aparece com a palavra grifada e uma segunda pergunta é respondida com a página 4](docs/demo.gif)

*Gravação real do app, com respostas reais do Claude.*

## Como funciona

```
PDF ──► extrai o texto de cada página (pypdf)
     ──► corta em trechos de 180 palavras, com 40 de sobreposição
     ──► monta um índice de busca BM25

Pergunta ──► BM25 acha os 4 trechos mais relevantes
          ──► Claude responde usando só esses trechos e cita as páginas
          ──► a tela mostra a resposta e os trechos usados
```

| Arquivo | O que faz |
|---|---|
| `chat_com_pdf/pdf.py` | Lê o PDF e avisa quando ele não tem texto (por exemplo, uma digitalização) |
| `chat_com_pdf/busca.py` | Normaliza o texto (minúsculas, sem acento, sem palavras comuns), divide em trechos e implementa o BM25 |
| `chat_com_pdf/resposta.py` | Monta o prompt e chama a API do Claude, tratando erros e recusas |
| `chat_com_pdf/interface.py` | Formata a tela: etiquetas de página nas respostas e palavras da pergunta grifadas nas fontes |
| `chat_com_pdf/exemplo.py` | Gera o PDF de exemplo da demonstração (e dos testes) |
| `chat_com_pdf/limites.py` | Limites de uso do app público: perguntas por visita e por dia, tamanho do PDF e da pergunta |
| `scripts/gravar_demo.py` | Grava a demonstração num navegador invisível (Playwright) |
| `app.py` + `estilo.css` | Interface em Streamlit, com a identidade visual do banner |
| `tests/` | Testes com pytest, que rodam sem chamar a API |

### Na tela

- **"Testar com um PDF de exemplo":** dá para experimentar sem ter um PDF à mão, com perguntas prontas.
- **Página citada em destaque:** cada "(p. 3)" da resposta vira uma etiqueta amarela.
- **Fontes conferíveis:** embaixo da resposta, os trechos usados aparecem como folhas, com a página, uma barra de relevância e as palavras da pergunta grifadas.
- **Tempo de resposta e modelo** aparecem embaixo de cada resposta, e a conversa guarda as fontes de cada pergunta.

### Decisões e limites

- **A busca é lexical, não semântica.** O BM25 compara palavras, então "salário" não encontra um trecho que só diz "remuneração". O BM25 é implementado no próprio projeto, sem biblioteca, para o algoritmo ficar visível; o próximo passo natural é trocar por embeddings.
- **O texto do PDF é tratado como dado.** Os trechos vão dentro de tags e com os caracteres especiais escapados, e o prompt de sistema diz que eles não são instruções. Isso reduz o risco de um PDF tentar dar ordens ao modelo.
- **A resposta só usa os trechos encontrados.** Se a informação não estiver neles, o modelo é instruído a dizer que não encontrou, em vez de inventar.
- **Os trechos aparecem na tela** junto com a relevância de cada um, para dar para conferir de onde veio a resposta.
- **O app público tem limites de custo.** Cada visita pode fazer até 8 perguntas, o servidor aceita até 100 por dia, o PDF vai até 5 MB / 50 páginas e cada resposta tem teto de 1.500 tokens. O contador diário fica na memória e zera se o app reiniciar, então o limite de gasto de verdade fica na chave da API, configurado no Claude Console.

## Como rodar

Precisa de Python 3.10 ou mais novo.

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (no Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

Configure o acesso à API do Claude de um destes jeitos:

- entre com `ant auth login`, se tiver a [CLI da Anthropic](https://github.com/anthropics/anthropic-cli/releases) instalada;
- ou copie `.env.example` para `.env` e preencha `ANTHROPIC_API_KEY` (a chave é criada no [Claude Console](https://platform.claude.com/settings/keys)).

O uso da API é cobrado na conta do Console, que é separada da assinatura do Claude.

Depois:

```bash
streamlit run app.py
```

O modelo padrão é o `claude-opus-5-5`, com esforço `medium`. Os limites e o teto de tokens também se ajustam no `.env` (veja o `.env.example`).

### Publicar no Streamlit Community Cloud

Em share.streamlit.io: **Create app** → este repositório, branch `main`, arquivo `app.py`. Em **Advanced settings → Secrets**, cole `ANTHROPIC_API_KEY = "..."` (e, se quiser, os limites no mesmo formato). Use uma chave só para o app publicado, com limite de gasto no Console.

## Testes

```bash
pip install -r requirements-dev.txt
pytest
```

São 26 testes. Eles cobrem a normalização do texto (acentos e maiúsculas), a ordem dos resultados do BM25, a divisão em trechos com sobreposição, a leitura de PDFs (inclusive sem texto e arquivo inválido), a montagem da resposta com um cliente falso, a formatação da tela (incluindo o escape de HTML vindo do PDF ou do modelo), os limites de uso e a própria tela rodando no `AppTest` do Streamlit. Nenhum teste gasta crédito da API.

## Próximos passos

- [ ] Busca semântica com embeddings, comparando com o BM25
- [ ] Vários PDFs ao mesmo tempo
- [ ] Resposta em streaming, aparecendo enquanto é gerada
- [ ] Conversa com memória das perguntas anteriores

## Tecnologias

Python · Claude API (Anthropic) · Streamlit · pypdf · pytest

O banner foi desenhado no Adobe Illustrator e animado em Python (Pillow) a partir das camadas exportadas.
