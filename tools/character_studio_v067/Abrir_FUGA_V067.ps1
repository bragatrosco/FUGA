param(
    [string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
)

$ErrorActionPreference = 'Stop'
$previousResources = $env:BLENDER_USER_RESOURCES
try {
    $env:BLENDER_USER_RESOURCES = Join-Path $PSScriptRoot 'blender_isolado'
    & $Blender --disable-autoexec (Join-Path $PSScriptRoot 'FUGA_Character_Studio_V067.blend') --python-exit-code 1 --python (Join-Path $PSScriptRoot 'iniciar_fuga_final.py')
    if ($LASTEXITCODE -ne 0) { throw "Falha ao abrir o FUGA V0.6.7 (codigo $LASTEXITCODE)." }
}
finally {
    $env:BLENDER_USER_RESOURCES = $previousResources
}
