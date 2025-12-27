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
    WShell.Run """" & pythonExe & """ -m src.serial_sentinel_gui.main""", 0, False
Else
    MsgBox "Error: Python virtual environment not found. Please reinstall.", vbCritical, "Serial Sentinel"
End If
