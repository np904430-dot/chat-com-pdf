"""Grava a demonstração do app num navegador invisível (Playwright + Edge instalado).

Uso, com o app rodando em http://localhost:8517:
    python scripts/gravar_demo.py [pasta de saída] [--teste]

Gera demo.webm. As perguntas da demonstração chamam a API de verdade (centavos).
Com --teste, só abre a tela por 3 segundos, sem perguntar nada.
"""

import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:8517"
SAIDA = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else Path("demo")
TESTE = "--teste" in sys.argv
LARGURA, ALTURA = 1280, 800


def digitar(pagina, texto):
    caixa = pagina.get_by_placeholder("Pergunte algo sobre o documento")
    caixa.click()
    caixa.press_sequentially(texto, delay=55)
    pagina.wait_for_timeout(400)
    caixa.press("Enter")


def esperar_resposta(pagina, quantas):
    pagina.locator(".resposta").nth(quantas - 1).wait_for(state="visible", timeout=90_000)
    pagina.wait_for_timeout(1500)


SAIDA.mkdir(parents=True, exist_ok=True)
temporaria = SAIDA / "_video"
with sync_playwright() as p:
    navegador = p.chromium.launch(channel="msedge", headless=True)
    contexto = navegador.new_context(
        viewport={"width": LARGURA, "height": ALTURA},
        record_video_dir=str(temporaria),
        record_video_size={"width": LARGURA, "height": ALTURA},
        device_scale_factor=1,
    )
    pagina = contexto.new_page()
    pagina.goto(URL)
    pagina.get_by_text("Testar agora com um PDF de exemplo").wait_for(timeout=60_000)
    pagina.evaluate("document.fonts.ready")
    pagina.wait_for_timeout(1500 if not TESTE else 3000)

    if not TESTE:
        pagina.get_by_text("Testar agora com um PDF de exemplo").click()
        pagina.get_by_text("Quanto é a bolsa?").wait_for(timeout=30_000)
        pagina.wait_for_timeout(1200)
        pagina.get_by_text("Quanto é a bolsa?").click()
        esperar_resposta(pagina, 1)
        pagina.get_by_text("Ver a fonte no documento").first.click()
        pagina.wait_for_timeout(2500)
        digitar(pagina, "Até quando vão as inscrições?")
        esperar_resposta(pagina, 2)
        pagina.mouse.wheel(0, 600)
        pagina.wait_for_timeout(2500)

    video = pagina.video.path()
    contexto.close()
    navegador.close()

destino = SAIDA / ("teste.webm" if TESTE else "demo.webm")
shutil.move(video, destino)
shutil.rmtree(temporaria, ignore_errors=True)
print(f"vídeo: {destino}")
