"""Pruebas de la semana 2 (sin pytest): python herramientas/test_semana2.py [filtro]

Importa el generador (que arma G.PACKS al importarse) y revisa el contenido generado.
"""
import contextlib
import io
import os
import sys
import traceback

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
with contextlib.redirect_stdout(io.StringIO()):
    import generar_datapacks as G  # noqa: E402


def archivo(pack, ruta):
    assert pack in G.PACKS, f"no existe el pack {pack}"
    assert ruta in G.PACKS[pack], f"no existe {pack}/{ruta}"
    return G.PACKS[pack][ruta]


def fun(pack, nombre):
    return archivo(pack, f"data/topos/function/{nombre}.mcfunction")


# --- Task 1 -----------------------------------------------------------------
def test_pack_semana2_existe():
    assert '"min_format": 121' in archivo("topos_semana2", "pack.mcmeta")
    assert "topos:semana2/segundo" in archivo("topos_semana2", "data/topos/tags/function/segundo.json")
    assert "topos:semana2/load" in archivo("topos_semana2", "data/minecraft/tags/function/load.json")
    assert "topos:semana2/diagnostico" in archivo("topos_semana2", "data/topos/tags/function/diagnostico.json")
    assert "topos:semana2/al_cambiar_dia" in archivo("topos_semana2", "data/topos/tags/function/dia.json")
    assert "function #topos:dia" in fun("topos_core", "admin/dia/3")


def main():
    filtro = sys.argv[1] if len(sys.argv) > 1 else ""
    pruebas = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and filtro in n]
    fallas = 0
    for nombre, prueba in pruebas:
        try:
            prueba()
            print(f"PASS {nombre}")
        except Exception:
            fallas += 1
            print(f"FAIL {nombre}")
            traceback.print_exc(limit=1)
    print(f"{len(pruebas) - fallas}/{len(pruebas)} pasaron")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
