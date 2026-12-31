@echo off
rem Builds "PaperCut Quota Updater.exe" in this folder. Only the person building it needs Python.
rem Use the newest Python, because it is packed into the program. To choose one: set BUILD_PYTHON=C:\path\python.exe
cd /d "%~dp0"
if not defined BUILD_PYTHON set BUILD_PYTHON=python
"%BUILD_PYTHON%" -c "import sys; sys.exit(sys.version_info < (3, 14, 11))" || (echo Python 3.14.11 or later is needed, for its security fixes. & exit /b 1)
"%BUILD_PYTHON%" -m pip install -q -r requirements.txt pyinstaller==6.22.3 || exit /b 1
rem Networking modules are left out on purpose: the program never connects to anything.
"%BUILD_PYTHON%" -m PyInstaller --noconfirm --clean --onefile --windowed --name "PaperCut Quota Updater" --icon "%~dp0assets\app.ico" --version-file "%~dp0assets\version.txt" --exclude-module numpy --exclude-module pandas --exclude-module PIL --exclude-module lxml --exclude-module socket --exclude-module _socket --exclude-module ssl --exclude-module _ssl --exclude-module http --exclude-module urllib.request --exclude-module ftplib --exclude-module smtplib --exclude-module asyncio --exclude-module _overlapped --exclude-module multiprocessing --exclude-module xmlrpc --exclude-module pydoc --distpath . --workpath "%TEMP%\quota-build" --specpath "%TEMP%\quota-build" quota_app.py
