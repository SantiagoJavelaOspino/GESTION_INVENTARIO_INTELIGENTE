<#
.SYNOPSIS
  S4-6 / NFR-01: smoke + carga Locust contra un backend LOCAL con PostgreSQL de PRUEBA.

.DESCRIPTION
  1. Rechaza hosts que no sean locales y bases de datos que no sean locales o cuyo nombre
     no contenga "test".
  2. Aplica migraciones (alembic upgrade head) en esa base y arranca uvicorn con ella.
  3. Smoke sintético: registro -> producto (stock 25) -> venta de 4 -> stock 21. Si falla, aborta.
  4. Ejecuta Locust headless y guarda CSV/HTML bajo docs/audits/evidence/<Label>-locust/.
  5. Escribe docs/audits/evidence/<Label>-locust-results.md con p95 real y estado NFR-01.
  Nunca lee .env ni imprime secretos; SECRET_KEY es aleatoria por corrida.

.EXAMPLE
  .\scripts\run_s4_6_locust.ps1 -DatabaseUrl "postgresql://gestion_user:gestion_pass@localhost:5432/gestion_neiva_test"
#>
param(
    [Parameter(Mandatory = $true)][string]$DatabaseUrl,
    [string]$HostUrl = "http://127.0.0.1:8000",
    [int]$Users = 50,
    [int]$SpawnRate = 10,
    [string]$RunTime = "3m",
    [string]$Label = (Get-Date -Format "yyyy-MM-dd")
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Venv = Join-Path $Root ".venv\Scripts"
$LocalHosts = @("localhost", "127.0.0.1", "::1", "[::1]")
$CheckoutName = "/api/v1/ventas/[empresa_id]"
$ThresholdMs = 300

# --- 1. Preflight de entorno -------------------------------------------------------------
$hostUri = [Uri]$HostUrl
if ($LocalHosts -notcontains $hostUri.Host) { throw "Host no local rechazado: $($hostUri.Host)" }
if ($DatabaseUrl -notmatch '^postgres(ql)?(\+\w+)?://[^@]*@(?<h>[^:/]+)(:\d+)?/(?<db>[^?]+)') {
    throw "DATABASE_URL debe ser PostgreSQL"
}
$dbHost = $Matches.h
$dbName = $Matches.db
if ($LocalHosts -notcontains $dbHost) { throw "Base de datos no local rechazada: $dbHost" }
if ($dbName -notmatch 'test') { throw "La base '$dbName' no es de prueba (debe contener 'test')" }

$EvidenceDir = Join-Path $Root "docs\audits\evidence\$Label-locust"
New-Item -ItemType Directory -Force $EvidenceDir | Out-Null
$LogDir = Join-Path $env:TEMP "gin-s4-6-locust"
New-Item -ItemType Directory -Force $LogDir | Out-Null

$saved = @{}
foreach ($k in "DATABASE_URL", "SECRET_KEY", "ENVIRONMENT", "HEALTH_REQUIRE_REDIS", "METRICS_ENABLED") {
    $saved[$k] = [Environment]::GetEnvironmentVariable($k, "Process")
}
$env:DATABASE_URL = $DatabaseUrl
$env:SECRET_KEY = [Guid]::NewGuid().ToString("N") + [Guid]::NewGuid().ToString("N")
$env:ENVIRONMENT = "test"
$env:HEALTH_REQUIRE_REDIS = "false"
$env:METRICS_ENABLED = "true"

$server = $null
try {
    # --- 2. Migraciones y backend ------------------------------------------------------
    # alembic/locust escriben su log por stderr; en PowerShell 5.1 eso no debe ser terminante.
    $ErrorActionPreference = "Continue"
    Push-Location $Root
    & "$Venv\alembic.exe" upgrade head 2>&1 | ForEach-Object { "$_" } | Out-Host
    $alembicExit = $LASTEXITCODE
    Pop-Location
    $ErrorActionPreference = "Stop"
    if ($alembicExit -ne 0) { throw "alembic upgrade head falló" }

    $server = Start-Process -FilePath "$Venv\uvicorn.exe" `
        -ArgumentList "app.main:app", "--host", $hostUri.Host, "--port", $hostUri.Port, "--log-level", "warning" `
        -WorkingDirectory $Root -PassThru -WindowStyle Hidden `
        -RedirectStandardOutput "$LogDir\uvicorn.out.log" -RedirectStandardError "$LogDir\uvicorn.err.log"

    $ready = $false
    for ($i = 0; $i -lt 60; $i++) {
        try {
            $r = Invoke-WebRequest "$HostUrl/health/ready" -UseBasicParsing -TimeoutSec 2
            if ($r.StatusCode -eq 200) { $ready = $true; break }
        } catch { Start-Sleep -Milliseconds 500 }
    }
    if (-not $ready) { throw "El backend no respondió /health/ready (ver $LogDir)" }

    # --- 3. Smoke sintético ------------------------------------------------------------
    $id = [Guid]::NewGuid().ToString("N").Substring(0, 10)
    $reg = Invoke-RestMethod "$HostUrl/api/v1/auth/registro-completo" -Method Post -ContentType "application/json" -Body (@{
        nombre_comercial = "Tienda Smoke $id"; nit_o_cedula = "smoke-$id"
        email = "smoke_$id@stress-tienda.com"; password = "SmokePassword123!"; rol = "admin"
    } | ConvertTo-Json)
    $auth = @{ Authorization = "Bearer $($reg.access_token)" }
    $empresa = $reg.usuario.empresa_id
    $prod = Invoke-RestMethod "$HostUrl/api/v1/productos" -Method Post -Headers $auth -ContentType "application/json" -Body (@{
        nombre = "Producto Smoke $id"; codigo_barras = "smoke-$id"; precio_costo = 3000; precio_venta = 4500
        cantidad_actual = 25; unidad_medida = "unidad"
    } | ConvertTo-Json)
    $venta = Invoke-RestMethod "$HostUrl/api/v1/ventas/$empresa" -Method Post -Headers $auth -ContentType "application/json" -Body (@{
        detalles = @(@{ producto_id = $prod.id; cantidad = 4 })
    } | ConvertTo-Json -Depth 4)
    $after = Invoke-RestMethod "$HostUrl/api/v1/productos/$($prod.id)" -Headers $auth
    if ([decimal]$after.cantidad_actual -ne 21 -or [decimal]$venta.total -ne 18000) {
        throw "Smoke falló: stock=$($after.cantidad_actual) total=$($venta.total) (esperado 21 / 18000)"
    }
    Write-Host "Smoke OK: registro -> producto -> venta (total 18000, stock 25 -> 21)"

    # --- 4. Locust ---------------------------------------------------------------------
    $started = Get-Date
    $ErrorActionPreference = "Continue"
    & "$Venv\locust.exe" -f (Join-Path $Root "tests\stress\locustfile.py") --headless `
        -u $Users -r $SpawnRate -t $RunTime --host $HostUrl --only-summary `
        --csv (Join-Path $EvidenceDir "locust") --html (Join-Path $EvidenceDir "locust-report.html") `
        2> "$LogDir\locust.err.log"
    $locustExit = $LASTEXITCODE
    $ErrorActionPreference = "Stop"
    $finished = Get-Date
} finally {
    if ($server -and -not $server.HasExited) { Stop-Process -Id $server.Id -Force }
    foreach ($k in $saved.Keys) { [Environment]::SetEnvironmentVariable($k, $saved[$k], "Process") }
}

# --- 5. Resumen ----------------------------------------------------------------------------
$stats = Import-Csv (Join-Path $EvidenceDir "locust_stats.csv")
$checkout = $stats | Where-Object { $_.Name -eq $CheckoutName }
$aggregate = $stats | Where-Object { $_.Name -eq "Aggregated" }
if (-not $checkout) { throw "No hay estadísticas de checkout en locust_stats.csv" }

$p95 = [double]$checkout.'95%'
$failures = [int]$checkout.'Failure Count'
$total = [int]$aggregate.'Request Count'
$totalFailures = [int]$aggregate.'Failure Count'
if ($p95 -lt $ThresholdMs -and $failures -eq 0 -and $locustExit -eq 0) { $status = "PASS" }
elseif ($p95 -lt $ThresholdMs) { $status = "PARTIAL" }
else { $status = "FAIL" }

$rows = $stats | ForEach-Object {
    $endpoint = ("$($_.Type) $($_.Name)").Trim()
    "| ``$endpoint`` | $($_.'Request Count') | $($_.'Failure Count') | $($_.'50%') | $($_.'95%') | $($_.'99%') | $([math]::Round([double]$_.'Max Response Time')) | $([math]::Round([double]$_.'Requests/s', 2)) |"
}
$py = (& "$Venv\python.exe" --version) 2>&1
$locustVersion = (& "$Venv\locust.exe" --version) 2>&1
$commit = (git -C $Root rev-parse --short HEAD)

@"
# Evidencia NFR-01 — Carga Locust ($Label)

| Campo | Valor |
|---|---|
| Estado NFR-01 | **``$status``** (checkout p95 **$p95 ms** frente a umbral < $ThresholdMs ms; fallos checkout: $failures) |
| Fecha / ventana | $($started.ToString("yyyy-MM-dd HH:mm:ss")) → $($finished.ToString("HH:mm:ss")) (hora local) |
| Commit | ``$commit`` |
| Host | ``$HostUrl`` (uvicorn, 1 proceso, local) |
| Base de datos | PostgreSQL 16 local de prueba (``$dbName``), migrada con ``alembic upgrade head`` |
| Carga | $Users usuarios, spawn $SpawnRate/s, duración $RunTime, pausa 1–3 s por usuario |
| Peticiones totales / fallos | $total / $totalFailures |
| Smoke previo | registro → producto (stock 25) → venta de 4 → stock 21, total 18000: OK |
| Herramientas | $py; $locustVersion |
| Datos | sintéticos (``@stress-tienda.com``), una tienda por usuario virtual |

| Endpoint | Peticiones | Fallos | p50 ms | p95 ms | p99 ms | Máx ms | req/s |
|---|---:|---:|---:|---:|---:|---:|---:|
$($rows -join "`n")

Artefactos: [``$Label-locust/locust_stats.csv``](./$Label-locust/locust_stats.csv),
[``locust_stats_history.csv``](./$Label-locust/locust_stats_history.csv),
[``locust_failures.csv``](./$Label-locust/locust_failures.csv),
[``locust-report.html``](./$Label-locust/locust-report.html).

Reproducir: ``.\scripts\run_s4_6_locust.ps1 -DatabaseUrl <postgres local de prueba> -Users $Users -SpawnRate $SpawnRate -RunTime $RunTime``.
Limitación: medición en una sola máquina de desarrollo (cliente y servidor comparten CPU); no
representa la latencia de red ni el hardware de producción.
"@ | Set-Content -Encoding utf8 (Join-Path $Root "docs\audits\evidence\$Label-locust-results.md")

Write-Host "NFR-01 $status | checkout p95=$p95 ms | fallos=$failures | total=$total"
if ($status -eq "FAIL") { exit 1 }
