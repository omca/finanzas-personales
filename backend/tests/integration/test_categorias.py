import pytest

pytestmark = pytest.mark.integration


def test_listado_en_orden(api):
    cats = api.get("/api/v1/categorias").json()
    nombres = [c["nombre"] for c in cats]
    assert len(nombres) == 10
    assert nombres == sorted(nombres, key=str.casefold)
