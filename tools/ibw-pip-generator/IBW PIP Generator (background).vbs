' Starts the PIP generator server with no window (for the remote link); output goes to work\server.log.
' A copy runs at login from the Startup folder. Does nothing if the server is already running.
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
CreateObject("WScript.Shell").Run "cmd /c cd /d """ & dir & """ && python -u generator\server.py --no-browser > work\server.log 2>&1", 0, False
