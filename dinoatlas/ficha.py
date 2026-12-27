# -*- coding: utf-8 -*-
"""Herramienta de clic y ficha con información e imagen de Wikipedia."""
import html
import json
import re
import urllib.parse

from qgis.core import (QgsFeatureRequest, QgsRectangle, QgsCoordinateTransform,
                       QgsProject, QgsPointXY, QgsGeometry)
from qgis.gui import QgsMapToolEmitPoint
from qgis.PyQt.QtCore import Qt, pyqtSignal
from qgis.PyQt.QtGui import QPixmap
from qgis.PyQt.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                                 QTextBrowser, QDialogButtonBox, QApplication)

from .i18n import t, idioma, nombre_grupo, nombre_piso, nombre_periodo, fmt_num, GRUPOS
from .red import get


class HerramientaFicha(QgsMapToolEmitPoint):
    """Al hacer clic busca el fósil más cercano; si no hay, el hexágono."""
    encontrado = pyqtSignal(str, object)   # ("fosil" | "hex", QgsFeature)

    def __init__(self, canvas, gestor):
        super().__init__(canvas)
        self.gestor = gestor
        self.canvasClicked.connect(self._clic)

    def _clic(self, punto, _boton):
        canvas = self.canvas()
        tol = canvas.mapUnitsPerPixel() * 8
        for clave in ("fosiles", "hex"):
            capa = self.gestor.capas.get(clave)
            nodo = QgsProject.instance().layerTreeRoot().findLayer(capa.id()) if capa else None
            if capa is None or nodo is None or not nodo.isVisible():
                continue
            tr = QgsCoordinateTransform(canvas.mapSettings().destinationCrs(), capa.crs(),
                                        QgsProject.instance())
            p = tr.transform(punto)
            if clave == "fosiles":
                rect = QgsRectangle(p.x() - tol, p.y() - tol, p.x() + tol, p.y() + tol)
            else:
                rect = QgsRectangle(p.x(), p.y(), p.x(), p.y())
            req = QgsFeatureRequest().setFilterRect(rect)
            candidatos = list(capa.getFeatures(req))
            if clave == "hex":
                pg = QgsGeometry.fromPointXY(QgsPointXY(p))
                candidatos = [f for f in candidatos if f.geometry().contains(pg)]
            if candidatos:
                pg = QgsGeometry.fromPointXY(QgsPointXY(p))
                mejor = min(candidatos, key=lambda f: f.geometry().distance(pg))
                self.encontrado.emit("fosil" if clave == "fosiles" else "hex", mejor)
                return


# -------------------------------------------------------------- Wikipedia
def _wikipedia(titulo):
    """Devuelve (texto, url_pagina, url_imagen, nombre_fichero) o None."""
    for lang in ([idioma(), "en"] if idioma() != "en" else ["en"]):
        url = (f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/"
               + urllib.parse.quote(titulo.replace(" ", "_")))
        try:
            d = json.loads(get(url).decode("utf-8"))
        except Exception:
            d = {}   # sin artículo en este idioma: se prueba el siguiente
        if d.get("type") == "disambiguation" or not d.get("extract"):
            continue
        img = (d.get("thumbnail") or {}).get("source")
        fichero = None
        orig = (d.get("originalimage") or {}).get("source")
        if orig:
            fichero = urllib.parse.unquote(orig.rsplit("/", 1)[-1])
        pagina = ((d.get("content_urls") or {}).get("desktop") or {}).get("page")
        return d.get("extract"), pagina, img, fichero
    return None


def _licencia(fichero):
    """Autor y licencia de una imagen de Wikimedia Commons."""
    url = ("https://commons.wikimedia.org/w/api.php?action=query&format=json"
           "&prop=imageinfo&iiprop=extmetadata&titles="
           + urllib.parse.quote("File:" + fichero))
    try:
        d = json.loads(get(url).decode("utf-8"))
        pag = next(iter(d["query"]["pages"].values()))
        meta = pag["imageinfo"][0]["extmetadata"]
        autor = re.sub("<[^>]+>", "", meta.get("Artist", {}).get("value", "")).strip()
        lic = meta.get("LicenseShortName", {}).get("value", "")
        return autor, lic
    except Exception:
        return "", ""


