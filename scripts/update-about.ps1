$ErrorActionPreference = 'Stop'
$description = 'An AI Agent workspace that transforms ideas into actionable projects and tasks.'
if (Get-Command gh -ErrorAction SilentlyContinue) {
    gh repo edit yxz-117/curio-ai-agent --description $description
    if ($LASTEXITCODE -ne 0) { throw 'GitHub CLI could not update the repository description.' }
    exit 0
}
$token = $env:GH_TOKEN
if (-not $token) { $token = $env:GITHUB_TOKEN }
if (-not $token) {
    throw 'No authenticated GitHub client found. Sign in with gh auth login, or update the repository About settings in GitHub.'
}
$headers = @{
    Authorization = "Bearer $token"
    Accept = 'application/vnd.github+json'
    'X-GitHub-Api-Version' = '2022-11-28'
}
$body = @{ description = $description } | ConvertTo-Json
$result = Invoke-RestMethod -Method Patch -Uri 'https://api.github.com/repos/yxz-117/curio-ai-agent' -Headers $headers -ContentType 'application/json' -Body $body
if ($result.description -ne $description) { throw 'GitHub description verification failed.' }
Write-Output $result.description
