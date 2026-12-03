import os

from tests.env import TEST_ENV

# app.main crea la app al importarse y lee la configuración del entorno.
os.environ.update(TEST_ENV)
