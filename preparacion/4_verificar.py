"""
Unidad 5 · Paso 4: verificación final de la preparación
-------------------------------------------------------
Revisa todo lo que se necesita el día de la práctica y hace dos pruebas reales:
  1. Carga Qwen3-0.6B INT4 con OpenVINO GenAI y genera una respuesta.
  2. Inicia OVMS en Docker con Qwen3-1.7B INT4, le pide una respuesta y lo detiene.

Uso (con el entorno activado, desde la carpeta unidad5):
    python preparacion/4_verificar.py
    python preparacion/4_verificar.py --sin-ovms           # omite la prueba de Docker
    python preparacion/4_verificar.py --probar-conversion  # además convierte a INT4 sin internet (lento)

Genera RESULTADO_PREPARACION.txt: entrega una captura de la pantalla final.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MODELOS = RAIZ / "modelos"
OVMS_REPO = RAIZ / "ovms" / "models"
IMAGEN = os.getenv("OVMS_IMAGEN", "openvino/model_server:2026.5.0")
GB = 1024 ** 3

renglones: list[tuple[str, str, str]] = []  # (estado, sección, texto)


def marca(estado: str, seccion: str, texto: str) -> None:
    renglones.append((estado, seccion, texto))
    colores = {"OK": "\033[32m", "FALTA": "\033[31m", "AVISO": "\033[33m"}
    print(f"{colores.get(estado, '')}[{estado:<5}]\033[0m {texto}")


def correr(cmd: list[str], timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")


def tamano(carpeta: Path) -> float:
    return sum(p.stat().st_size for p in carpeta.rglob("*") if p.is_file()) / GB if carpeta.exists() else 0.0


def seccion(titulo: str) -> None:
    print(f"\n--- {titulo} ---")


# ------------------------------------------------------------------ revisiones
def revisar_sistema() -> None:
    seccion("Equipo")
    import psutil
    marca("OK", "equipo", f"{platform.system()} {platform.release()} · {platform.version()}")
    ram = psutil.virtual_memory().total / GB
    marca("OK" if ram >= 7.5 else "FALTA", "equipo", f"RAM: {ram:.1f} GB")
    libre = shutil.disk_usage(RAIZ).free / GB
    marca("OK" if libre >= 8 else "AVISO", "equipo", f"Espacio libre que queda: {libre:.1f} GB (se recomiendan 8 GB para trabajar)")


def revisar_python() -> bool:
    seccion("Python y librerías")
    v = sys.version_info
    marca("OK" if (3, 10) <= (v.major, v.minor) <= (3, 13) else "FALTA", "python", f"Python {sys.version.split()[0]}")
    en_venv = sys.prefix != sys.base_prefix
    marca("OK" if en_venv else "AVISO", "python",
          "Entorno virtual activo" if en_venv else "No estás en el entorno virtual: activa .venv\\Scripts\\activate")
    ok = True
    from importlib.metadata import version as version_de
    for modulo, nombre in [("openvino", "openvino"), ("openvino_genai", "openvino-genai"),
                           ("optimum.intel", "optimum-intel"), ("nncf", "nncf"), ("torch", "torch"),
                           ("transformers", "transformers"), ("huggingface_hub", "huggingface_hub"),
                           ("psutil", "psutil"), ("requests", "requests"), ("pypdf", "pypdf"), ("dotenv", "python-dotenv")]:
        try:
            __import__(modulo, fromlist=["_"])
            try:
                version = version_de(nombre)
            except Exception:
                version = ""
            marca("OK", "python", f"{nombre} {str(version).split('-')[0]}")
        except Exception as e:
            ok = False
            marca("FALTA", "python", f"{nombre} no se pudo importar ({type(e).__name__}). Corre 1_crear_entorno.ps1")
    cli = shutil.which("optimum-cli") or str(Path(sys.executable).parent / "optimum-cli.exe")
    marca("OK" if Path(cli).exists() or shutil.which("optimum-cli") else "FALTA", "python", "optimum-cli disponible")
    return ok


def revisar_dispositivos() -> None:
    seccion("Dispositivos que ve OpenVINO")
    try:
        import openvino as ov
        core = ov.Core()
        for d in core.available_devices:
            marca("OK", "dispositivos", f"{d}: {core.get_property(d, 'FULL_DEVICE_NAME')}")
        for d in ("GPU", "NPU"):
            if not any(x.startswith(d) for x in core.available_devices):
                marca("AVISO", "dispositivos", f"{d} no detectado (normal si tu equipo no lo tiene; si lo tiene, actualiza el driver)")
    except Exception as e:
        marca("FALTA", "dispositivos", f"No se pudo consultar OpenVINO: {e}")


def revisar_modelos_genai() -> None:
    seccion("Modelos para OpenVINO GenAI")
    original = MODELOS / "originales" / "Qwen3-0.6B"
    tiene = (original / "config.json").exists() and any(original.glob("*.safetensors"))
    marca("OK" if tiene else "FALTA", "modelos",
          f"Original Qwen/Qwen3-0.6B · {tamano(original):.2f} GB" if tiene else "Falta el modelo original: corre 2_descargar_modelos.py")
    for prec in ("fp16", "int8", "int4"):
        c = MODELOS / f"qwen3-0.6b-{prec}"
        ok = (c / "openvino_model.xml").exists() and (c / "openvino_model.bin").exists()
        marca("OK" if ok else "FALTA", "modelos",
              f"{c.name} · {tamano(c):.2f} GB" if ok else f"Falta {c.name}: corre 2_descargar_modelos.py")


def probar_genai() -> None:
    seccion("Prueba real: OpenVINO GenAI (Qwen3-0.6B INT4 en CPU)")
    ruta = MODELOS / "qwen3-0.6b-int4"
    if not (ruta / "openvino_model.xml").exists():
        marca("FALTA", "genai", "No se puede probar: falta el modelo INT4")
        return
    try:
        import openvino_genai as ov_genai
        inicio = time.perf_counter()
        pipe = ov_genai.LLMPipeline(str(ruta), "CPU")
        carga = time.perf_counter() - inicio
        cfg = ov_genai.GenerationConfig()
        cfg.max_new_tokens = 60
        r = pipe.generate(["¿Qué hace una notaría pública? Responde en una oración. /no_think"], cfg)
        pm = r.perf_metrics
        texto = r.texts[0].replace("<think>", "").replace("</think>", "").strip().replace("\n", " ")
        marca("OK", "genai", f"Carga {carga:.1f} s · {pm.get_num_generated_tokens()} tokens · "
                             f"{pm.get_throughput().mean:.1f} tokens/s")
        print(f"        Respuesta: {texto[:150]}")
        del pipe
    except Exception as e:
        marca("FALTA", "genai", f"La prueba falló: {str(e)[:250]}")


def probar_conversion() -> None:
    seccion("Prueba de conversión sin internet (optimum-cli, INT4)")
    original = MODELOS / "originales" / "Qwen3-0.6B"
    cli = shutil.which("optimum-cli") or str(Path(sys.executable).parent / "optimum-cli.exe")
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [cli, "export", "openvino", "-m", str(original), "--task", "text-generation-with-past",
               "--weight-format", "int4", "--sym", "--ratio", "1.0", "--group-size", "128", tmp]
        inicio = time.perf_counter()
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800,
                           env={**os.environ, "HF_HUB_OFFLINE": "1"}, encoding="utf-8", errors="replace")
        ok = r.returncode == 0 and (Path(tmp) / "openvino_model.xml").exists()
        marca("OK" if ok else "FALTA", "conversion",
              f"Conversión INT4 sin internet en {time.perf_counter() - inicio:.0f} s" if ok
              else f"La conversión falló: {(r.stderr or r.stdout).strip().splitlines()[-1:]}")


def revisar_docker() -> bool:
    seccion("Docker y OVMS")
    if not shutil.which("docker"):
        marca("FALTA", "docker", "Docker no está instalado o no está en el PATH")
        return False
    r = correr(["docker", "info", "--format", "{{.MemTotal}}"], 30)
    if r.returncode != 0:
        marca("FALTA", "docker", "Docker no responde: abre Docker Desktop y espera 'Engine running'")
        return False
    marca("OK", "docker", f"Docker corriendo · memoria asignada {int(r.stdout.strip()) / GB:.1f} GB")
    r = correr(["docker", "image", "inspect", IMAGEN, "--format", "{{.Size}}"], 30)
    marca("OK" if r.returncode == 0 else "FALTA", "docker",
          f"Imagen {IMAGEN} · {int(r.stdout.strip()) / GB:.2f} GB" if r.returncode == 0 else f"Falta la imagen {IMAGEN}: corre 3_preparar_ovms.ps1")
    cfg = OVMS_REPO / "config.json"
    texto = cfg.read_text(encoding="utf-8") if cfg.exists() else ""
    for m in ("OpenVINO/Qwen3-1.7B-int4-ov", "OpenVINO/Qwen3-0.6B-int4-ov"):
        ok = m in texto and (OVMS_REPO / m).exists()
        marca("OK" if ok else "FALTA", "docker", f"{m} registrado en ovms\\models" if ok else f"Falta {m}: corre 3_preparar_ovms.ps1")
    return r.returncode == 0 and bool(texto)


def probar_ovms() -> None:
    seccion("Prueba real: OVMS en Docker (Qwen3-1.7B INT4)")
    import requests
    nombre = "ovms-prueba-unidad5"
    correr(["docker", "rm", "-f", nombre], 30)
    r = correr(["docker", "run", "-d", "--rm", "--name", nombre, "-p", "127.0.0.1:8000:8000",
                "-v", f"{OVMS_REPO}:/workspace:ro", IMAGEN, "--rest_port", "8000",
                "--config_path", "/workspace/config.json"], 120)
    if r.returncode != 0:
        marca("FALTA", "ovms", f"No se pudo iniciar el contenedor: {r.stderr.strip()[:200]} "
                               "(¿el puerto 8000 está ocupado?)")
        return
    try:
        inicio = time.perf_counter()
        listo = False
        while time.perf_counter() - inicio < 300:
            try:
                c = requests.get("http://localhost:8000/v1/config", timeout=3)
                if c.ok and c.text.count("AVAILABLE") >= 2:
                    listo = True
                    break
            except requests.RequestException:
                pass
            time.sleep(3)
        if not listo:
            marca("FALTA", "ovms", "Los modelos no terminaron de cargar en 5 minutos (revisa la memoria de Docker)")
            return
        marca("OK", "ovms", f"OVMS cargó los dos modelos en {time.perf_counter() - inicio:.0f} s")
        cuerpo = {"model": "OpenVINO/Qwen3-1.7B-int4-ov", "max_tokens": 60, "temperature": 0,
                  "messages": [{"role": "user", "content": "¿Qué hace una notaría pública? Responde en una oración. /no_think"}]}
        t = time.perf_counter()
        resp = requests.post("http://localhost:8000/v3/chat/completions", json=cuerpo, timeout=300)
        seg = time.perf_counter() - t
        resp.raise_for_status()
        datos = resp.json()
        tokens = (datos.get("usage") or {}).get("completion_tokens", 0)
        marca("OK", "ovms", f"Respuesta en {seg:.1f} s · {tokens} tokens · {tokens / seg:.1f} tokens/s")
        texto = datos["choices"][0]["message"]["content"].replace("<think>", "").replace("</think>", "").strip()
        print(f"        Respuesta: {texto[:150]}")
    except Exception as e:
        marca("FALTA", "ovms", f"La prueba falló: {str(e)[:200]}")
    finally:
        correr(["docker", "rm", "-f", nombre], 60)
        print("        Contenedor de prueba detenido.")


# ------------------------------------------------------------------ principal
def main() -> int:
    print(f"\n=== Unidad 5 · Verificación de la preparación ===\nCarpeta: {RAIZ}")
    revisar_sistema()
    if revisar_python():
        revisar_dispositivos()
        revisar_modelos_genai()
        probar_genai()
        if "--probar-conversion" in sys.argv:
            probar_conversion()
    if revisar_docker() and "--sin-ovms" not in sys.argv:
        probar_ovms()

    faltas = [r for r in renglones if r[0] == "FALTA"]
    estado = "LISTO" if not faltas else "NO LISTO"
    resumen = [
        "UNIDAD 5 · RESULTADO DE LA PREPARACIÓN",
        f"Estado: {estado}",
        f"Fecha: {datetime.now():%Y-%m-%d %H:%M}",
        f"Equipo: {platform.node()}",
        f"Carpeta: {RAIZ}",
        f"Espacio usado: entorno {tamano(RAIZ / '.venv'):.1f} GB · modelos {tamano(MODELOS):.1f} GB · ovms {tamano(OVMS_REPO):.1f} GB",
        "",
    ] + [f"[{e}] {t}" for e, _, t in renglones]
    (RAIZ / "RESULTADO_PREPARACION.txt").write_text("\n".join(resumen) + "\n", encoding="utf-8")

    print("\n" + "=" * 60)
    if faltas:
        print(f"\033[31m  NO LISTO · {len(faltas)} punto(s) por resolver:\033[0m")
        for _, _, t in faltas:
            print(f"   - {t}")
    else:
        print("\033[32m  LISTO · Tu equipo tiene todo para las prácticas de la Unidad 5\033[0m")
    print("=" * 60)
    print("Toma una captura de esta pantalla y entrégala junto con RESULTADO_PREPARACION.txt\n")
    return 0 if not faltas else 1


if __name__ == "__main__":
    if os.name == "nt":
        os.system("")  # activa los colores en la consola de Windows
    sys.exit(main())
