# SOCIAL WARS — carga del proyecto completo

Este repositorio es para reunir el proyecto completo en una sola estructura y facilitar su revisión.

## Cómo subir los archivos

La forma más sencilla para subir carpetas completas es usar **GitHub Desktop**:

1. Instala GitHub Desktop e inicia sesión con la cuenta que tiene acceso a este repositorio.
2. Clona `https://github.com/Yamilethklu/SOCIAL-WARS.git` en tu computadora.
3. Descomprime las partes que enviaste y copia el contenido del proyecto dentro de la carpeta clonada. Integra las carpetas en su ubicación original; no dejes cada parte como un ZIP separado.
4. Conserva nombres y rutas de carpetas. No cambies nombres de archivos ni sobrescribas archivos repetidos sin revisar cuál es la versión más reciente.
5. En GitHub Desktop revisa los cambios, escribe un resumen como `Subir archivos completos del juego` y selecciona **Commit to main**.
6. Pulsa **Push origin** para subirlos al repositorio.
7. Envíame el enlace al repositorio cuando termine la carga.

## Estructura sugerida

Mantén la estructura original del proyecto, por ejemplo:

```text
SOCIAL-WARS/
├── config/
├── mods/
├── saves/
├── templates/
├── tools/
├── villages/
├── server.py
├── engine.py
└── requirements.txt
```

Incluye también, si existen, el cliente o archivo que abrías con Ruffle, los recursos originales y exportados, mapas, sprites, sonidos, fuentes y el avance HTML5. No subas contraseñas, tokens, claves privadas ni datos personales de jugadores.

## Archivos grandes

GitHub rechaza archivos individuales de más de 100 MB. Si un archivo supera ese tamaño, no lo cortes en partes dentro del repositorio: avísame para preparar Git LFS o una transferencia alternativa. Git LFS puede tener límites de almacenamiento y transferencia según la cuenta.

Los ZIP que se subieron por separado sirven para transferir partes, pero para revisar el proyecto conviene subir aquí los archivos descomprimidos y reunidos en sus carpetas originales.
