[CmdletBinding()]
param(
    [string] $Destination = (Join-Path (Get-Location).Path '.agents/skills'),
    [string[]] $Skill,
    [switch] $Update,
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

function Assert-ReadableTree([string] $Directory) {
    # Never replace what could not be read: open every file before an update deletes it.
    foreach ($entry in Get-PlainEntries $Directory) {
        if (!$entry.IsDirectory) { [IO.File]::OpenRead($entry.Source).Dispose() }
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
    } else {
        # pwsh -File passes "-Skill curl,jq" as one string, so split it here.
        $names = [Collections.Generic.List[string]]::new()
        foreach ($item in @($Skill)) {
            foreach ($part in ([string] $item).Split(',')) { $names.Add($part.Trim()) }
        }
        if ($names.Count -eq 0 -or ($names.Count -eq 1 -and $names[0] -eq '')) { throw 'No skills selected.' }
        if ($names.Contains('')) { throw 'Empty skill name in -Skill.' }
        $Skill = $names.ToArray()
    }
    if (!$Skill) { throw 'No skills selected.' }

    $blocked = [Collections.Generic.List[string]]::new()
    $plans = @(
        foreach ($name in ($Skill | Select-Object -Unique)) {
            if ($name -cnotmatch '^[a-z0-9]+(?:-[a-z0-9]+)*\z') { throw "Invalid skill name: $name" }
            $source = Join-Path $sourceRoot $name
            $target = Join-Path $targetRoot $name
            # A target that is, or contains, this repository must never be replaced.
            if (($sourceRoot.TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar).StartsWith(
                    $target.TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar,
                    [StringComparison]::OrdinalIgnoreCase)) {
                throw "Destination would replace the folder that contains this repository: $target"
            }
            $sourceFolder = Get-Item -LiteralPath $source -Force -ErrorAction SilentlyContinue
            if (!$sourceFolder -or !$sourceFolder.PSIsContainer -or
                ($sourceFolder.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Unknown skill or linked source: $name"
            }
            $entries = @(Get-PlainEntries $source)
            if (!($entries | Where-Object { $_.Relative -ceq 'SKILL.md' -and !$_.IsDirectory })) {
                throw "Missing SKILL.md: $source"
            }
            $action = 'Copy'
            $targetItem = Get-Item -LiteralPath $target -Force -ErrorAction SilentlyContinue
            if ($targetItem) {
                $same = $null
                if (!$targetItem.PSIsContainer -or
                    ($targetItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                    $blocked.Add("Not a plain skill folder: $target")
                } else {
                    # A link or an unreadable file in the existing folder blocks comparison and replacement.
                    try {
                        $same = Test-SameTree $entries $target
                    } catch {
                        $blocked.Add("Could not compare the existing folder: $target. $($_.Exception.Message)")
                    }
                }
                if ($null -eq $same) {
                    $action = 'Blocked'
                } elseif ($same) {
                    $action = 'Skip'
                } elseif ($Update) {
                    try {
                        Assert-ReadableTree $target
                        $action = 'Update'
                    } catch {
                        $action = 'Blocked'
                        $blocked.Add("Could not read every file in the existing folder: $target. $($_.Exception.Message)")
                    }
                } else {
                    $action = 'Blocked'
                    $blocked.Add("Existing destination differs: $target")
                }
            }
            [pscustomobject]@{ Name = $name; Target = $target; Entries = $entries; Action = $action }
        }
    )

    if ($blocked.Count -gt 0) {
        foreach ($line in $blocked) { [Console]::Error.WriteLine($line) }
        if ($Update) { throw 'No skills were copied.' }
        throw 'No skills were copied. Rerun with -Update to replace differing skill folders.'
    }

    foreach ($plan in $plans) {
        if ($plan.Action -eq 'Skip') {
            Write-Output "Skip (identical): $($plan.Target)"
            continue
        }
        if ($DryRun) {
            Write-Output "Would $($plan.Action.ToLowerInvariant()): $($plan.Target)"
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
        } catch {
            throw "Copy failed for $($plan.Name). Staging path: $stage. $($_.Exception.Message)"
        }

        if ($plan.Action -eq 'Copy') {
            try {
                [IO.Directory]::Move($stage, $plan.Target)
            } catch {
                throw "Copy failed for $($plan.Name). Staging path: $stage. $($_.Exception.Message)"
            }
            Write-Output "Copied: $($plan.Target)"
            continue
        }

        # Update: swap the staged copy in, and restore the old folder if the swap fails.
        $targetItem = Get-Item -LiteralPath $plan.Target -Force -ErrorAction SilentlyContinue
        if (!$targetItem -or !$targetItem.PSIsContainer -or
            ($targetItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Destination changed during copy: $($plan.Target). Staging path: $stage"
        }
        $old = Join-Path $targetRoot ('.skill-old-' + [guid]::NewGuid().ToString('N'))
        try {
            [IO.Directory]::Move($plan.Target, $old)
        } catch {
            $reason = $_.Exception.Message
            try { [IO.Directory]::Delete($stage, $true) } catch { }
            throw "Update failed for $($plan.Name). The old version was left in place. $reason"
        }
        # If the source vanished with the old folder, that folder held this repository,
        # perhaps through a link. Put it back before anything is deleted.
        if (!(Test-Path -LiteralPath (Join-Path $sourceRoot $plan.Name) -PathType Container)) {
            try {
                [IO.Directory]::Move($old, $plan.Target)
            } catch {
                throw "The destination held this repository. Move it back from: $old. $($_.Exception.Message)"
            }
            try { [IO.Directory]::Delete($stage, $true) } catch { }
            throw "Destination would replace the folder that contains this repository: $($plan.Target)"
        }
        try {
            [IO.Directory]::Move($stage, $plan.Target)
        } catch {
            $reason = $_.Exception.Message
            try {
                [IO.Directory]::Move($old, $plan.Target)
            } catch {
                throw "Update failed for $($plan.Name). Old version: $old. New version: $stage. $reason"
            }
            try { [IO.Directory]::Delete($stage, $true) } catch { }
            throw "Update failed for $($plan.Name). The old version was restored. $reason"
        }
        try {
            [IO.Directory]::Delete($old, $true)
        } catch {
            [Console]::Error.WriteLine("Could not remove the old version: $old")
        }
        Write-Output "Updated: $($plan.Target)"
    }
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
