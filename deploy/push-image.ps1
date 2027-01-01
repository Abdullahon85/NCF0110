# Build the NCF image and push it to the company registry (Windows, Docker Desktop running).
#   .\deploy\push-image.ps1 -Registry registry.example.uz:5000
# Two tags are pushed: "latest" and the build time (to return to an older version).
# The registry login is asked by docker itself; nothing is stored in the repository.
param([Parameter(Mandatory = $true)][string]$Registry)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$image = "$Registry/ncf"
$tag = Get-Date -Format "yyyyMMdd-HHmm"

docker login $Registry
if ($LASTEXITCODE -ne 0) { throw "docker login failed" }
docker build --platform linux/amd64 --provenance=false -t "${image}:${tag}" -t "${image}:latest" .
if ($LASTEXITCODE -ne 0) { throw "build failed" }
foreach ($t in @($tag, "latest")) {
    docker push "${image}:${t}"
    if ($LASTEXITCODE -ne 0) { throw "push ${image}:${t} failed" }
}
Write-Host "Done: ${image}:latest (the same image: ${image}:${tag})"
