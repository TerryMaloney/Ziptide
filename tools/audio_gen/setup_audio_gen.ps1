# One-time setup of the local Stable Audio Open venv (outside the repo, beside the other AI tools).
# Re-running is safe: it reuses the venv and upgrades packages.
param(
    [string]$Root = 'C:\ZiptideAI\audio_gen',
    [string]$Python = 'C:\ZiptideAI\python\cpython-3.11.18-windows-x86_64-none\python.exe',
    [string]$TorchIndex = 'https://download.pytorch.org/whl/cu128'
)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force $Root | Out-Null
$venv = Join-Path $Root 'venv'
if (-not (Test-Path (Join-Path $venv 'Scripts\python.exe'))) { & $Python -m venv $venv }
$vp = Join-Path $venv 'Scripts\python.exe'
& $vp -m pip install --upgrade pip wheel
& $vp -m pip install torch torchaudio --index-url $TorchIndex
& $vp -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')
& $vp -c "import torch; print('cuda', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')"
Write-Host ''
Write-Host 'Next (once): accept the licence at https://huggingface.co/stabilityai/stable-audio-open-1.0'
Write-Host "then log in with a READ token:  & '$venv\Scripts\hf.exe' auth login"
