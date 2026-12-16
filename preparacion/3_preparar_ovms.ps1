# Unidad 5 · Paso 3: descarga la imagen de OVMS y los modelos que servirá en Docker
# Uso: powershell -ExecutionPolicy Bypass -File preparacion\3_preparar_ovms.ps1
param([string]$Imagen = "openvino/model_server:2026.5.0")
$Raiz = Split-Path -Parent $PSScriptRoot
$Repo = Join-Path $Raiz "ovms\models"
New-Item -ItemType Directory -Force -Path $Repo | Out-Null
$Modelos = @("OpenVINO/Qwen3-1.7B-int4-ov", "OpenVINO/Qwen3-0.6B-int4-ov")

Write-Host "`n=== Unidad 5 · OpenVINO Model Server ===`n" -ForegroundColor Cyan
docker info --format "Docker listo" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Docker no responde. Abre Docker Desktop, espera a 'Engine running' y vuelve a correr este script." -ForegroundColor Red
    exit 1
}

Write-Host "`nDescargando la imagen $Imagen (unos 460 MB)..."
for ($i = 1; $i -le 3; $i++) { docker pull $Imagen; if ($LASTEXITCODE -eq 0) { break } }
if ($LASTEXITCODE -ne 0) { Write-Host "No se pudo descargar la imagen." -ForegroundColor Red; exit 1 }

foreach ($m in $Modelos) {
    Write-Host "`nDescargando $m ..."
    $ok = $false
    for ($i = 1; $i -le 3; $i++) {
        docker run --rm -v "${Repo}:/models:rw" $Imagen --pull --model_repository_path /models --source_model $m --task text_generation
        if ($LASTEXITCODE -eq 0) { $ok = $true; break }
        Write-Host "Falló el intento $i de 3. Reintentando..." -ForegroundColor Yellow
    }
    if (-not $ok) { Write-Host "No se pudo descargar $m. Vuelve a correr el script: continúa donde se quedó." -ForegroundColor Red; exit 1 }
    $cfg = Join-Path $Repo "config.json"
    if ((Test-Path $cfg) -and (Select-String -Path $cfg -Pattern ([regex]::Escape($m)) -Quiet)) {
        Write-Host "$m ya estaba registrado."
    } else {
        docker run --rm -v "${Repo}:/models:rw" $Imagen --add_to_config --config_path /models/config.json --model_name $m --model_path $m
        if ($LASTEXITCODE -ne 0) { Write-Host "No se pudo registrar $m." -ForegroundColor Red; exit 1 }
    }
}
$tam = (Get-ChildItem -Recurse -File $Repo | Measure-Object Length -Sum).Sum / 1GB
Write-Host ("`nListo. Modelos para OVMS: {0:N2} GB en ovms\models" -f $tam) -ForegroundColor Green
Write-Host "Siguiente: preparacion\4_verificar.py"
