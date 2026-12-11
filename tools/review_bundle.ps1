<#
.SYNOPSIS
Packs part of Ziptide into one Markdown file for an outside reviewer (Gemini / Antigravity).

.DESCRIPTION
Read-only: changes nothing in the repo. Bundles the code and text files under -Paths, every .asmdef,
Packages/manifest.json, ProjectVersion.txt, the architecture contract from CLAUDE.md and the git diff
against -DiffBase, with line numbers so findings can cite file:line. A reviewer prompt at the top asks
for JSON findings the builder agent can act on. Refuses to write a bundle over -MaxTokens (the whole
repo does not fit: C# alone is ~2M tokens and scenes ~8M), and lists the largest files instead.
Scene/prefab/asset YAML is left out unless -IncludeYaml is given.

Output goes to Ziptide/Builds/review/ (git-ignored) unless -OutFile is given.

.EXAMPLE
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\review_bundle.ps1 -Paths Ziptide/Assets/Ziptide/Scripts/Gameplay/Travel -Question "Can a failed load leave the rig without input?"

.EXAMPLE
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\review_bundle.ps1 -Paths Ziptide/Assets/Ziptide/Scripts -DiffBase origin/main -Question "Red-team this branch before merge."
#>
param(
    [Parameter(Mandatory = $true)][string[]]$Paths,
    [string]$Question = 'General red-team review: correctness, lifecycle and event-subscription leaks, per-frame allocations, Quest performance, and violations of the project contracts.',
    [string]$DiffBase = 'HEAD',
    [switch]$IncludeYaml,
    [switch]$NoLineNumbers,
    [int]$MaxTokens = 800000,
    [string]$OutFile = ''
)
$ErrorActionPreference = 'Stop'
$previousEncoding = [Console]::OutputEncoding
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

$repo = (Resolve-Path (Split-Path $PSScriptRoot -Parent)).Path
$project = Join-Path $repo 'Ziptide'
$textExtensions = @('.cs', '.asmdef', '.asmref', '.json', '.md', '.txt', '.shader', '.hlsl', '.cginc', '.compute',
    '.uss', '.uxml', '.py', '.ps1', '.yml', '.yaml', '.inputactions')
$yamlExtensions = @('.unity', '.prefab', '.asset', '.mat', '.controller', '.overrideController', '.anim')
$skipFolders = '[\\/](Library|Temp|Builds|Logs|obj|UserSettings)[\\/]'
$maxFileBytes = 2MB

$languages = @{
    '.cs' = 'csharp'; '.json' = 'json'; '.asmdef' = 'json'; '.asmref' = 'json'; '.inputactions' = 'json'
    '.md' = 'markdown'; '.py' = 'python'; '.ps1' = 'powershell'; '.uss' = 'css'; '.uxml' = 'xml'
    '.shader' = 'hlsl'; '.hlsl' = 'hlsl'; '.cginc' = 'hlsl'; '.compute' = 'hlsl'; '.yml' = 'yaml'; '.yaml' = 'yaml'
}
function Get-Language([string]$extension) {
    $key = $extension.ToLowerInvariant()
    if ($languages.ContainsKey($key)) { return $languages[$key] }
    if ($yamlExtensions -contains $extension) { return 'yaml' }
    return ''
}
function Get-Fence([string]$text) {
    $longest = 2
    foreach ($m in [regex]::Matches($text, '`{3,}')) { if ($m.Length -gt $longest) { $longest = $m.Length } }
    return ('`' * ($longest + 1))
}
function Get-RepoRelative([string]$fullPath) {
    return $fullPath.Substring($repo.Length).TrimStart('\', '/').Replace('\', '/')
}
function Format-Block([string]$label, [string]$language, [string]$text, [bool]$numbered) {
    $body = $text -replace "`r`n", "`n"
    if ($numbered) {
        $i = 0
        $body = (($body -split "`n") | ForEach-Object { $i++; '{0,5}| {1}' -f $i, $_ }) -join "`n"
    }
    $fence = Get-Fence $body
    return "### $label`n$fence$language`n$body`n$fence`n"
}
function Invoke-Git([string[]]$arguments) {
    # Windows PowerShell 5.1 turns native stderr (git's CRLF warnings) into errors; keep stdout only.
    $ErrorActionPreference = 'Continue'
    $raw = & git -C $repo @arguments 2>&1
    $code = $LASTEXITCODE
    $stdout = @($raw | Where-Object { $_ -isnot [System.Management.Automation.ErrorRecord] } | ForEach-Object { [string]$_ })
    $stderr = @($raw | Where-Object { $_ -is [System.Management.Automation.ErrorRecord] } | ForEach-Object { $_.ToString() })
    if ($code -ne 0) { throw "git $($arguments -join ' ') failed: $($stderr -join ' ')" }
    return ($stdout -join "`n")
}

try {
    $allowed = if ($IncludeYaml) { $textExtensions + $yamlExtensions } else { $textExtensions }

    # 1. Collect the requested files.
    $files = New-Object System.Collections.Generic.List[string]
    $skipped = New-Object System.Collections.Generic.List[string]
    foreach ($p in $Paths) {
        $candidate = if ([IO.Path]::IsPathRooted($p)) { $p } else { Join-Path $repo $p }
        if (-not (Test-Path -LiteralPath $candidate)) { throw "Path not found: $p" }
        $full = (Resolve-Path -LiteralPath $candidate).Path
        if (-not $full.StartsWith($repo, [StringComparison]::OrdinalIgnoreCase)) { throw "Path is outside the repo: $p" }
        $items = if (Test-Path -LiteralPath $full -PathType Leaf) { @(Get-Item -LiteralPath $full) } else { @(Get-ChildItem -LiteralPath $full -Recurse -File) }
        foreach ($item in $items) {
            if ($item.FullName -match $skipFolders -or $item.Extension -eq '.meta') { continue }
            if ($allowed -notcontains $item.Extension) { continue }
            if ($item.Length -gt $maxFileBytes) { $skipped.Add("$(Get-RepoRelative $item.FullName) ($([int]($item.Length / 1KB)) KB, over the 2 MB per-file limit)"); continue }
            if (-not $files.Contains($item.FullName)) { $files.Add($item.FullName) }
        }
    }
    if ($files.Count -eq 0) { throw 'No reviewable files under -Paths (code/text only; add -IncludeYaml for scenes and prefabs).' }

    # 2. Project context every review needs.
    $branch = Invoke-Git @('rev-parse', '--abbrev-ref', 'HEAD')
    $commit = Invoke-Git @('log', '-1', '--format=%h %s')
    $version = (Select-String -LiteralPath (Join-Path $project 'ProjectSettings/ProjectVersion.txt') -Pattern '^m_EditorVersion:\s*(\S+)').Matches[0].Groups[1].Value
    $claude = [IO.File]::ReadAllText((Join-Path $repo 'CLAUDE.md')) -replace "`r`n", "`n"
    $start = $claude.IndexOf("`n## Architecture")
    $end = $claude.IndexOf("`n## Build / test / verify")
    $contract = if ($start -ge 0 -and $end -gt $start) { $claude.Substring($start, $end - $start).Trim() } else { $claude }
    $contract = $contract -replace '(?m)^(#+) ', '#$1 '   # nest its headings under this section
    $manifest = [IO.File]::ReadAllText((Join-Path $project 'Packages/manifest.json'))
    $asmdefs = @(Get-ChildItem -LiteralPath (Join-Path $project 'Assets') -Recurse -File -Filter '*.asmdef' | Where-Object { $_.FullName -notmatch $skipFolders } | Sort-Object FullName)

    # 3. Diff, scoped to the requested paths; scene YAML left out unless asked for.
    $relativePaths = @($Paths | ForEach-Object { if ([IO.Path]::IsPathRooted($_)) { Get-RepoRelative (Resolve-Path -LiteralPath $_).Path } else { $_.Replace('\', '/') } })
    $exclusions = if ($IncludeYaml) { @() } else { @($yamlExtensions | ForEach-Object { ":(exclude)*$_" }) }
    $diff = Invoke-Git (@('diff', '--no-color', $DiffBase, '--') + $relativePaths + $exclusions)
    $log = if ($DiffBase -ne 'HEAD') { Invoke-Git @('log', '--oneline', "$DiffBase..HEAD", '--') } else { '' }
    $diffTitle = if ($DiffBase -eq 'HEAD') { 'Uncommitted changes (working tree vs HEAD)' } else { "Working tree vs $DiffBase" }

    # 4. Assemble.
    $sb = New-Object System.Text.StringBuilder
    $numbered = -not $NoLineNumbers
    $fileSections = New-Object System.Collections.Generic.List[object]
    foreach ($f in ($files | Sort-Object)) {
        $rel = Get-RepoRelative $f
        $text = [IO.File]::ReadAllText($f)
        $section = Format-Block $rel (Get-Language ([IO.Path]::GetExtension($f))) $text $numbered
        $fileSections.Add([pscustomobject]@{ Path = $rel; Text = $section; Tokens = [int]($section.Length / 3.5) })
    }

    $instructions = @"
## Reviewer instructions (read first)
You are an independent, read-only reviewer for Ziptide, a Meta Quest VR game (Unity $version, URP, OpenXR,
XR Interaction Toolkit, Android/IL2CPP). Another agent (Claude Code) owns the Unity editor and will act on
your findings; Terry verifies on the headset.
- Do not write replacement scripts. Point at problems; a short suggested patch is fine.
- Judge against the project contracts below (persistent _Boot scene vs content-only world scenes,
  TravelCoordinator.TravelTo as the only way to change scenes, no System.Reflection for item creation,
  string-ID factories instead of hard prefab refs, ZIPTIDE: log tags).
- Cite evidence from THIS bundle: the file path and the line number in the left margin. If something you
  need is not in the bundle, name it under "Missing context" instead of guessing.
- If a video, profiler capture or screenshot is attached, tie each finding to a timestamp (mm:ss) or a
  visible marker and say what you saw or heard (frame pacing, judder, comfort, UI legibility, audio sync).
- When a finding depends on a package or SDK API, check current documentation and say which version.
- Answer in this order:
  1. A summary of 3-6 lines.
  2. One json code block holding an array of findings, each exactly this shape:
     {"id":"R-001","severity":"blocker|major|minor|nit","category":"correctness|lifecycle|performance|vr-comfort|ui|audio|architecture|sdk-api|test-gap","file":"<repo path or null>","line":<number or null>,"timestamp":"<mm:ss or null>","problem":"...","evidence":"...","suggested_fix":"...","acceptance":"how to verify the fix: an EditMode test, a ZIPTIDE: log tag, or a headset check","confidence":"high|medium|low"}
  3. Missing context: what you would need to confirm or rule out the open questions.
"@

    [void]$sb.AppendLine('# Ziptide review bundle')
    [void]$sb.AppendLine("- Generated (UTC): $([DateTime]::UtcNow.ToString('yyyy-MM-dd HH:mm'))  Branch: $branch  Commit: $commit")
    [void]$sb.AppendLine("- Scope: $($relativePaths -join ', ')")
    [void]$sb.AppendLine("- Diff base: $DiffBase  Files: $($files.Count)  Scene/prefab YAML: $(if ($IncludeYaml) { 'included' } else { 'excluded' })")
    [void]$sb.AppendLine('- Estimated tokens: @@TOKENS@@')
    if ($skipped.Count -gt 0) { [void]$sb.AppendLine("- Skipped (too large): $($skipped -join '; ')") }
    [void]$sb.AppendLine()
    [void]$sb.AppendLine($instructions)
    [void]$sb.AppendLine("## Question`n$Question`n")
    [void]$sb.AppendLine("## Project contracts (CLAUDE.md excerpt)`n$contract`n")
    [void]$sb.AppendLine("## Engine and packages")
    [void]$sb.AppendLine("Unity $version`n")
    [void]$sb.AppendLine((Format-Block 'Ziptide/Packages/manifest.json' 'json' $manifest $false))
    [void]$sb.AppendLine("## Assembly definitions ($($asmdefs.Count))")
    foreach ($a in $asmdefs) { [void]$sb.AppendLine((Format-Block (Get-RepoRelative $a.FullName) 'json' ([IO.File]::ReadAllText($a.FullName)) $false)) }
    [void]$sb.AppendLine("## $diffTitle")
    if ($log) { [void]$sb.AppendLine("Commits since ${DiffBase}:`n$log`n") }
    if ($diff) { [void]$sb.AppendLine((Format-Block 'diff' 'diff' $diff $false)) } else { [void]$sb.AppendLine("(no changes in scope)`n") }
    [void]$sb.AppendLine("## Files ($($files.Count))")
    foreach ($s in $fileSections) { [void]$sb.Append($s.Text); [void]$sb.AppendLine() }

    $tokens = [int]($sb.Length / 3.5)
    if ($tokens -gt $MaxTokens) {
        Write-Host ("REFUSED: about {0:N0} tokens, over -MaxTokens {1:N0}. Narrow -Paths. Largest files:" -f $tokens, $MaxTokens)
        $fileSections | Sort-Object Tokens -Descending | Select-Object -First 15 | ForEach-Object { Write-Host ("  {0,9:N0}  {1}" -f $_.Tokens, $_.Path) }
        exit 3
    }
    $content = $sb.ToString().Replace('@@TOKENS@@', ('~{0:N0}' -f $tokens))

    if (-not $OutFile) {
        $slug = (($relativePaths[0] -split '/') | Where-Object { $_ } | Select-Object -Last 1) -replace '[^A-Za-z0-9_-]', '_'
        $dir = Join-Path $project 'Builds/review'
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        $OutFile = Join-Path $dir ('{0}-{1}.md' -f (Get-Date).ToString('yyyyMMdd-HHmmss'), $slug)
    }
    [IO.File]::WriteAllText($OutFile, $content, (New-Object System.Text.UTF8Encoding($false)))
    Write-Host ("REVIEW BUNDLE: {0}" -f $OutFile)
    Write-Host ("Files: {0}  Estimated tokens: ~{1:N0} (cap {2:N0})" -f $files.Count, $tokens, $MaxTokens)
    exit 0
} catch {
    Write-Host "REVIEW BUNDLE FAILED: $($_.Exception.Message)"
    exit 1
} finally {
    [Console]::OutputEncoding = $previousEncoding
}
