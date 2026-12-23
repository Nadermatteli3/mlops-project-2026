$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
function Run([string]$exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "$exe a échoué ($LASTEXITCODE)." }
}
if (-not (Test-Path .git)) {
    Run git @("init","-b","feature/final-binome")
    if (Test-Path "../SmartMaintain.bundle") {
        Run git @("fetch","../SmartMaintain.bundle","refs/heads/feature/final-binome")
        Run git @("reset","--mixed","FETCH_HEAD")
    }
}
if (-not (Test-Path ".bootstrap/Scripts/poetry.exe")) {
    Run py @("-3.12","-m","venv",".bootstrap")
    Run ".bootstrap/Scripts/python.exe" @("-m","pip","install","poetry==2.5.3")
}
$env:POETRY_VIRTUALENVS_IN_PROJECT="true"
$poetry=(Resolve-Path ".bootstrap/Scripts/poetry.exe").Path
Run $poetry @("env","use",(py -3.12 -c "import sys; print(sys.executable)"))
Run $poetry @("install","--no-interaction")
if (Test-Path "../smartmaintain-dvc-cache") {
    Run $poetry @("run","dvc","pull","-r","portable")
} else {
    Run $poetry @("run","python","-m","smartmaintain.cli","fetch")
}
Run $poetry @("run","dvc","repro")
Run $poetry @("run","python","-m","smartmaintain.cli","register")
Run $poetry @("run","python","-m","smartmaintain.cli","monitor","--scenario","temperature")
Run $poetry @("run","pre-commit","install")
Write-Host "Prêt. Démarrer Docker Desktop puis : docker compose up --build -d --wait"
