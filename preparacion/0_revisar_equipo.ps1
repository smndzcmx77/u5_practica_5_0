# Unidad 5 · Paso 0: revisa si tu equipo cumple los requisitos ANTES de instalar
# Uso: clic derecho > Ejecutar con PowerShell, o desde PowerShell:
#   powershell -ExecutionPolicy Bypass -File preparacion\0_revisar_equipo.ps1
$Raiz = Split-Path -Parent $PSScriptRoot
$fallas = 0
function Linea($estado, $texto) {
    $color = @{ "OK" = "Green"; "FALTA" = "Red"; "AVISO" = "Yellow" }[$estado]
    Write-Host ("[{0,-5}] {1}" -f $estado, $texto) -ForegroundColor $color
    if ($estado -eq "FALTA") { $script:fallas++ }
}

Write-Host "`n=== Unidad 5 · Revisión del equipo ===`n" -ForegroundColor Cyan

# Windows
$os = Get-CimInstance Win32_OperatingSystem
$build = [int]$os.BuildNumber
if ($os.OSArchitecture -notmatch "64") { Linea "FALTA" "Windows de 64 bits (tienes $($os.OSArchitecture))" }
elseif ($build -ge 22631) { Linea "OK" "$($os.Caption) · compilación $build" }
elseif ($build -ge 22000) { Linea "FALTA" "$($os.Caption) · compilación $build: Docker pide Windows 11 23H2 (22631) o más. Actualiza Windows." }
elseif ($build -ge 19045) { Linea "AVISO" "$($os.Caption) · compilación $build: Windows 10 22H2 es el mínimo de Docker y ya no recibe soporte de Microsoft. Si puedes, actualiza a Windows 11." }
else { Linea "FALTA" "$($os.Caption) · compilación $build: Docker pide Windows 10 22H2 (19045) o Windows 11 23H2. Actualiza Windows." }

# Servicio "Servidor" (LanmanServer): Docker Desktop lo necesita
$srv = Get-Service LanmanServer -ErrorAction SilentlyContinue
if ($srv -and $srv.StartType -eq "Automatic") { Linea "OK" "Servicio Servidor (LanmanServer) en automático" }
else { Linea "AVISO" "El servicio Servidor (LanmanServer) no está en automático; Docker lo necesita (manual, problemas comunes)." }

# CPU, RAM
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
Linea "OK" "Procesador: $($cpu.Name.Trim()) · $($cpu.NumberOfCores) núcleos / $($cpu.NumberOfLogicalProcessors) hilos"
$ram = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)
if ($ram -ge 15) { Linea "OK" "RAM: $ram GB" }
elseif ($ram -ge 7.5) { Linea "AVISO" "RAM: $ram GB. Alcanza, pero cierra otros programas durante las prácticas." }
else { Linea "FALTA" "RAM: $ram GB. Se necesitan al menos 8 GB." }

# Disco donde está esta carpeta
$letra = (Get-Item $Raiz).PSDrive.Name
$libre = [math]::Round((Get-PSDrive $letra).Free / 1GB, 1)
if ($libre -ge 25) { Linea "OK" "Espacio libre en ${letra}: $libre GB" }
elseif ($libre -ge 18) { Linea "AVISO" "Espacio libre en ${letra}: $libre GB. Justo: se recomiendan 25 GB." }
else { Linea "FALTA" "Espacio libre en ${letra}: $libre GB. Se necesitan unos 20 GB; se recomiendan 25 GB." }

# Ruta sin espacios raros ni acentos
if ($Raiz -match "[^\x00-\x7F]") { Linea "AVISO" "La carpeta '$Raiz' tiene acentos o ñ. Muévela a C:\IA\unidad5 para evitar errores." }
else { Linea "OK" "Carpeta del kit: $Raiz" }

# Virtualización (Docker la necesita)
$hyper = (Get-CimInstance Win32_ComputerSystem).HypervisorPresent
if ($hyper -or $cpu.VirtualizationFirmwareEnabled) { Linea "OK" "Virtualización habilitada" }
else { Linea "FALTA" "La virtualización está deshabilitada. Actívala en el BIOS/UEFI (Intel VT-x). Ver manual, "Problemas comunes"." }

# Python
$py = $null
try { $py = (& py -3.13 --version) 2>&1 } catch { }
if ($py -notmatch "Python 3\.13\.") { $py = $null; try { $py = (& python --version) 2>&1 } catch { } }
if ($py -match "Python 3\.(1[0-3])\.") { Linea "OK" "$py" }
elseif ($py -match "Python 3\.(1[4-9])\.") { Linea "AVISO" "$py es muy nuevo para algunas librerías. Instala Python 3.13 (manual, paso 1)." }
elseif ($py -match "Python") { Linea "FALTA" "$py es muy viejo. Instala Python 3.13 (manual, paso 1)." }
else { Linea "FALTA" "Python no está instalado o no está en el PATH (manual, paso 1)." }

# WSL
$wsl = $null
try { $wsl = (wsl --version 2>$null) -join " " } catch { }
$wsl = $wsl -replace "`0", ""
if ($wsl -match "WSL[^0-9]*([0-9]+\.[0-9]+\.[0-9]+)") { Linea "OK" "WSL $($Matches[1])" }
else { Linea "FALTA" "WSL 2 no está instalado o está desactualizado (manual, paso 1)." }

# Docker
$dv = $null
try { $dv = (docker --version) 2>$null } catch { }
if ($dv) {
    Linea "OK" "$dv"
    docker info --format "{{.MemTotal}}" 2>$null | ForEach-Object {
        if ($_ -match "^\d+$") { Linea "OK" ("Docker corriendo · memoria asignada: {0:N1} GB" -f ([double]$_ / 1GB)) }
    }
    if ($LASTEXITCODE -ne 0) { Linea "AVISO" "Docker está instalado pero no está corriendo: abre Docker Desktop." }
} else { Linea "FALTA" "Docker Desktop no está instalado (manual, paso 1)." }

# NPU / GPU (informativo)
$npu = Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.FriendlyName -match "NPU|AI Boost" }
if ($npu) { Linea "OK" "NPU: $($npu[0].FriendlyName)" } else { Linea "AVISO" "No se detectó NPU (normal si tu procesador no es Core Ultra)." }
Get-CimInstance Win32_VideoController | Where-Object { $_.Name -notmatch "Basic|Remote" } | ForEach-Object { Linea "OK" "GPU: $($_.Name)" }

Write-Host ""
if ($fallas -eq 0) { Write-Host "Tu equipo está listo para seguir con la instalación." -ForegroundColor Green }
else { Write-Host "$fallas punto(s) por resolver. Revisa el manual antes de continuar." -ForegroundColor Red }
Write-Host ""
