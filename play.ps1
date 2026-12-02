# Set-ExecutionPolicy -ExecutionPolicy Unrestricted -Scope CurrentUser
$ROOT = $PSScriptRoot
$PY = Join-Path $ROOT "python\python.exe"
$URL = "https://www.python.org/ftp/python/3.14.10/python-3.14.10-embed-amd64.zip"

# 使用 @(...) 強制轉為陣列，即使只有 1 個或 0 個檔案也能安全計算 .Count
$etcPattern = Join-Path -Path $ROOT -ChildPath "etc\*.json"
$files = @(Get-ChildItem -Path $etcPattern -File -ErrorAction SilentlyContinue)

if (-not (Test-Path -Path $PY -PathType Leaf)) {
	if (-not (Test-Path -Path python.zip -PathType Leaf)) {
		irm -OutFile python.zip $URL
	}
	expand-Archive python.zip -DestinationPath python
	$PTH = Get-ChildItem -Path "python/python*._pth"
	Add-Content -Path $PTH -Value "import site"
}


if ($files.Count -eq 0) {
    Write-Output 'etc/*.json not available'
    exit 1
}

$defaultJsonPath = Join-Path -Path $ROOT -ChildPath "etc\default.json"

if (-not (Test-Path -Path $defaultJsonPath -PathType Leaf)) {
    $options = @($files)

    # 模擬 bash 的 select 選單顯示（1-based 編號，顯示完整路徑）
    for ($i = 0; $i -lt $options.Count; $i++) {
        Write-Host "$($i + 1)) $($options[$i].FullName)"
    }

    while ($true) {
        $reply = Read-Host "Select a config file"
        $index = 0

        if ([int]::TryParse($reply, [ref]$index) -and $index -ge 1 -and $index -le $options.Count) {
            $opt = $options[$index - 1]
            Write-Output "You selected: $($opt.FullName)"
            Copy-Item -Path $opt.FullName -Destination $defaultJsonPath -Force
            break
        }
        else {
            Write-Output "Invalid choice: $reply"
            exit 0
        }
    }
}

$PYS = Join-Path $ROOT "app\aioweb.py"
& $PY $PYS $args
