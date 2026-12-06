param([string]$mode = "off")   # off | 60 | 120 | 144 : value of the FRAME GEN mods option
# A/B de consumo de la generacion de fotogramas lsfg-vk en BAG2JP-exp-8mb.
# Fija la opcion del mod en mods/state.toml, arranca el juego, muestrea 10 s
# desde el segundo 20 (la intro es la misma en cada arranque) y compara GPU
# (global y por proceso), potencia, reloj, VRAM, CPU y presents/s en el log.
# Uso: powershell -ExecutionPolicy Bypass -File tools/test/fg_ab.ps1 -mode 144
$ErrorActionPreference = 'SilentlyContinue'
$G = 'D:\Games\Bust A Groove 2 (Japan)\BAG2JP-exp-8mb'
$state = "$G\mods\state.toml"
$t = Get-Content $state -Raw
# drop any previous frame-gen selection
$t = $t -replace '\[\[feature\]\]\r?\npackage_id = "bag2jp\.enhancement\.frame-gen"\r?\nid = "frame-gen"\r?\nenabled = true\r?\n\[feature\.values\]\r?\nmultiplier = "[^"]*"\r?\n\r?\n', ''
# persist this run's choice the same way the in-game menu does
$block = "[[feature]]`r`npackage_id = `"bag2jp.enhancement.frame-gen`"`r`nid = `"frame-gen`"`r`nenabled = true`r`n[feature.values]`r`nmultiplier = `"$mode`"`r`n`r`n"
$t = $t -replace '(\[\[feature\]\]\r?\npackage_id = "bag2jp\.feature\.autoplay")', ($block + '$1')
Set-Content $state $t -NoNewline

Get-Process BAG2JP | Stop-Process -Force
Start-Sleep -Seconds 2
$out = "$env:TEMP\ab_$mode`_out.txt"
Remove-Item $out -ErrorAction SilentlyContinue
$p = Start-Process -FilePath "$G\BAG2JP.exe" -WorkingDirectory $G -RedirectStandardOutput $out -RedirectStandardError "$env:TEMP\ab_$mode`_err.txt" -PassThru
$procId = $p.Id

Start-Sleep -Seconds 20
$samples = @()
$cpu0 = (Get-Process -Id $procId).CPU
for ($i = 0; $i -lt 10; $i++) {
    $line = (& nvidia-smi --query-gpu=utilization.gpu,power.draw,clocks.sm,temperature.gpu,memory.used --format=csv,noheader,nounits) -split ','
    $samples += [pscustomobject]@{ gpu = [double]$line[0]; w = [double]$line[1]; mhz = [double]$line[2]; t = [double]$line[3]; vram = [double]$line[4] }
    Start-Sleep -Seconds 1
}
$cpu1 = (Get-Process -Id $procId).CPU
$g3d = (Get-Counter '\GPU Engine(*)\Utilization Percentage' -EA 0).CounterSamples | ? { $_.InstanceName -like "*pid_$procId*engtype_3d*" } | Measure-Object CookedValue -Sum
$g3dAny = (Get-Counter '\GPU Engine(*)\Utilization Percentage' -EA 0).CounterSamples | ? { $_.InstanceName -like "*pid_$procId*" } | Measure-Object CookedValue -Sum
$procVram = (Get-Counter '\GPU Process Memory(*)\Local Usage' -EA 0).CounterSamples | ? { $_.InstanceName -like "*pid_$procId*" } | select -First 1
$rates = Select-String $out -Pattern 'lsfg_rate' | % { ($_.Line -replace '.*presents_per_s=', '') }
$swap = Select-String $out -Pattern 'swapchain present mode' | select -Last 1 | % { $_.Line }

$r = [pscustomobject]@{
    option = $mode
    gpu_util_mean = [math]::Round(($samples | Measure-Object gpu -Average).Average, 1)
    gpu_util_max = [math]::Round(($samples | Measure-Object gpu -Maximum).Maximum, 1)
    power_w_mean = [math]::Round(($samples | Measure-Object w -Average).Average, 1)
    power_w_max = [math]::Round(($samples | Measure-Object w -Maximum).Maximum, 1)
    clock_mhz_mean = [math]::Round(($samples | Measure-Object mhz -Average).Average, 0)
    temp_c = [math]::Round(($samples | Measure-Object t -Average).Average, 0)
    vram_proc_mb = if ($procVram) { [math]::Round($procVram.CookedValue / 1MB) } else { -1 }
    gpu3d_proc_pct = [math]::Round($g3d.Sum, 1)
    gpu_all_proc_pct = [math]::Round($g3dAny.Sum, 1)
    cpu_core = [math]::Round(($cpu1 - $cpu0) / 10, 2)
    last_rates = ($rates | Select-Object -Last 3) -join ' | '
    cadence = (Select-String $out -Pattern 'present cadence' | select -Last 1 | % { ($_.Line -replace 'psxrecomp: ', '') })
    swapchain = ($swap -replace 'psxrecomp: vulkan: ', '')
}
Get-Process -Id $procId | Stop-Process -Force
$r | Format-List
