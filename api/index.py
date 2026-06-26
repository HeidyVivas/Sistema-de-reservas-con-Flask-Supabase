"""Punto de entrada para el runtime Python de Vercel.

Vercel detecta la variable `app` (objeto WSGI de Flask) y la expone
como función serverless. Esta ruta se mapea desde vercel.json.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app  # noqa: E402  (necesario tras ajustar sys.path)
