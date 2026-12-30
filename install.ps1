$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or
    ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64' -and $env:PROCESSOR_ARCHITEW6432 -ne 'AMD64')) {
    throw 'Requer Windows x86-64.'
}

$base = Join-Path $env:LOCALAPPDATA 'tothless'
$venv = Join-Path $base 'venv'
$marker = Join-Path $venv '.tothless'
$bin = Join-Path $base 'bin'
$entry = Join-Path $bin 'tothless.cmd'
$launcher = '@"%~dp0..\venv\Scripts\tothless.exe" %*'
foreach ($path in @($base, $venv, (Join-Path $venv 'Scripts'), $bin, $entry)) {
    $item = Get-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
    if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Link recusado em $path."
    }
}
if ((Test-Path -LiteralPath $venv) -and !(Test-Path -LiteralPath $marker -PathType Leaf)) {
    throw "Ambiente desconhecido em $venv."
}
$existing = Get-Command tothless -ErrorAction SilentlyContinue
if ($existing -and $existing.Path -ne $entry) {
    throw "Outro comando tothless já existe ($($existing.CommandType) $($existing.Source)). Instalação interrompida."
}
if ((Test-Path -LiteralPath $entry) -and [IO.File]::ReadAllText($entry) -cne $launcher) {
    throw "Arquivo existente em $entry."
}

$interpreter = Join-Path $venv 'Scripts\python.exe'
if ((Test-Path -LiteralPath $entry) -and (Test-Path -LiteralPath $interpreter)) {
    & $interpreter -I (Join-Path $PSScriptRoot 'upgrade.py')
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao atualizar o Tothless.' }
    return
}

function Find-SetupPython {
    $check = 'import sys, importlib.util as u; sys.exit(sys.version_info < (3, 12) or not u.find_spec(''venv'') or not u.find_spec(''ensurepip''))'
    foreach ($name in @('py.exe', 'python.exe', "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe", "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe")) {
        $command = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if (!$command -or $command.Path -like '*\Microsoft\WindowsApps\python.exe') { continue }
        & $command.Path -I -c $check
        if ($LASTEXITCODE -eq 0) { return $command.Path }
    }
}

$python = Find-SetupPython
if (!$python) {
    if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) {
        throw 'Instale Python 3.12+ com venv e pip ou habilite o WinGet.'
    }
    if ((Read-Host 'Instalar Python 3.12 via WinGet para o seu perfil? [s/N]') -ne 's') {
        throw 'Instalação cancelada.'
    }
    winget.exe install --exact --id Python.Python.3.12 --source winget --scope user
    if ($LASTEXITCODE -ne 0) { throw 'Falha no WinGet.' }
    $python = Find-SetupPython
    if (!$python) { throw 'Reabra o terminal e execute o instalador novamente.' }
}

if (!(Test-Path -LiteralPath $venv)) {
    [IO.Directory]::CreateDirectory($venv) | Out-Null
    [IO.File]::WriteAllText($marker, '')
}
& $python -I -m venv $venv
if ($LASTEXITCODE -ne 0) { throw 'Falha ao criar o ambiente virtual.' }
$interpreter = Join-Path $venv 'Scripts\python.exe'
if (Get-Command uv.exe -ErrorAction SilentlyContinue) {
    uv.exe pip install --python $interpreter --reinstall-package tothless $PSScriptRoot
} else {
    & $interpreter -I -m pip --isolated install --upgrade $PSScriptRoot
}
if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar tothless.' }
& (Join-Path $venv 'Scripts\tothless.exe') --help | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Falha ao verificar o CLI.' }

& $interpreter -I -c 'import sys; from config_setup.updates import register; register(sys.argv[1])' (Join-Path $PSScriptRoot 'dist')
if ($LASTEXITCODE -ne 0) { Write-Warning 'Origem local não registrada. Consulte tl update --help.' }
[IO.Directory]::CreateDirectory($bin) | Out-Null
function New-TothlessLauncher([string]$Destination) {
    $file = [IO.File]::Open($Destination, 'CreateNew', 'Write')
    try {
        $bytes = [Text.Encoding]::ASCII.GetBytes($launcher)
        $file.Write($bytes, 0, $bytes.Length)
    } finally { $file.Dispose() }
}
if (!(Test-Path -LiteralPath $entry)) { New-TothlessLauncher $entry }
Write-Host "CLI instalado em $entry"
$short = Join-Path $bin 'tl.cmd'
$other = Get-Command tl -ErrorAction SilentlyContinue
$item = Get-Item -LiteralPath $short -Force -ErrorAction SilentlyContinue
if ($other -and $other.Path -ne $short) {
    Write-Warning "Atalho tl ocupado ($($other.CommandType) $($other.Source)). Use tothless."
} elseif (!$item) {
    New-TothlessLauncher $short
    Write-Host "Atalho instalado em $short"
} elseif ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
          [IO.File]::ReadAllText($short) -cne $launcher) {
    Write-Warning "Arquivo existente em $short. Use tothless."
}
Write-Host "Use tothless detect --target windows."
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (($userPath -split ';') -notcontains $bin) {
    if ((Read-Host "Adicionar $bin ao PATH do usuário? [s/N]") -ne 's') { return }
    $newPath = if ($userPath) { "$userPath;$bin" } else { $bin }
    [Environment]::SetEnvironmentVariable('Path', $newPath, 'User')
}
if (($env:Path -split ';') -notcontains $bin) { $env:Path += ";$bin" }
