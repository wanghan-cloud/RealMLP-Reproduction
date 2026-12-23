param(
    [string]$DocumentPath = (Join-Path $PSScriptRoot '../RealMLP期末报告.docx'),
    [string]$OutputDirectory = (Join-Path $PSScriptRoot '../qa/report')
)
$ErrorActionPreference = 'Stop'
$docPath = (Resolve-Path -LiteralPath $DocumentPath).Path
$outDir = [IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory -Path $outDir -Force | Out-Null
$pdfPath = Join-Path $outDir ([IO.Path]::GetFileNameWithoutExtension($docPath) + '.pdf')
$wordInstance = $null
$reportDocument = $null
try {
    $wordInstance = New-Object -ComObject Word.Application
    $wordInstance.Visible = $false
    $wordInstance.DisplayAlerts = 0
    $reportDocument = $wordInstance.Documents.Open($docPath, $false, $true)
    $reportDocument.Repaginate()
    $pageCount = $reportDocument.ComputeStatistics(2)
    $reportDocument.ExportAsFixedFormat($pdfPath, 17)
    Write-Output "Exported $pageCount pages to $pdfPath"
} finally {
    if ($null -ne $reportDocument) { $reportDocument.Close(0) }
    if ($null -ne $wordInstance) { $wordInstance.Quit() }
}
