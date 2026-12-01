<#
Stop any running Unbeatabot processes, then open the whole game in Windows Terminal, one tab each:

    camera   (Windows) tools/camera_stream.py: serves the LifeCam to WSL
    driver   (WSL)     the Kinova arm driver
    markers  (WSL)     marker_input: reads the board from the camera
    bridge   (WSL)     web_bridge: the web app's link to the game
    game     (WSL)     game_manager: waits for Enter first, because it parks the arm
    web      (Windows) the web app on http://localhost:3000 (Play: Real robot, Connect)

    .\tools\game_terminals.ps1              # LifeCam is camera 1
    .\tools\game_terminals.ps1 -Camera 0
    .\tools\game_terminals.ps1 -StopOnly    # just stop everything
#>
param([int]$Camera = 1, [switch]$StopOnly)

$repo = Split-Path $PSScriptRoot -Parent
$wslRepo = '/mnt/' + $repo.Substring(0, 1).ToLower() + ($repo.Substring(2) -replace '\\', '/')
$distro = 'Ubuntu-24.04'

# 1. Stop. The [x]yz patterns keep pkill from matching its own command line.
Write-Host 'Stopping the ROS processes in WSL...'
wsl -d $distro -- bash -c "pkill -INT -f '[k]inova_gen3_node|[u]nbeatabot/lib/unbeatabot/|[r]os2 (run|launch) (unbeatabot|kinova_gen3)'; sleep 3; pkill -KILL -f '[k]inova_gen3_node|[u]nbeatabot/lib/unbeatabot/|[r]os2 (run|launch) (unbeatabot|kinova_gen3)'; true"

Write-Host 'Stopping the camera stream and the web app on Windows...'
$web = Join-Path $repo 'web'
$procs = Get-CimInstance Win32_Process
$mine = $procs | Where-Object { $_.CommandLine -and ($_.CommandLine -match 'camera_stream\.py' -or $_.CommandLine.Contains($web)) }
$parents = $procs | Where-Object { ($mine.ParentProcessId -contains $_.ProcessId) -and $_.CommandLine -match 'pnpm' }
foreach ($p in @($mine) + @($parents)) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 2
if ($StopOnly) { Write-Host 'Stopped.'; return }

# 2. Open the tabs, in the order they need each other.
$sh = "$wslRepo/tools/game_terminal.sh"
$tabs = @(
    "new-tab --title camera -d `"$repo`" powershell -NoExit -Command python tools/camera_stream.py --camera $Camera",
    "new-tab --title driver wsl.exe -d $distro -- bash $sh driver",
    "new-tab --title markers wsl.exe -d $distro -- bash $sh markers",
    "new-tab --title bridge wsl.exe -d $distro -- bash $sh bridge",
    "new-tab --title game wsl.exe -d $distro -- bash $sh game",
    "new-tab --title web -d `"$web`" powershell -NoExit -Command pnpm dev"
)
Start-Process wt.exe -ArgumentList ("-w unbeatabot " + ($tabs -join ' ; '))
Write-Host 'Opened the tabs. Press Enter in the "game" tab when your hand is on the e-stop, then open http://localhost:3000/play.'
