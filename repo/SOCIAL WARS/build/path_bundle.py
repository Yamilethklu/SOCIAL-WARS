import sys
import os

# Añade la subcarpeta "bundle" (relativa a la ubicación del ejecutable actual) a la ruta de búsqueda de módulos de Python
sys.path.append(os.path.join(os.path.dirname(sys.argv[0]), "bundle"))
