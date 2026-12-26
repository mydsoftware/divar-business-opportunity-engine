# Creates/updates the least-privilege app role and local database, then writes DATABASE_URL to .env.
$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$serviceName = "postgresql-x64-16"
$service = Get-Service -Name $serviceName -ErrorAction SilentlyContinue
if (-not $service) {
    throw "PostgreSQL 16 service was not found. Run scripts\windows\install-postgresql.ps1 first."
}

if ($service.Status -ne "Running") {
    Write-Host "Starting PostgreSQL service..."
    Start-Service -Name $serviceName
    $service = Get-Service -Name $serviceName
    $service.WaitForStatus([System.ServiceProcess.ServiceControllerStatus]::Running, [TimeSpan]::FromSeconds(30))
}

$binDirectory = "C:\Program Files\PostgreSQL\16\bin"
$psql = Join-Path $binDirectory "psql.exe"
$createdb = Join-Path $binDirectory "createdb.exe"
if (-not (Test-Path $psql)) {
    $command = Get-Command psql.exe -ErrorAction SilentlyContinue
    if ($command) { $psql = $command.Source }
}
if (-not (Test-Path $createdb)) {
    $command = Get-Command createdb.exe -ErrorAction SilentlyContinue
    if ($command) { $createdb = $command.Source }
}
if (-not (Test-Path $psql) -or -not (Test-Path $createdb)) {
    throw "PostgreSQL command-line tools were not found. Re-run the installer and select Command Line Tools."
}

$secureAdminPassword = Read-Host "Enter the PostgreSQL postgres-superuser password" -AsSecureString
$adminPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureAdminPassword)
$adminPassword = $null
$appPassword = $null

try {
    $adminPassword = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($adminPointer)
    $env:PGPASSWORD = $adminPassword

    $psqlArgs = @("-X", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1", "-p", "5432", "-U", "postgres", "-d", "postgres", "-w", "-A", "-t")
    & $psql @psqlArgs -c "SELECT 1;"
    if ($LASTEXITCODE -ne 0) {
        throw "Could not authenticate to PostgreSQL as postgres. Check the password and service status."
    }

    $roleExists = & $psql @psqlArgs -c "SELECT 1 FROM pg_roles WHERE rolname = 'app';"
    if ($LASTEXITCODE -ne 0) { throw "Could not inspect PostgreSQL roles." }

    [byte[]]$randomBytes = New-Object -TypeName System.Byte[] -ArgumentList 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($randomBytes) } finally { $rng.Dispose() }
    $appPassword = [Convert]::ToBase64String($randomBytes).TrimEnd("=").Replace("+", "-").Replace("/", "_")
    $sqlPassword = $appPassword.Replace("'", "''")

    if (($roleExists | Out-String).Trim() -eq "1") {
        $roleSql = "ALTER ROLE app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '$sqlPassword';"
    } else {
        $roleSql = "CREATE ROLE app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '$sqlPassword';"
    }
    # Send the password-bearing SQL over stdin rather than exposing it in the psql command line.
    $roleSql | & $psql @psqlArgs
    if ($LASTEXITCODE -ne 0) { throw "Could not create or update the app database role." }

    $databaseExists = & $psql @psqlArgs -c "SELECT 1 FROM pg_database WHERE datname = 'business_engine';"
    if ($LASTEXITCODE -ne 0) { throw "Could not inspect PostgreSQL databases." }

    if (($databaseExists | Out-String).Trim() -eq "1") {
        & $psql @psqlArgs -c "ALTER DATABASE business_engine OWNER TO app;"
        if ($LASTEXITCODE -ne 0) { throw "Could not update business_engine database ownership." }
    } else {
        & $createdb -h "127.0.0.1" -p "5432" -U "postgres" -w -O "app" "business_engine"
        if ($LASTEXITCODE -ne 0) { throw "Could not create business_engine database." }
    }

    $envPath = Join-Path $repoRoot ".env"
    if (-not (Test-Path $envPath)) {
        Copy-Item (Join-Path $repoRoot ".env.example") $envPath
    }

    $databaseUrl = "DATABASE_URL=postgresql://app:$appPassword@127.0.0.1:5432/business_engine"
    $lines = [System.Collections.Generic.List[string]]::new()
    $databaseUrlWritten = $false
    foreach ($line in (Get-Content -LiteralPath $envPath)) {
        if ($line -match "^DATABASE_URL=") {
            if (-not $databaseUrlWritten) {
                $lines.Add($databaseUrl)
                $databaseUrlWritten = $true
            }
        } elseif ($line -match "^REDIS_URL=") {
            $lines.Add("# REDIS_URL=redis://127.0.0.1:6379/0  # deferred until queue/worker implementation")
        } else {
            $lines.Add($line)
        }
    }
    if (-not $databaseUrlWritten) { $lines.Add($databaseUrl) }

    $utf8NoBom = New-Object -TypeName System.Text.UTF8Encoding -ArgumentList $false
    [System.IO.File]::WriteAllText($envPath, ($lines -join [Environment]::NewLine) + [Environment]::NewLine, $utf8NoBom)

    Write-Host "PostgreSQL role 'app' and database 'business_engine' are ready."
    Write-Host "DATABASE_URL has been written to .env. The generated password was not displayed."
    Write-Host "Run scripts\windows\test-local-postgres.ps1 to verify the driver and connection."
}
finally {
    Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
    if ($adminPointer -ne [IntPtr]::Zero) {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($adminPointer)
    }
    $adminPassword = $null
    $appPassword = $null
    $secureAdminPassword.Dispose()
}
