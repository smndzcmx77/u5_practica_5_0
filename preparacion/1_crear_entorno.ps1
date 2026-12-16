# Unidad 5 · Paso 1: crea el entorno virtual de Python e instala todas las librerías
# Uso: powershell -ExecutionPolicy Bypass -File preparacion\1_crear_entorno.ps1
$Raiz = Split-Path -Parent $PSScriptRoot
Set-Location $Raiz
Write-Host "`n=== Unidad 5 · Entorno de Python en $Raiz\.venv ===`n" -ForegroundColor Cyan

# Primero busca Python 3.13 con el lanzador "py" (así se instaló en la Práctica 4.1);
# si no está, usa el "python" del PATH.
$pyExe = "python"; $pyArgs = @()
try { if (((& py -3.13 --version) 2>&1) -match "Python 3\.13\.") { $pyExe = "py"; $pyArgs = @("-3.13") } } catch { }
$py = $null
try { $py = (& $pyExe @pyArgs --version) 2>&1 } catch { }
if ($py -notmatch "Python 3\.(1[0-3])\.") {
    Write-Host "Se necesita Python 3.10 a 3.13 (encontré: '$py'). Revisa el paso 1 del manual." -ForegroundColor Red
    exit 1
}
Write-Host "Usando $py"

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creando el entorno virtual..."
    & $pyExe @pyArgs -m venv .venv
    if ($LASTEXITCODE -ne 0) { Write-Host "No se pudo crear el entorno virtual." -ForegroundColor Red; exit 1 }
}
$venvPy = Join-Path $Raiz ".venv\Scripts\python.exe"

Write-Host "Actualizando pip..."
& $venvPy -m pip install --upgrade pip --quiet

Write-Host "`nInstalando librerías (OpenVINO GenAI, Optimum Intel, PyTorch para CPU...)."
Write-Host "Son varios cientos de MB: puede tardar de 5 a 20 minutos.`n"
$inicio = Get-Date
& $venvPy -m pip install -r preparacion\requirements_unidad5.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "`nLa instalación falló. Vuelve a correr este script: pip retoma lo que falte." -ForegroundColor Red
    Write-Host "Si se repite, revisa la sección 'Problemas comunes' del manual." -ForegroundColor Red
    exit 1
}
$min = [math]::Round(((Get-Date) - $inicio).TotalMinutes, 1)
$tam = (Get-ChildItem -Recurse -File ".venv" -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1GB
& $venvPy -c "import openvino, openvino_genai, optimum.intel, torch; print('OpenVINO', openvino.__version__.split('-')[0], '| GenAI', openvino_genai.__version__.split('-')[0], '| PyTorch', torch.__version__)"
Write-Host ("`nListo en $min min. El entorno ocupa {0:N1} GB." -f $tam) -ForegroundColor Green
Write-Host "Siguiente: preparacion\2_descargar_modelos.py (lo corre PREPARAR_TODO.bat)"
