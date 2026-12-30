$exe = "$PSScriptRoot\codex-rs\target\my-codex\bin\codex.exe"
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) {
    $exe = "$PSScriptRoot\codex-rs\target\release\codex.exe"
}
if ($MyInvocation.ExpectingInput) {
    $input | & $exe --profile my-codex @args
} else {
    & $exe --profile my-codex @args
}
exit $LASTEXITCODE
