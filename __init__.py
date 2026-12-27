# -*- coding: utf-8 -*-
"""DinoAtlas: dinosaurios y paleogeografía en QGIS."""


def classFactory(iface):  # pylint: disable=invalid-name
    from .dinoatlas import DinoAtlas
    return DinoAtlas(iface)
