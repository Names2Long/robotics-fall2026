$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (!(Test-Path .venv/Scripts/python.exe)) {
        py -3.12 -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.12, then run the launcher again.' }
    }
    $labPython = '.\.venv\Scripts\python.exe'
    $stamp = '.venv/lab11-requirements.txt'
    if (!(Test-Path $stamp) -or (Get-FileHash $stamp).Hash -ne (Get-FileHash requirements.txt).Hash) {
        & $labPython -m pip install -r requirements.txt
        if ($LASTEXITCODE -ne 0) { throw 'The Lab 11 requirements could not be installed.' }
        Copy-Item requirements.txt $stamp
    }
    & $labPython -m streamlit run app.py --server.address 127.0.0.1 @args
    if ($LASTEXITCODE -ne 0) { throw 'The Lab 11 guide exited with an error.' }
} finally {
    Pop-Location
}
