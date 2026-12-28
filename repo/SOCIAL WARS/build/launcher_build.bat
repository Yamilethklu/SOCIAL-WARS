@echo off
REM Desactiva la impresión de los comandos en la consola para mantener la salida limpia

REM Define el nombre base que tendrá el archivo ejecutable (.exe) generado
set NAME=social-warriors_0.02a

REM Nota recordatoria: Se debe activar el entorno virtual de Python antes de ejecutar este script (Scripts\activate)

:main
REM Llama a la subrutina encargada de compilar el proyecto con PyInstaller
call :pyInstaller
echo [+] Building Done!

REM Las siguientes dos líneas están comentadas; si se activan, borrarán las carpetas temporales y el ejecutable generado
REM call :clean
REM echo [+] Cleaning Done!

REM Pausa la ejecución esperando que el usuario presione una tecla sin mostrar el mensaje estándar ("Presione una tecla...")
pause>NUL
exit

:pyInstaller
echo [+] Starting pyInstaller...

REM Ejecuta PyInstaller para empaquetar el servidor Python (..\server.py) en un solo archivo ejecutable
pyinstaller --onefile ^
 --console ^
 --add-data "..\..\assets;assets" ^
 --add-data "..\..\stub;stub" ^
 --add-data "..\..\templates;templates" ^
 --add-data "..\..\villages;villages" ^
 --add-data "..\..\config;config" ^
 --paths ..\. ^
 --workpath .\work ^
 --distpath .\dist ^
 --specpath .\bundle ^
 --noconfirm ^
 --icon=..\icon.ico ^
 --noupx ^
 --name %NAME% ..\server.py

REM Explicación de los parámetros usados arriba:
REM --onefile       : Empaqueta todo el programa y sus dependencias en un único archivo .exe
REM --console       : Muestra la ventana de terminal/consola al ejecutar el programa (útil para ver logs del servidor)
REM --add-data      : Incluye carpetas externas dentro del ejecutable (formato "ruta_origen;ruta_destino_interna")
REM --paths ..\.    : Añade la carpeta padre a la ruta de búsqueda de módulos de Python
REM --workpath      : Carpeta donde se guardan los archivos temporales de compilación
REM --distpath      : Carpeta final donde se guardará el archivo .exe terminado
REM --specpath      : Carpeta donde se guardará el archivo de configuración .spec generado
REM --noconfirm     : Sobrescribe carpetas de salida previas sin pedir confirmación
REM --icon          : Asigna el ícono personalizado al ejecutable
REM --noupx         : Desactiva la compresión UPX (evita falsos positivos en antivirus)
REM --name          : Define el nombre del ejecutable usando la variable %NAME% definida al inicio

REM --debug bootloader (Opción desactivada para depurar errores de arranque del ejecutable)
echo [+] pyInstaller Done.
REM Retorna el control al punto donde fue llamada esta subrutina (:main)
EXIT /B 0

:clean
REM Subrutina de limpieza para eliminar las carpetas y archivos generados durante la compilación
echo [+] Cleaning...
rm .\work\*
rm .\work\.*
rmdir .\work
rm .\dist\*
rm .\dist\.*
rmdir .\dist
rm .\bundle\*
rm .\bundle\.*
rmdir .\bundle
echo [+] Cleaning Done.
EXIT /B 0
