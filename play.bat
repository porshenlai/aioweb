powershell -Command "irm -OutFile py.zip https://www.python.org/ftp/python/3.14.10/python-3.14.10-embed-amd64.zip"
powershell -Command "expand-Archive -Path py.zip -DestinationPath py"