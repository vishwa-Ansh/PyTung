$ErrorActionPreference = "Stop"
$extensionRoot = (Resolve-Path $PSScriptRoot).Path
$outputPath = Join-Path $extensionRoot "pytung-universal-import-syntax-0.1.9.vsix"
if (Test-Path -LiteralPath $outputPath) {
    Remove-Item -LiteralPath $outputPath -Force
}

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive = [System.IO.Compression.ZipFile]::Open(
    $outputPath,
    [System.IO.Compression.ZipArchiveMode]::Create
)
try {
    $files = @(
        "package.json",
        "extension.js",
        "language-configuration.json",
        "README.md",
        "syntaxes/pytung.tmLanguage.json",
        "icons/python-black-white.png"
    )
    foreach ($relativePath in $files) {
        $sourcePath = Join-Path $extensionRoot $relativePath
        $entryPath = "extension/" + $relativePath.Replace("\", "/")
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
            $archive,
            $sourcePath,
            $entryPath,
            [System.IO.Compression.CompressionLevel]::Optimal
        ) | Out-Null
    }

    $manifest = @'
<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
  <Metadata>
    <Identity Language="en-US" Id="pytung-universal-import-syntax" Version="0.1.9" Publisher="pytung" />
    <DisplayName>PyTung PHI Import IntelliSense</DisplayName>
    <Description>Nested PyTung imports, syntax highlighting, and Python package completions.</Description>
    <Tags>PyTung,Python,Completion</Tags>
    <Categories>Programming Languages</Categories>
    <Properties>
      <Property Id="Microsoft.VisualStudio.Code.Engine" Value="^1.85.0" />
    </Properties>
  </Metadata>
  <Installation><InstallationTarget Id="Microsoft.VisualStudio.Code" /></Installation>
  <Dependencies />
  <Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" /></Assets>
</PackageManifest>
'@
    $contentTypes = @'
<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="json" ContentType="application/json" />
  <Default Extension="js" ContentType="application/javascript" />
  <Default Extension="md" ContentType="text/markdown" />
  <Default Extension="xml" ContentType="text/xml" />
  <Override PartName="/extension.vsixmanifest" ContentType="text/xml" />
</Types>
'@
    foreach ($item in @{
        "extension.vsixmanifest" = $manifest
        "[Content_Types].xml" = $contentTypes
    }.GetEnumerator()) {
        $entry = $archive.CreateEntry($item.Key)
        $writer = [System.IO.StreamWriter]::new($entry.Open(), [System.Text.UTF8Encoding]::new($false))
        try { $writer.Write($item.Value) } finally { $writer.Dispose() }
    }
}
finally {
    $archive.Dispose()
}
Write-Output "Created $outputPath"
