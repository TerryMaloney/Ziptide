$Host.UI.RawUI.WindowTitle = "ZIPTIDE LIVE LOG — PRESS CTRL+C AFTER TEST"
Write-Host "Recording ZIPTIDE logcat to:"
Write-Host 'C:\Ziptide\Ziptide\Builds\quest_checkpoint_cf94c608_20260727_192040.log'
Write-Host ""
& 'C:\Android\platform-tools\adb.exe' logcat -v threadtime -s Unity Ziptide 2>&1 |
    Tee-Object -FilePath 'C:\Ziptide\Ziptide\Builds\quest_checkpoint_cf94c608_20260727_192040.log'
