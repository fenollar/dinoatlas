# -*- coding: utf-8 -*-
"""Carga de las capas de DinoAtlas, estilos y filtro por piso."""
from qgis.core import (QgsProject, QgsVectorLayer, QgsAction, QgsCategorizedSymbolRenderer,
                       QgsRendererCategory, QgsSymbol, QgsPalLayerSettings,
                       QgsVectorLayerSimpleLabeling, QgsTextFormat,
                       QgsTextBufferSettings, QgsProperty,
                       QgsCoordinateReferenceSystem)
from qgis.PyQt.QtGui import QColor, QFont

from .i18n import t, GRUPOS, idioma
from .datos import ruta_gpkg

# clave interna -> (capa del GeoPackage, clave de texto del nombre, filtrar por piso)
CAPAS = [
    ("nombres", "nombres", "capa_nombres", True),
    ("fosiles", "fosiles", "capa_fosiles", True),
    ("hex", "hexagonos", "capa_hex", True),
    ("costas", "costas", "capa_costas", True),
    ("actual", "yacimientos", "capa_actual", False),
]


class GestorCapas:
    def __init__(self):
        self.capas = {}

    # -------------------------------------------------------------- utilidades
    def _proy(self):
        return QgsProject.instance()

    def _grupo(self, crear=True):
        raiz = self._proy().layerTreeRoot()
        g = raiz.findGroup(t("capa_grupo"))
        if g is None and crear:
            g = raiz.insertGroup(0, t("capa_grupo"))
        return g

    def cargadas(self):
        vivas = {}
        for k, capa in self.capas.items():
            try:
                if capa is not None and self._proy().mapLayer(capa.id()):
                    vivas[k] = capa
            except RuntimeError:
                pass
        self.capas = vivas
        return len(vivas) == len(CAPAS)

    def quitar(self):
        """Quita del proyecto las capas que leen el GeoPackage (para poder rehacerlo)."""
        ruta = ruta_gpkg().replace("\\", "/").lower()
        ids = [lid for lid, ly in self._proy().mapLayers().items()
               if ruta in ly.source().replace("\\", "/").lower()]
        self._proy().removeMapLayers(ids)
        g = self._grupo(crear=False)
        if g is not None and not g.children():
            self._proy().layerTreeRoot().removeChildNode(g)
        self.capas = {}

    # -------------------------------------------------------------- carga
    def cargar(self, piso_id):
        self.quitar()
        proy = self._proy()
        if not proy.crs().isValid() or proy.crs().authid() != "EPSG:4326":
            proy.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
        grupo = self._grupo()
        for clave, nombre_capa, texto, _ in CAPAS:
            capa = QgsVectorLayer(f"{ruta_gpkg()}|layername={nombre_capa}", t(texto), "ogr")
            if not capa.isValid():
                raise Exception(f"No se puede abrir la capa {nombre_capa}")
            proy.addMapLayer(capa, False)
            grupo.addLayer(capa)
            self.capas[clave] = capa
        self.estilos()
        self.filtrar(piso_id)
        self.visible("actual", False)

    # -------------------------------------------------------------- estilo
    def _por_grupo(self, capa, tamano=None, opacidad=1.0):
        cats = []
        for cod, es, en, color in GRUPOS:
            s = QgsSymbol.defaultSymbol(capa.geometryType())
            s.setColor(QColor(color))
            s.setOpacity(opacidad)
            if tamano:
                s.setSize(tamano)
            cats.append(QgsRendererCategory(cod, s, es if idioma() == "es" else en))
        capa.setRenderer(QgsCategorizedSymbolRenderer("grupo", cats))

    def estilos(self):
        c = self.capas
        self._por_grupo(c["fosiles"], tamano=2.4)
        self._por_grupo(c["hex"], opacidad=0.6)
        self._por_grupo(c["actual"], tamano=1.6)
        sym = c["costas"].renderer().symbol()
        sym.setColor(QColor("#e8dcc0"))
        sym.symbolLayer(0).setStrokeColor(QColor("#8c7a5b"))
        sym.symbolLayer(0).setStrokeWidth(0.2)
        # etiquetas de continentes y mares
        nom = c["nombres"]
        nom.renderer().symbol().setOpacity(0)
        pal = QgsPalLayerSettings()
        pal.fieldName = "nombre_es" if idioma() == "es" else "nombre_en"
        fmt = QgsTextFormat()
        fmt.setFont(QFont("Georgia", 11, QFont.Bold))
        fmt.setSize(11)
        buf = QgsTextBufferSettings()
        buf.setEnabled(True)
        buf.setSize(1.2)
        fmt.setBuffer(buf)
        pal.setFormat(fmt)
        props = pal.dataDefinedProperties()
        props.setProperty(QgsPalLayerSettings.Color, QgsProperty.fromExpression(
            "CASE WHEN \"tipo\" = 'mar' THEN '#1f5f8b' ELSE '#3b2a1a' END"))
        props.setProperty(QgsPalLayerSettings.Italic, QgsProperty.fromExpression(
            "\"tipo\" = 'mar'"))
        pal.setDataDefinedProperties(props)
        nom.setLabeling(QgsVectorLayerSimpleLabeling(pal))
        nom.setLabelsEnabled(True)
        self._acciones(c["fosiles"])
        for capa in c.values():
            capa.triggerRepaint()

    def _acciones(self, capa):
        """Acciones de capa: abrir la reconstrucción en Commons y Wikipedia."""
        if "recreacion" not in capa.fields().names():
            return
        gestor = capa.actions()
        gestor.clearActions()
        wiki = "wiki_es" if idioma() == "es" else "wiki_en"
        for nombre, campo in ((t("a_recreacion"), "recreacion"), (t("a_wiki"), wiki)):
            accion = QgsAction(QgsAction.OpenUrl, nombre, f'[% "{campo}" %]',
                               "", False, nombre, {"Feature", "Canvas"})
            gestor.addAction(accion)

    def idioma_cambiado(self):
        """Renombra capas y grupo y rehace estilos al cambiar de idioma."""
        if not self.cargadas():
            return
        raiz = self._proy().layerTreeRoot()
        for clave, _, texto, _ in CAPAS:
            self.capas[clave].setName(t(texto))
        nodo = raiz.findLayer(self.capas["fosiles"].id())
        if nodo is not None and nodo.parent() is not None:
            nodo.parent().setName(t("capa_grupo"))
        self.estilos()

    # -------------------------------------------------------------- filtro y visibilidad
    def filtrar(self, piso_id):
        for clave, _, _, por_piso in CAPAS:
            if por_piso and clave in self.capas:
                self.capas[clave].setSubsetString(f"\"piso_id\" = {int(piso_id)}")

    def visible(self, clave, si):
        capa = self.capas.get(clave)
        if capa is None:
            return
        nodo = self._proy().layerTreeRoot().findLayer(capa.id())
        if nodo is not None:
            nodo.setItemVisibilityChecked(bool(si))
