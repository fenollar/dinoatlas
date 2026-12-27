# -*- coding: utf-8 -*-
"""Descargas con el gestor de red de QGIS (respeta proxy y SSL de QGIS)."""
import os

from qgis.PyQt.QtCore import QUrl
from qgis.PyQt.QtNetwork import QNetworkRequest
from qgis.core import QgsBlockingNetworkRequest

AGENTE = b"QGIS-DinoAtlas-plugin"


def get(url):
    """Devuelve el contenido de la URL como bytes, o lanza una excepción."""
    peticion = QNetworkRequest(QUrl.fromEncoded(url.encode("ascii")))
    peticion.setRawHeader(b"User-Agent", AGENTE)
    req = QgsBlockingNetworkRequest()
    err = req.get(peticion, True)
    if err != QgsBlockingNetworkRequest.NoError:
        raise Exception(req.errorMessage())
    return bytes(req.reply().content())


def get_cache(url, ruta, forzar=False):
    """Descarga a un fichero de caché, salvo que ya exista."""
    if os.path.exists(ruta) and os.path.getsize(ruta) > 0 and not forzar:
        return ruta
    datos = get(url)
    tmp = ruta + ".part"
    with open(tmp, "wb") as f:
        f.write(datos)
    os.replace(tmp, ruta)
    return ruta
