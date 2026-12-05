"""Fixtures dos testes: PDFs minúsculos gerados na hora."""

import pytest

from chat_com_pdf.exemplo import criar_pdf


@pytest.fixture
def pdf_factory():
    return criar_pdf