def _recreacion(genero):
    """Busca en Commons una reconstrucción del género con licencia libre.
    Devuelve (url_miniatura, autor, licencia, url_pagina) o None."""
    url = ("https://commons.wikimedia.org/w/api.php?action=query&format=json"
           "&generator=search&gsrnamespace=6&gsrlimit=10&prop=imageinfo"
           "&iiprop=url|extmetadata&iiurlwidth=420&gsrsearch="
           + urllib.parse.quote(f"{genero} restoration"))
    try:
        d = json.loads(get(url).decode("utf-8"))
    except Exception:
        return None
    paginas = sorted((d.get("query") or {}).get("pages", {}).values(),
                     key=lambda p: p.get("index", 99))
    claves = ("restoration", "reconstruction", "life", "recreation", "paleoart")
    for pag in paginas:
        titulo = pag.get("title", "").lower()
        if genero.lower() not in titulo or not any(k in titulo for k in claves):
            continue
        info = (pag.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        lic = meta.get("LicenseShortName", {}).get("value", "")
        if not lic or "fair use" in lic.lower():
            continue
        autor = re.sub("<[^>]+>", "", meta.get("Artist", {}).get("value", "")).strip()
        thumb = info.get("thumburl") or info.get("url")
        if thumb:
            return thumb, autor, lic, info.get("descriptionurl", "")
    return None


# -------------------------------------------------------------- diálogo
class DialogoFicha(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(t("ficha"))
        self.setMinimumSize(420, 520)
        lay = QVBoxLayout(self)
        self.imagen = QLabel()
        self.imagen.setAlignment(Qt.AlignCenter)
        self.pie_imagen = QLabel()
        self.pie_imagen.setWordWrap(True)
        self.pie_imagen.setAlignment(Qt.AlignCenter)
        self.texto = QTextBrowser()
        self.texto.setOpenExternalLinks(True)
        botones = QDialogButtonBox(QDialogButtonBox.Close)
        botones.rejected.connect(self.close)
        lay.addWidget(self.imagen)
        lay.addWidget(self.pie_imagen)
        lay.addWidget(self.texto, 1)
        fila = QHBoxLayout()
        fila.addStretch()
        fila.addWidget(botones)
        lay.addLayout(fila)

    def _limpiar(self):
        self.setWindowTitle(t("ficha"))
        self.imagen.clear()
        self.imagen.hide()
        self.pie_imagen.clear()
        self.pie_imagen.hide()

    def mostrar_fosil(self, f, n_en_yac):
        self._limpiar()
        e = html.escape
        nombre = f["nombre"] or "?"
        piso = f["piso_id"]
        filas = [
            (t("f_grupo"), nombre_grupo(f["grupo"])),
            (t("f_familia"), f["familia"] or "—"),
            (t("f_piso"), f"{nombre_piso(piso)} ({nombre_periodo(piso)})"),
            (t("f_intervalo"), f["intervalo"] or "—"),
            (t("f_edad"), f"{fmt_num(f['max_ma'])} – {fmt_num(f['min_ma'])} Ma"),
            (t("f_yacimiento"), str(f["collection_no"])),
            (t("f_en_yac"), str(n_en_yac)),
            (t("f_hoy"), f"{f['lat']:.2f}, {f['lng']:.2f}"),
            (t("f_antes"), f"{f['paleolat']:.2f}, {f['paleolng']:.2f}"),
        ]
        tabla = "".join(f"<tr><td><b>{e(a)}</b></td><td>{e(b)}</td></tr>" for a, b in filas)
        pbdb = ("https://paleobiodb.org/classic/basicCollectionSearch?collection_no="
                f"{int(f['collection_no'])}")
        cuerpo = (f"<h2><i>{e(nombre)}</i></h2><table cellspacing='4'>{tabla}</table>"
                  f"<p><a href='{pbdb}'>{e(t('f_pbdb'))}</a></p>")
        self.texto.setHtml(cuerpo + "<p>…</p>")
        self.show()
        self.raise_()
        QApplication.setOverrideCursor(Qt.WaitCursor)
        QApplication.processEvents()
        try:
            titulo = f["genero"] or nombre.split(" ")[0]
            wiki = _wikipedia(titulo) if titulo else None
            extra = ""
            if "recreacion" in f.fields().names() and f["recreacion"]:
                extra += (f"<p><a href='{e(f['recreacion'])}'>{e(t('f_mas_recre'))}</a></p>")
            img = autor = lic = None
            recre = _recreacion(titulo) if titulo else None
            if recre:
                img, autor, lic, _pag = recre
                rotulo = t("f_recreacion")
            if wiki:
                extracto, pagina, img_wiki, fichero = wiki
                extra = f"<hr><p>{e(extracto)}</p>" + extra
                if pagina:
                    extra += f"<p><a href='{pagina}'>{e(t('f_wiki'))}</a></p>"
                if not img and img_wiki:
                    img = img_wiki
                    autor, lic = _licencia(fichero) if fichero else ("", "")
                    rotulo = t("f_imagen")
            else:
                extra = f"<hr><p>{e(t('f_sin_wiki'))}</p>" + extra
            self.texto.setHtml(cuerpo + extra)
            if img:
                pix = QPixmap()
                if pix.loadFromData(get(img)):
                    self.imagen.setPixmap(pix.scaled(380, 260, Qt.KeepAspectRatio,
                                                     Qt.SmoothTransformation))
                    self.imagen.show()
                    pie = f"{rotulo}: Wikimedia Commons"
                    if autor:
                        pie += f" · {autor}"
                    if lic:
                        pie += f" · {t('f_licencia')} {lic}"
                    self.pie_imagen.setText(pie)
                    self.pie_imagen.show()
        finally:
            QApplication.restoreOverrideCursor()

    def mostrar_hex(self, f):
        self._limpiar()
        e = html.escape
        piso = f["piso_id"]
        barras = ""
        for cod, _, _, color in GRUPOS:
            pct = f["pct_" + cod] or 0
            if pct <= 0:
                continue
            ancho = max(2, int(pct * 2))
            barras += (f"<tr><td>{e(nombre_grupo(cod))}</td><td>"
                       f"<table cellspacing='0' cellpadding='0'><tr>"
                       f"<td bgcolor='{color}' width='{ancho}' height='12'></td>"
                       f"<td>&nbsp;{fmt_num(pct)} %</td></tr></table></td></tr>")
        cuerpo = (f"<h2>{e(nombre_grupo(f['grupo']))}</h2>"
                  f"<p>{e(nombre_piso(piso))} · {e(nombre_periodo(piso))}</p>"
                  f"<table cellspacing='4'>"
                  f"<tr><td><b>{e(t('f_registros'))}</b></td><td>{f['n_registros']}</td></tr>"
                  f"<tr><td><b>{e(t('f_generos'))}</b></td><td>{f['n_generos']}</td></tr>"
                  f"</table><h3>{e(t('f_reparto'))}</h3><table>{barras}</table>"
                  f"<p><small>{e(t('f_nota_hex'))} {e(t('aviso_sesgo'))}</small></p>")
        self.texto.setHtml(cuerpo)
        self.show()
        self.raise_()
