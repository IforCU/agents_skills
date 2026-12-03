[CmdletBinding()]
param(
    [string] $Destination = (Join-Path (Get-Location).Path '.agents/skills'),
    [string[]] $Skill,
    [switch] $DryRun
)

$ErrorActionPreference = 'Stop'

function Get-PlainEntries([string] $Directory, [string] $Prefix = '') {
    foreach ($item in Get-ChildItem -LiteralPath $Directory -Force) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Links are not supported in skill folders: $($item.FullName)"
        }
        $relative = $Prefix + $item.Name
        if ($item.PSIsContainer) {
            [pscustomobject]@{ Relative = $relative; IsDirectory = $true; Source = $item.FullName }
            Get-PlainEntries $item.FullName ($relative + '/')
        } else {
            [pscustomobject]@{ Relative = $relative; IsDirectory = $false; Source = $item.FullName }
        }
    }
}

function Get-ContentDigest([string] $Path) {
    $stream = [IO.File]::OpenRead($Path)
    try {
        $sha256 = [Security.Cryptography.SHA256]::Create()
        try {
            [Convert]::ToBase64String($sha256.ComputeHash($stream))
        } finally {
            $sha256.Dispose()
        }
    } finally {
        $stream.Dispose()
    }
}

function Test-SameTree($SourceEntries, [string] $Target) {
    $targetEntries = @(Get-PlainEntries $Target)
    if ($SourceEntries.Count -ne $targetEntries.Count) { return $false }

    $byPath = [Collections.Generic.Dictionary[string,object]]::new([StringComparer]::Ordinal)
    foreach ($entry in $targetEntries) { $byPath.Add($entry.Relative, $entry) }
    foreach ($entry in $SourceEntries) {
        if (!$byPath.ContainsKey($entry.Relative)) { return $false }
        $other = $byPath[$entry.Relative]
        if ($entry.IsDirectory -ne $other.IsDirectory) { return $false }
        if (!$entry.IsDirectory) {
            $sourceHash = Get-ContentDigest $entry.Source
            $targetHash = Get-ContentDigest $other.Source
            if ($sourceHash -ne $targetHash) { return $false }
        }
    }
    return $true
}

try {
    $sourceRoot = Join-Path $PSScriptRoot 'skills'
    $sourceItem = Get-Item -LiteralPath $sourceRoot -Force
    if (!$sourceItem.PSIsContainer -or ($sourceItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Expected a regular source directory: $sourceRoot"
    }
    $targetRoot = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination)
    $targetRoot = [IO.Path]::GetFullPath($targetRoot)
    $sourcePrefix = $sourceRoot.TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
    if ($targetRoot.TrimEnd('\', '/') -eq $sourceRoot -or
        $targetRoot.StartsWith($sourcePrefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Destination must be outside the source skills directory: $targetRoot"
    }
    $targetRootItem = Get-Item -LiteralPath $targetRoot -Force -ErrorAction SilentlyContinue
    if ($targetRootItem -and (!$targetRootItem.PSIsContainer -or
            ($targetRootItem.Attributes -band [IO.FileAttributes]::ReparsePoint))) {
        throw "Destination must be a regular directory: $targetRoot"
    }

    if (!$PSBoundParameters.ContainsKey('Skill')) {
        $Skill = @(Get-ChildItem -LiteralPath $sourceRoot -Directory | Sort-Object Name |
            ForEach-Object { $_.Name })
    }
    if (!$Skill) { throw 'No skills selected.' }

    $plans = @(
        foreach ($name in ($Skill | Select-Object -Unique)) {
            if ($name -cnotmatch '^[a-z0-9]+(?:-[a-z0-9]+)*\z') { throw "Invalid skill name: $name" }
            $source = Join-Path $sourceRoot $name
            $target = Join-Path $targetRoot $name
            $sourceFolder = Get-Item -LiteralPath $source -Force -ErrorAction SilentlyContinue
            if (!$sourceFolder -or !$sourceFolder.PSIsContainer -or
                ($sourceFolder.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Unknown skill or linked source: $name"
            }
            $entries = @(Get-PlainEntries $source)
            if (!($entries | Where-Object { $_.Relative -ceq 'SKILL.md' -and !$_.IsDirectory })) {
                throw "Missing SKILL.md: $source"
            }
            $targetItem = Get-Item -LiteralPath $target -Force -ErrorAction SilentlyContinue
            if ($targetItem) {
                if (!$targetItem.PSIsContainer -or
                    ($targetItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
                    !(Test-SameTree $entries $target)) {
                    throw "Existing destination differs: $target"
                }
            }
            [pscustomobject]@{
                Name = $name; Target = $target; Entries = $entries; AlreadyPresent = [bool] $targetItem
            }
        }
    )

    foreach ($plan in $plans) {
        if ($plan.AlreadyPresent) {
            Write-Output "Skip (identical): $($plan.Target)"
            continue
        }
        if ($DryRun) {
            Write-Output "Would copy: $($plan.Target)"
            continue
        }

        $stage = Join-Path $targetRoot ('.skill-stage-' + [guid]::NewGuid().ToString('N'))
        [void] [IO.Directory]::CreateDirectory($stage)
        try {
            foreach ($entry in $plan.Entries) {
                $outputPath = Join-Path $stage $entry.Relative
                if ($entry.IsDirectory) {
                    [void] [IO.Directory]::CreateDirectory($outputPath)
                } else {
                    [IO.File]::Copy($entry.Source, $outputPath, $false)
                }
            }
            [IO.Directory]::Move($stage, $plan.Target)
        } catch {
            throw "Copy failed for $($plan.Name). Staging path: $stage. $($_.Exception.Message)"
        }
        Write-Output "Copied: $($plan.Target)"
    }
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
