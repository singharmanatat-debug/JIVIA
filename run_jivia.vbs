Set WshShell = CreateObject("WScript.Shell")
' Start listener silently using venv312
WshShell.Run "cmd /c venv312\Scripts\python.exe Listener.py", 0, False
' Start main app silently using .venv
WshShell.Run "cmd /c .venv\Scripts\python.exe main.py", 0, False