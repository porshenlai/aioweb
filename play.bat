if not exist python\python.exe (
	if not exist python.zip (
		powershell -Command "invoke-RestMethod -OutFile python314.zip https://www.python.org/ftp/python/3.14.10/python-3.14.10-embed-amd64.zip"
	)
	powershell -Command "expand-Archive -Path python314.zip -DestinationPath python"
)
python\python.exe app\aioweb.py
