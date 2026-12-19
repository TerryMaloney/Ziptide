# Runs generate_music.py in the isolated audio venv. All arguments pass straight through.
#   tools/audio_gen/gen.ps1 --prompt "..." --duration 30 --count 3 --loop --name w000_wake
$ErrorActionPreference = 'Stop'
$venvPython = if ($env:ZIPTIDE_AUDIO_VENV) { Join-Path $env:ZIPTIDE_AUDIO_VENV 'Scripts\python.exe' } `
              else { 'C:\ZiptideAI\audio_gen\venv\Scripts\python.exe' }
if (-not (Test-Path $venvPython)) {
    throw "Audio venv not found at $venvPython. Run tools/audio_gen/setup_audio_gen.ps1 first."
}
$env:PYTHONIOENCODING = 'utf-8'
& $venvPython (Join-Path $PSScriptRoot 'generate_music.py') @args
exit $LASTEXITCODE
