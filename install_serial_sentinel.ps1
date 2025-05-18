# Serial Sentinel Installer Script
# This script sets up everything needed to run the Serial Sentinel tool

# Stop on any error
$ErrorActionPreference = "Stop"

# Define colors for output
function Write-ColorOutput($ForegroundColor) {
    $fc = $host.UI.RawUI.ForegroundColor
    $host.UI.RawUI.ForegroundColor = $ForegroundColor
    if ($args) {
        Write-Output $args
    }
    else {
        $input | Write-Output
    }
    $host.UI.RawUI.ForegroundColor = $fc
}

# Display welcome message
Write-ColorOutput green "====================================================="
Write-ColorOutput green "        Serial Sentinel - Installation Script         "
Write-ColorOutput green "====================================================="
Write-Output ""

# Get the script directory (current folder, not fixed path)
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$appName = "SerialSentinel"
$installDir = $scriptPath  # Install in the current directory
$desktopShortcut = Join-Path ([Environment]::GetFolderPath("Desktop")) "Serial Sentinel.lnk"

# Check if Python is installed
$pythonInstalled = $false
$pythonCmd = $null
$pythonPaths = @(
    "python",
    "python3",
    "${env:LOCALAPPDATA}\Programs\Python\Python*\python.exe"
)

foreach ($path in $pythonPaths) {
    if ($path -like "*\*") {
        $resolvedPaths = Resolve-Path $path -ErrorAction SilentlyContinue
        if ($resolvedPaths) {
            foreach ($resolvedPath in $resolvedPaths) {
                try {
                    $version = & $resolvedPath.Path --version 2>&1
                    $pythonInstalled = $true
                    $pythonCmd = $resolvedPath.Path
                    break
                }
                catch {}
            }
        }
    }
    else {
        try {
            $version = & $path --version 2>&1
            $pythonInstalled = $true
            $pythonCmd = $path
            break
        }
        catch {}
    }
    
    if ($pythonInstalled) { break }
}

if (-Not $pythonInstalled) {
    Write-ColorOutput yellow "Python not found. We need to install Python 3.8 or higher."
    
    # Ask for confirmation
    $confirmation = Read-Host "Do you want to download and install Python? (y/n)"
    if ($confirmation -ne 'y') {
        Write-ColorOutput red "Installation cancelled. Python is required to run Serial Sentinel."
        exit 1
    }
    
    # Download Python
    Write-Output "Downloading Python 3.10.11..."
    $pythonUrl = "https://www.python.org/ftp/python/3.10.11/python-3.10.11-amd64.exe"
    $pythonInstaller = Join-Path $env:TEMP "python-3.10.11-amd64.exe"
    
    try {
        Invoke-WebRequest -Uri $pythonUrl -OutFile $pythonInstaller
    }
    catch {
        Write-ColorOutput red "Failed to download Python: $_"
        exit 1
    }
    
    # Install Python
    Write-Output "Installing Python 3.10.11..."
    try {
        $arguments = "/quiet InstallAllUsers=0 PrependPath=1 Include_test=0 Include_launcher=1"
        Start-Process -FilePath $pythonInstaller -ArgumentList $arguments -Wait
        $pythonCmd = "python"
    }
    catch {
        Write-ColorOutput red "Failed to install Python: $_"
        exit 1
    }
    
    # Check if installation was successful
    try {
        $version = & python --version 2>&1
        $pythonInstalled = $true
        Write-ColorOutput green "Python $version was installed successfully."
    }
    catch {
        Write-ColorOutput red "Python installation seems to have failed. Please install Python manually and try again."
        exit 1
    }
}
else {
    Write-ColorOutput green "Found Python: $($version)"
}

# Create a virtual environment
$venvPath = Join-Path $installDir "venv"
if (-Not (Test-Path $venvPath)) {
    Write-Output "Creating virtual environment..."
    try {
        & $pythonCmd -m venv $venvPath
    }
    catch {
        Write-ColorOutput red "Failed to create virtual environment: $_"
        exit 1
    }
}

# Determine the path to the Python executable in the virtual environment
$venvPython = Join-Path $venvPath "Scripts\python.exe"
$venvPip = Join-Path $venvPath "Scripts\pip.exe"

# Install required packages from requirements.txt
Write-Output "Installing required packages from requirements.txt..."
try {
    $requirementsPath = Join-Path $installDir "requirements.txt"
    if (Test-Path $requirementsPath) {
        & $venvPip install -r $requirementsPath
    }
    else {
        Write-ColorOutput red "Error: requirements.txt not found in $installDir"
        exit 1
    }
}
catch {
    Write-ColorOutput red "Failed to install packages from requirements.txt: $_"
    exit 1
}

# Make sure the main.py script exists in the SerialSentinel_GUI subfolder
$sourcePath = Join-Path $scriptPath "SerialSentinel_GUI\main.py" # Updated path
if (-Not (Test-Path $sourcePath)) {
    Write-ColorOutput red "Error: Cannot find SerialSentinel_GUI\main.py in the current directory structure." # Updated error message
    exit 1
}

# Create a VBS launcher in the installation folder (to hide console window)
$vbsLauncherPath = Join-Path $installDir "Serial Sentinel.vbs"
$vbsLauncherContent = @"
Option Explicit
Dim WShell, fso, pythonExe, scriptPath, installDir

' Get the script directory
Set fso = CreateObject("Scripting.FileSystemObject")
installDir = fso.GetParentFolderName(WScript.ScriptFullName)

' Path to Python in virtual environment
pythonExe = installDir & "\venv\Scripts\pythonw.exe"

' Check if Python exists
If fso.FileExists(pythonExe) Then
    ' Create shell object
    Set WShell = CreateObject("WScript.Shell")
    
    ' Change to the installation directory (project root)
    WShell.CurrentDirectory = installDir
    
    ' Run the Python module without showing console
    WShell.Run """" & pythonExe & """ -m SerialSentinel_GUI.main""", 0, False
Else
    MsgBox "Error: Python virtual environment not found. Please reinstall.", vbCritical, "Serial Sentinel"
End If
"@
Set-Content -Path $vbsLauncherPath -Value $vbsLauncherContent

# Also create a cmd launcher in the installation folder (as backup)
$cmdLauncherPath = Join-Path $installDir "Serial Sentinel.cmd"
$cmdLauncherContent = @"
@echo off
cd /d "%~dp0"
venv\Scripts\pythonw.exe -m SerialSentinel_GUI.main # Updated module path
"@
Set-Content -Path $cmdLauncherPath -Value $cmdLauncherContent -Encoding ASCII

# Create desktop shortcut to the VBS launcher (which hides the console)
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($desktopShortcut)
$Shortcut.TargetPath = $vbsLauncherPath
$Shortcut.WorkingDirectory = $installDir
$Shortcut.Description = "Serial Sentinel Tool"
$Shortcut.IconLocation = "$env:SystemRoot\System32\shell32.dll,22"
$Shortcut.Save()

# Installation completed
Write-ColorOutput green "====================================================="
Write-ColorOutput green "Installation completed successfully!"
Write-ColorOutput green "====================================================="
Write-Output ""
Write-Output "Serial Sentinel has been installed to: $installDir"
Write-Output "A shortcut has been created on your desktop."
Write-Output ""
Write-ColorOutput cyan "You can now launch the Serial Sentinel by:"
Write-ColorOutput cyan "1. Double-clicking the 'Serial Sentinel' shortcut on your desktop"
Write-ColorOutput cyan "2. Or by running the 'Serial Sentinel.vbs' file in the installation folder"
Write-Output ""
Write-Output "Press any key to exit..."
$host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown") | Out-Null
