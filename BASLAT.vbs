Set WshShell = CreateObject("WScript.Shell")
Set FileSystem = CreateObject("Scripting.FileSystemObject")
ProjectFolder = FileSystem.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = ProjectFolder
WshShell.Run Chr(34) & ProjectFolder & "\START.bat" & Chr(34), 0, False
