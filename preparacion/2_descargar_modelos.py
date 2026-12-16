"""
Unidad 5 · Paso 2: descarga los modelos que se usan con OpenVINO GenAI
---------------------------------------------------------------------
- modelos/originales/Qwen3-0.6B : el modelo original de Hugging Face (para convertirlo en clase sin internet)
- modelos/qwen3-0.6b-fp16, -int8, -int4 : el mismo modelo ya convertido al formato IR por Intel

Uso (con el entorno activado):
    python preparacion/2_descargar_modelos.py

Si se corta la descarga, vuelve a correrlo: continúa donde se quedó.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MODELOS = RAIZ / "modelos"
GB = 1024 ** 3

DESCARGAS = [
    ("Qwen/Qwen3-0.6B", MODELOS / "originales" / "Qwen3-0.6B", "config.json"),
    ("OpenVINO/Qwen3-0.6B-fp16-ov", MODELOS / "qwen3-0.6b-fp16", "openvino_model.xml"),
    ("OpenVINO/Qwen3-0.6B-int8-ov", MODELOS / "qwen3-0.6b-int8", "openvino_model.xml"),
    ("OpenVINO/Qwen3-0.6B-int4-ov", MODELOS / "qwen3-0.6b-int4", "openvino_model.xml"),
]


def tamano(carpeta: Path) -> float:
    return sum(p.stat().st_size for p in carpeta.rglob("*") if p.is_file() and ".cache" not in p.parts) / GB


def main() -> int:
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        print("Falta huggingface_hub. Corre primero preparacion\\1_crear_entorno.ps1")
        return 1

    print("\n=== Unidad 5 · Modelos para OpenVINO GenAI ===\n")
    fallas = 0
    for repo, destino, archivo_clave in DESCARGAS:
        print(f"-> {repo}")
        for intento in range(1, 4):
            try:
                inicio = time.perf_counter()
                snapshot_download(repo, local_dir=str(destino))
                if not (destino / archivo_clave).exists():
                    raise RuntimeError(f"falta {archivo_clave}")
                print(f"   [OK] {destino.relative_to(RAIZ)} · {tamano(destino):.2f} GB · "
                      f"{time.perf_counter() - inicio:.0f} s\n")
                break
            except Exception as e:  # red inestable, proxy, disco lleno...
                print(f"   Intento {intento} de 3 falló: {str(e)[:200]}")
                time.sleep(3)
        else:
            fallas += 1
            print(f"   [FALLA] No se pudo descargar {repo}. Vuelve a correr este script más tarde.\n")

    total = tamano(MODELOS) if MODELOS.exists() else 0
    print(f"Modelos descargados: {total:.2f} GB en {MODELOS.relative_to(RAIZ)}")
    if fallas:
        print(f"{fallas} descarga(s) pendiente(s).")
        return 1
    print("Siguiente: preparacion\\3_preparar_ovms.ps1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
