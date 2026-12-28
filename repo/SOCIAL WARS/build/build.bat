@echo off
REM Configura el título de la ventana de consola
title Builder

REM Define el nombre de salida de la compilación del servidor
set NAME=social-warriors_0.02a

:main
REM Ejecuta la subrutina de empaquetado con PyInstaller
call :pyInstaller

REM Elimina archivos innecesarios (manifiesto y carpeta certifi) de la distribución generada
del /F /Q .\dist\%NAME%\%NAME%.exe.manifest
del /F /S /Q .\dist\%NAME%\certifi
rmdir .\dist\%NAME%\certifi

REM Crea la carpeta "bundle" donde se organizarán las librerías internas
mkdir .\dist\%NAME%\bundle
echo.

REM Muestra instrucción manual para mover las dependencias a la carpeta bundle y pausa la consola
echo [MANUAL] Move all files to the bundle folder (except game folders, base_library.zip and python3X.dll).
pause>NUL
exit

:pyInstaller
echo [+] Starting pyInstaller...
REM Compila server.py en un directorio (--onedir) empaquetando recursos internos (assets, config, stub, templates y villages)
pyinstaller ^
 --onedir ^
 --console ^
 --noupx ^
 --noconfirm ^
 --runtime-hook=".\path_bundle.py" ^
 --add-data "..\..\assets;assets" ^
 --add-data "..\..\config;config" ^
 --add-data "..\..\stub;stub" ^
 --add-data "..\..\templates;templates" ^
 --add-data "..\..\villages;villages" ^
 --paths ..\. ^
 --workpath .\work ^
 --distpath .\dist ^
 --specpath .\bundle ^
 --icon=..\icon.ico ^
 --name %NAME% ..\server.py
REM --debug bootloader
echo [+] pyInstaller Done.
EXIT /B 0
