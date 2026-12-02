# Launch GemRB with a config, capture the GemRB window to PNGs at intervals, then stop it.
# Usage: powershell -ExecutionPolicy Bypass -File run_capture.ps1 -Cfg <cfg> -Out <dir>
#          [-Shots 6] [-Interval 4] [-Warmup 6]
#          [-ClickX x -ClickY y -ClickShot n]   left click at client coords before shot n (posted, no cursor move)
#          [-Keys "2:RETURN,3:1"]               before shot N send key (RETURN/ESCAPE or a single character)
#                                               or a mouse step CLICK@x.y / MOVE@x.y; steps run in the order given
# GemRB's log lands in <dir>/run.log (only fully flushed if the game quits cleanly via GemRB.Quit()).
param([string]$Cfg, [string]$Out, [int]$Shots = 6, [int]$Interval = 4, [int]$Warmup = 6, [int]$ClickX = -1, [int]$ClickY = -1, [int]$ClickShot = -1, [string]$Keys = '')
# Visible-desktop launch: agent sessions (CLAUDECODE=1) must not use it unless the user asked (DSPORT_VISIBLE=1);
# use tools/harness.py, which runs GemRB on a hidden desktop (harness-window-flash).
if ($env:CLAUDECODE -eq '1' -and $env:DSPORT_VISIBLE -ne '1') {
  Write-Error 'refused: run_capture.ps1 shows GemRB on the visible desktop. Agents use tools/harness.py; set DSPORT_VISIBLE=1 only when the user asked for a visible run.'
  exit 2
}
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W32 {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code, uint mapType);
}
"@
# gemrb.exe and the archive folder come from the cfg (GemRBPath; GamePath = <OUT>/ds1), so a worktree's build works too
$grp = (Get-Content $Cfg | Where-Object { $_ -match '^\s*GemRBPath\s*=' } | Select-Object -First 1) -replace '^\s*GemRBPath\s*=\s*', ''
if (-not $grp) { $grp = Split-Path (Split-Path $PSScriptRoot) }
$gemrb = Join-Path $grp "gemrb.exe"
New-Item -ItemType Directory -Force $Out | Out-Null
# GemRB overwrites <GamePath>\GemRB.log on launch: archive the previous one (often a hand play-test) first
$gp = (Get-Content $Cfg | Where-Object { $_ -match '^\s*GamePath\s*=' } | Select-Object -First 1) -replace '^\s*GamePath\s*=\s*', ''
if ($gp -and (Test-Path (Join-Path $gp 'GemRB.log'))) {
  $old = Get-Item (Join-Path $gp 'GemRB.log')
  $arch = Join-Path (Split-Path $gp) 'playlogs'
  New-Item -ItemType Directory -Force $arch | Out-Null
  $dst = Join-Path $arch ($old.LastWriteTime.ToString('yyyyMMdd-HHmmss') + '.log')
  if (-not (Test-Path $dst)) { Copy-Item $old.FullName $dst; "archived previous GemRB.log to $dst" }
}
$log = Join-Path $Out "run.log"
$p = Start-Process -FilePath $gemrb -ArgumentList @("-c", "`"$Cfg`"") -WorkingDirectory (Split-Path $gemrb) -RedirectStandardOutput $log -PassThru -WindowStyle Normal
Start-Sleep -Seconds $Warmup
for ($i = 0; $i -lt $Shots; $i++) {
  $p.Refresh()
  if ($p.HasExited) { break }
  $h = $p.MainWindowHandle
  if ($i -eq $ClickShot -and $h -ne [IntPtr]::Zero) {
    $lp = [IntPtr](($ClickY -shl 16) -bor ($ClickX -band 0xFFFF))
    [W32]::PostMessage($h, 0x0200, [IntPtr]0, $lp) | Out-Null    # WM_MOUSEMOVE
    Start-Sleep -Milliseconds 300
    [W32]::PostMessage($h, 0x0201, [IntPtr]1, $lp) | Out-Null    # WM_LBUTTONDOWN
    Start-Sleep -Milliseconds 80
    [W32]::PostMessage($h, 0x0202, [IntPtr]0, $lp) | Out-Null    # WM_LBUTTONUP
    "clicked $ClickX,$ClickY before shot $i"
    Start-Sleep -Seconds 2
  }
  foreach ($kv in ($Keys -split ',')) {
    if (-not $kv) { continue }
    $parts = $kv -split ':'
    if ([int]$parts[0] -ne $i -or $h -eq [IntPtr]::Zero) { continue }
    $k = $parts[1]
    if ($k -match '^(CLICK|MOVE)@(\d+)\.(\d+)$') {   # mouse steps: CLICK@x.y / MOVE@x.y (client coords)
      $lp = [IntPtr](([int]$Matches[3] -shl 16) -bor ([int]$Matches[2] -band 0xFFFF))
      [W32]::PostMessage($h, 0x0200, [IntPtr]0, $lp) | Out-Null
      Start-Sleep -Milliseconds 200
      if ($Matches[1] -eq 'CLICK') {
        [W32]::PostMessage($h, 0x0201, [IntPtr]1, $lp) | Out-Null
        Start-Sleep -Milliseconds 80
        [W32]::PostMessage($h, 0x0202, [IntPtr]0, $lp) | Out-Null
      }
      "$k before shot $i"
      Start-Sleep -Milliseconds 700
      continue
    }
    $vk = switch ($k) { 'RETURN' { 0x0D } 'ESCAPE' { 0x1B } default { [int][char]$k.ToUpper() } }
    $sc = [long][W32]::MapVirtualKey([uint32]$vk, 0)   # SDL reads the scancode from lParam bits 16-23
    [W32]::PostMessage($h, 0x0100, [IntPtr]$vk, [IntPtr](1 -bor ($sc -shl 16))) | Out-Null   # WM_KEYDOWN
    if ($k.Length -eq 1) { [W32]::PostMessage($h, 0x0102, [IntPtr][int][char]$k, [IntPtr]0) | Out-Null }  # WM_CHAR
    Start-Sleep -Milliseconds 80
    [W32]::PostMessage($h, 0x0101, [IntPtr]$vk, [IntPtr]([long]0xC0000001 -bor ($sc -shl 16))) | Out-Null   # WM_KEYUP
    "key $k before shot $i"
    Start-Sleep -Milliseconds 900
  }
  if ($h -ne [IntPtr]::Zero) {
    $r = New-Object W32+RECT
    [W32]::GetWindowRect($h, [ref]$r) | Out-Null
    $w = $r.R - $r.L; $hh = $r.B - $r.T
    if ($w -gt 0 -and $hh -gt 0) {
      $bmp = New-Object System.Drawing.Bitmap $w, $hh
      $g = [System.Drawing.Graphics]::FromImage($bmp)
      $hdc = $g.GetHdc()
      [W32]::PrintWindow($h, $hdc, 2) | Out-Null   # PW_RENDERFULLCONTENT
      $g.ReleaseHdc($hdc); $g.Dispose()
      $bmp.Save((Join-Path $Out ("shot{0}.png" -f $i)), [System.Drawing.Imaging.ImageFormat]::Png)
      $bmp.Dispose()
    }
  }
  Start-Sleep -Seconds $Interval
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
"captured to $Out"
