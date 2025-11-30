# Script to rebuild and measure time
Write-Host "Starting PyInstaller build..."
$startTime = Get-Date

# Remove old build artifacts
if (Test-Path "build") {
    Remove-Item -Recurse -Force "build"
    Write-Host "Cleaned build directory"
}

# Run PyInstaller
python -m PyInstaller GlobalScribe.spec --clean --noconfirm

$endTime = Get-Date
$duration = $endTime - $startTime

Write-Host "`nBuild completed!"
Write-Host "Duration: $($duration.TotalSeconds) seconds ($([math]::Round($duration.TotalMinutes, 2)) minutes)"
Write-Host "Executable size: $((Get-Item dist\GlobalScribe.exe).Length / 1MB) MB"

