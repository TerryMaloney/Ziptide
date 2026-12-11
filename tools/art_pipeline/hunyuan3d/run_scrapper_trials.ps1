# Runs the Scrapper shape trials once the GPU has room. Stops nothing: it waits (up to $MaxWaitMinutes) for at
# least $NeedMiB of free video memory - another project's Ollama models may be holding the card - then runs
# three variants back to back and logs each result. Outputs: C:\ZiptideAI\work\scrapper\out\*.glb + trials.log
param([int]$NeedMiB = 7000, [int]$MaxWaitMinutes = 240)
$ErrorActionPreference = 'Continue'
$py = 'C:\ZiptideAI\repos\Hunyuan3D-2\.venv\Scripts\python.exe'
$views = 'C:\ZiptideAI\work\scrapper\views'
$out = 'C:\ZiptideAI\work\scrapper\out'
$log = 'C:\ZiptideAI\work\scrapper\trials.log'
New-Item -ItemType Directory -Force $out | Out-Null
$env:HY3DGEN_MODELS = 'D:\ZiptideAI\models'
$env:PYTHONUNBUFFERED = '1'

function Write-TrialLog([string]$m) { $line = "{0}  {1}" -f (Get-Date).ToString('HH:mm:ss'), $m; Add-Content $log $line; $line }
function Get-FreeMiB { $q = & nvidia-smi --query-gpu=memory.total,memory.used --format=csv,noheader,nounits; $p = $q -split ','; [int]$p[0] - [int]$p[1] }

Write-TrialLog "waiting for $NeedMiB MiB free (now $(Get-FreeMiB))"
$deadline = (Get-Date).AddMinutes($MaxWaitMinutes)
while ((Get-FreeMiB) -lt $NeedMiB) {
    if ((Get-Date) -gt $deadline) { Write-TrialLog "gave up: GPU never had $NeedMiB MiB free"; exit 2 }
    Start-Sleep -Seconds 30
}
Write-TrialLog "GPU free: $(Get-FreeMiB) MiB - starting"

$trials = @(
    @{ name = 'mv4'; args = @('mv', $views, "$out\scrapper_mv4.glb", 'front=front_mirrored.png', 'left=left.png', 'back=back_mirrored.png', 'right=right.png') },
    @{ name = 'mv3'; args = @('mv', $views, "$out\scrapper_mv3.glb", 'front=front_mirrored.png', 'left=left.png', 'right=right.png') },
    @{ name = 'hero'; args = @('one', $views, "$out\scrapper_hero.glb", 'hero.png') }
)
foreach ($t in $trials) {
    Write-TrialLog "run $($t.name)"
    $result = & $py C:\ZiptideAI\scripts\gen_shape.py @($t.args) 2>&1 | ForEach-Object { "$_" }
    $result | Select-String -Pattern '^done|Error|error|Traceback|out of memory' | ForEach-Object { Write-TrialLog "  $($_.Line)" }
    Write-TrialLog "exit $LASTEXITCODE"
}
Write-TrialLog "all trials finished"
