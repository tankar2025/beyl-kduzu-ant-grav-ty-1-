# TAN Medya - Beylikduzu Ekonomik Yerel 7/24 Zamanlayici Calistiricisi
# Kullanim: powershell -ExecutionPolicy Bypass -File Z:\TANMedya\beylikduzu-ekonomik-bulut\run_yerel.ps1 -Slot dry_run
param(
    [ValidateSet("sabah", "bulten", "ogle", "aksam", "kadin_dergi", "dry_run")]
    [string]$Slot = "bulten"
)

$ErrorActionPreference = "Continue"
$Root = "Z:\TANMedya\beylikduzu-ekonomik-bulut"
$TmpDir = Join-Path $Root "tmp"
if (-not (Test-Path -LiteralPath $TmpDir)) {
    New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null
}
$LogFile = Join-Path $TmpDir "yerel_otomasyon.log"

function Write-Log {
    param([string]$Message)
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "[$ts] $Message" | Out-File -FilePath $LogFile -Append -Encoding utf8
    Write-Output "[$ts] $Message"
}

# Yerel .env.local dosyasindan gizli/yapilandirma degiskenlerini yukle
$EnvFile = Join-Path $Root ".env.local"
if (Test-Path -LiteralPath $EnvFile) {
    Get-Content -LiteralPath $EnvFile -Encoding UTF8 | ForEach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
            $idx = $line.IndexOf("=")
            $k = $line.Substring(0, $idx).Trim()
            $v = $line.Substring($idx + 1).Trim()
            if ($k -and $v) {
                [Environment]::SetEnvironmentVariable($k, $v, "Process")
            }
        }
    }
}

# Varsayilan font ve site adresi
$env:TAN_FONT = Join-Path $Root "assets\fonts\Montserrat[wght].ttf"
if (-not $env:SITE_BASE_URL) {
    $env:SITE_BASE_URL = "https://beylikduzu-ekonomik.vercel.app"
}

Set-Location -LiteralPath $Root

# Eszamanli slot cakismasini onlemek icin kilit dosyasi kullan
$LockFile = Join-Path $TmpDir "otomasyon.lock"
$waited = 0
while (Test-Path -LiteralPath $LockFile) {
    $ageMin = ((Get-Date) - (Get-Item -LiteralPath $LockFile).LastWriteTime).TotalMinutes
    if ($ageMin -gt 20) {
        Remove-Item -LiteralPath $LockFile -Force -ErrorAction SilentlyContinue
        break
    }
    if ($waited -ge 300) {
        Write-Log "ATLANDI | slot=$Slot | baska bir slot 5 dakikadir calisiyor."
        exit 0
    }
    Start-Sleep -Seconds 5
    $waited += 5
}
"$PID|$Slot|$(Get-Date -Format 's')" | Out-File -FilePath $LockFile -Encoding utf8

try {
Write-Log "BASLADI | slot=$Slot"

# 1) Icerik ve statik GEO/SEO blog uretimi
if ($Slot -eq "kadin_dergi") {
    & py -3.14 engine\ek_uretim_auto.py --auto-publish 2>&1 | ForEach-Object { Write-Log $_ }
} else {
    & py -3.14 engine\pipeline.py --slot $Slot 2>&1 | ForEach-Object { Write-Log $_ }
}
if ($LASTEXITCODE -ne 0) {
    Write-Log "HATA | uretim cikis kodu: $LASTEXITCODE"
    exit $LASTEXITCODE
}

# 2) Yalnizca public/ degisikliklerini GitHub'a gonder (Vercel otomatik yayinlar) ve Instagram'a paylas
if ($Slot -ne "dry_run") {
    & git add public/
    & git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) {
        $stamp = Get-Date -Format "yyyy-MM-dd_HH:mm"
        & git commit -m "Otomatik yayin: $Slot ($stamp)" 2>&1 | ForEach-Object { Write-Log $_ }
        & git push 2>&1 | ForEach-Object { Write-Log $_ }
        Write-Log "GIT_PUSH_OK | Vercel otomatik guncelleniyor."
    } else {
        Write-Log "GIT_SKIP | public/ degisikligi yok."
    }

    # 3) Meta Instagram & Facebook Graph API yayini
    & py -3.14 engine\meta_publish.py 2>&1 | ForEach-Object { Write-Log $_ }
    if ($LASTEXITCODE -ne 0) {
        Write-Log "HATA | meta_publish.py cikis kodu: $LASTEXITCODE"
        exit $LASTEXITCODE
    }
} else {
    Write-Log "DRY_RUN_TAMAM | git push ve Meta yayini atlandi."
}

Write-Log "BITTI | slot=$Slot | durum=OK"
} finally {
    Remove-Item -LiteralPath $LockFile -Force -ErrorAction SilentlyContinue
}
