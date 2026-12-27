# -*- coding: utf-8 -*-
"""
Descarga los datos (PBDB y GPlates) y construye el GeoPackage de DinoAtlas.

Capas del GeoPackage:
  fosiles      registros de la PBDB; geometría = posición antigua (PALEOMAP)
  yacimientos  colecciones de la PBDB; geometría = posición actual
  costas       líneas de costa antiguas (GPlates, PALEOMAP), una serie por piso
  hexagonos    grupo dominante por hexágono y piso (coordenadas antiguas)
  nombres      etiquetas de continentes y mares antiguos por piso
"""
import os
import csv
import json
import math
import urllib.parse
from collections import Counter, defaultdict

from qgis.core import (QgsApplication, QgsTask, QgsVectorLayer, QgsFeature,
                       QgsGeometry, QgsPointXY, QgsField, QgsFields, QgsSpatialIndex,
                       QgsVectorFileWriter, QgsCoordinateTransformContext, QgsWkbTypes)
from qgis.PyQt.QtCore import QVariant, pyqtSignal

from .i18n import PISOS
from .red import get_cache

MODELO = "PALEOMAP"
TAM_HEX = 4.0
LOTE = 150
PBDB = "https://paleobiodb.org/data1.2/occs/list.csv?vocab=pbdb&limit=all&base_name="
GWS = "https://gws.gplates.org/reconstruct/"

# (código de grupo, nombre base en la PBDB). El orden importa: el primero gana.
GRUPOS_PBDB = [
    ("theropoda", "Theropoda^Aves"),
    ("sauropoda", "Sauropoda"),
    ("sauropodomorpha", "Sauropodomorpha^Sauropoda"),
    ("ornithopoda", "Ornithopoda"),
    ("thyreophora", "Thyreophora"),
    ("ceratopsia", "Ceratopsia"),
    ("pachycephalosauria", "Pachycephalosauria"),
]
CODIGOS = [g for g, _ in GRUPOS_PBDB]

# (español, inglés, tipo, lon_actual, lat_actual, desde_ma, hasta_ma)
# El ancla es un punto actual que GPlates lleva a su posición antigua (aproximado).
NOMBRES = [
    ("Pangea", "Pangaea", "continente", 20.0, 5.0, 237.0, 175.0),
    ("Laurasia", "Laurasia", "continente", 70.0, 55.0, 175.0, 66.0),
    ("Gondwana", "Gondwana", "continente", 25.0, -15.0, 175.0, 100.5),
    ("Laramidia", "Laramidia", "continente", -111.0, 40.0, 100.5, 66.0),
    ("Appalachia", "Appalachia", "continente", -80.0, 38.0, 100.5, 66.0),
    ("Archipiélago europeo", "European archipelago", "continente", 5.0, 47.0, 165.0, 66.0),
    ("India", "India", "continente", 78.0, 20.0, 120.0, 66.0),
    ("Mar de Tetis", "Tethys Sea", "mar", 45.0, 30.0, 237.0, 66.0),
    ("Vía Marítima Interior Occidental", "Western Interior Seaway", "mar",
     -100.0, 45.0, 100.5, 70.0),
]


def carpeta_datos():
    ruta = os.path.join(QgsApplication.qgisSettingsDirPath(), "dinoatlas")
    os.makedirs(os.path.join(ruta, "cache"), exist_ok=True)
    return ruta


def ruta_gpkg():
    return os.path.join(carpeta_datos(), "dinoatlas.gpkg")


def hay_datos():
    return os.path.exists(ruta_gpkg())


# ------------------------------------------------------------------ utilidades
def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _edad_piso(p):
    return round((p[5] + p[6]) / 2, 1)


def _piso_de(edad):
    for p in PISOS:
        if p[6] <= edad <= p[5]:
            return p[0]
    return None


def _leer_pbdb(ruta):
    with open(ruta, encoding="utf-8") as f:
        texto = f.read()
    if "occurrence_no" not in texto[:300]:
        raise Exception("Respuesta inesperada de la PBDB: " + texto[:200])
    return list(csv.DictReader(texto.splitlines()))


def _coords_gws(ruta, n):
    with open(ruta, encoding="utf-8") as f:
        res = json.load(f)
    coords = res.get("coordinates") if isinstance(res, dict) else None
    if coords is None and isinstance(res, dict) and "features" in res:
        coords = [ft["geometry"]["coordinates"] if ft.get("geometry") else None
                  for ft in res["features"]]
    if not coords or len(coords) != n:
        raise Exception("Respuesta inesperada de GPlates: " + str(res)[:200])
    return coords


def _capa(tipo, campos):
    capa = QgsVectorLayer(f"{tipo}?crs=EPSG:4326", "tmp", "memory")
    fs = QgsFields()
    for n, t in campos:
        fs.append(QgsField(n, t))
    capa.dataProvider().addAttributes(fs)
    capa.updateFields()
    return capa


def _guardar(capa, gpkg, nombre, primera):
    op = QgsVectorFileWriter.SaveVectorOptions()
    op.driverName = "GPKG"
    op.layerName = nombre
    op.fileEncoding = "UTF-8"
    op.actionOnExistingFile = (QgsVectorFileWriter.CreateOrOverwriteFile if primera
                               else QgsVectorFileWriter.CreateOrOverwriteLayer)
    res = QgsVectorFileWriter.writeAsVectorFormatV3(
        capa, gpkg, QgsCoordinateTransformContext(), op)
    if res[0] != QgsVectorFileWriter.NoError:
        raise Exception(f"Error guardando {nombre}: {res[1]}")


SQ3 = math.sqrt(3)


def _hex_de(x, y, s):
    q = (SQ3 / 3 * x - y / 3) / s
    r = (2 / 3 * y) / s
    cx, cz = q, r
    cy = -cx - cz
    rx, ry, rz = round(cx), round(cy), round(cz)
    dx, dy, dz = abs(rx - cx), abs(ry - cy), abs(rz - cz)
    if dx > dy and dx > dz:
        rx = -ry - rz
    elif dy > dz:
        ry = -rx - rz
    else:
        rz = -rx - ry
    return rx, rz


def _poligono_hex(q, r, s):
    cx = s * SQ3 * (q + r / 2)
    cy = s * 1.5 * r
    pts = [QgsPointXY(cx + s * math.cos(math.radians(60 * i - 30)),
                      max(-90.0, min(90.0, cy + s * math.sin(math.radians(60 * i - 30)))))
           for i in range(6)]
    return QgsGeometry.fromPolygonXY([pts + [pts[0]]])


def enlaces(genero):
    """Enlaces a Wikipedia (es, en) y a la búsqueda de reconstrucciones en Commons."""
    if not genero:
        return ["", "", ""]
    g = urllib.parse.quote(genero.replace(" ", "_"))
    busqueda = urllib.parse.quote_plus(f"{genero} restoration")
    return [f"https://es.wikipedia.org/wiki/{g}",
            f"https://en.wikipedia.org/wiki/{g}",
            "https://commons.wikimedia.org/w/index.php?title=Special:MediaSearch"
            f"&type=image&search={busqueda}"]


def _indice(geoms):
    idx = QgsSpatialIndex()
    for i, g in enumerate(geoms):
        f = QgsFeature(i)
        f.setGeometry(g)
        idx.addFeature(f)
    return idx


def _solo_poligonos(g):
    """Deja solo las partes poligonales de una geometría (como multipolígono)."""
    if g is None or g.isEmpty():
        return None
    if g.type() == QgsWkbTypes.PolygonGeometry:
        g.convertToMultiType()
        return g
    partes = [p for p in g.asGeometryCollection()
              if p.type() == QgsWkbTypes.PolygonGeometry and not p.isEmpty()]
    if not partes:
        return None
    res = QgsGeometry.collectGeometry(partes)
    res.convertToMultiType()
    return res


def _recortar(hexagono, geoms, idx):
    """Recorta la celda con la tierra emergida de ese piso, para que la zona
    coincida con la forma de los continentes. Si el yacimiento queda en la orilla
    (fuera de la tierra por pocos km), se usa la tierra ensanchada 1°."""
    ids = idx.intersects(hexagono.boundingBox())
    if not ids:
        return None
    tierra = QgsGeometry.unaryUnion([geoms[i].makeValid() for i in ids])
    for margen in (0, 1.0):
        base = tierra if margen == 0 else tierra.buffer(margen, 4)
        res = _solo_poligonos(hexagono.intersection(base))
        if res is not None and res.area() > 0.05:
            return res
    return None


# ------------------------------------------------------------------ construcción
def construir(destino, progreso=None, cancelado=None, log=None):
    """Descarga todo y escribe el GeoPackage en `destino`."""
    cache = os.path.join(carpeta_datos(), "cache")

    def paso(pct, msg=""):
        if progreso:
            progreso(pct)
        if log and msg:
            log(msg)
        if cancelado and cancelado():
            raise InterruptedError()

    def bajar(url, nombre):
        return get_cache(url, os.path.join(cache, nombre))

    # 1. Registros de la PBDB y grupos
    paso(1, "PBDB: Dinosauria")
    todos = _leer_pbdb(bajar(PBDB + "Dinosauria^Aves&show=coords,paleoloc,class",
                             "pbdb_dinosauria.csv"))
    grupo_de = {}
    for i, (cod, base) in enumerate(GRUPOS_PBDB):
        paso(3 + i, "PBDB: " + base)
        nombre = "pbdb_" + base.replace("^", "_sin_") + ".csv"
        for f in _leer_pbdb(bajar(PBDB + base, nombre)):
            grupo_de.setdefault(f["occurrence_no"], cod)

    registros = []
    for f in todos:
        lng, lat = _num(f.get("lng")), _num(f.get("lat"))
        mx, mn = _num(f.get("max_ma")), _num(f.get("min_ma"))
        if None in (lng, lat, mx, mn):
            continue
        edad = round((mx + mn) / 2, 2)
        fam = f.get("family", "")
        if fam in ("", "NO_FAMILY_SPECIFIED"):
            fam = ""
        intervalo = f.get("early_interval", "")
        if f.get("late_interval"):
            intervalo += " – " + f["late_interval"]
        registros.append(dict(
            occ=int(f["occurrence_no"]), coll=int(f.get("collection_no") or 0),
            nombre=f.get("accepted_name", ""), rango=f.get("accepted_rank", ""),
            genero=f.get("genus", "") or "", familia=fam,
            grupo=grupo_de.get(f["occurrence_no"], "indet"), intervalo=intervalo,
            max_ma=mx, min_ma=mn, edad=edad, piso=_piso_de(edad),
            lng=lng, lat=lat, plng=None, plat=None))

    # 2. Posición antigua de cada yacimiento con PALEOMAP (mismo modelo que las costas)
    pendientes = defaultdict(dict)
    for r in registros:
        if r["piso"] is not None:
            pendientes[r["piso"]].setdefault(r["coll"], (r["lng"], r["lat"]))
    lotes = []
    for piso, colls in pendientes.items():
        items = list(colls.items())
        for i in range(0, len(items), LOTE):
            lotes.append((piso, i // LOTE, items[i:i + LOTE]))
    paleo = {}
    for k, (piso, n, lote) in enumerate(lotes):
        paso(10 + int(40 * k / max(1, len(lotes))), f"GPlates: yacimientos {k + 1}/{len(lotes)}")
        edad = _edad_piso(PISOS[piso])
        lons = ",".join(f"{c[1][0]:.4f}" for c in lote)
        lats = ",".join(f"{c[1][1]:.4f}" for c in lote)
        url = f"{GWS}reconstruct_points/?lons={lons}&lats={lats}&time={edad}&model={MODELO}"
        try:
            coords = _coords_gws(bajar(url, f"puntos_{MODELO}_{piso}_{n}.json"), len(lote))
        except Exception as e:
            if log:
                log(f"Aviso: {e}")
            continue
        for (coll, _), c in zip(lote, coords):
            if c and c[0] is not None:
                paleo[(coll, piso)] = (c[0], c[1])
    for r in registros:
        p = paleo.get((r["coll"], r["piso"]))
        if p:
            r["plng"], r["plat"] = p

    # 3. Capa de fósiles (posición antigua) y de yacimientos (posición actual)
    paso(52, "GeoPackage: fósiles")
    campos = [("occurrence_no", QVariant.Int), ("collection_no", QVariant.Int),
              ("nombre", QVariant.String), ("rango", QVariant.String),
              ("genero", QVariant.String), ("familia", QVariant.String),
              ("grupo", QVariant.String), ("intervalo", QVariant.String),
              ("max_ma", QVariant.Double), ("min_ma", QVariant.Double),
              ("edad_ma", QVariant.Double), ("piso_id", QVariant.Int),
              ("lng", QVariant.Double), ("lat", QVariant.Double),
              ("paleolng", QVariant.Double), ("paleolat", QVariant.Double),
              ("wiki_es", QVariant.String), ("wiki_en", QVariant.String),
              ("recreacion", QVariant.String)]
    fos = _capa("Point", campos)
    feats = []
    for r in registros:
        if r["plng"] is None or r["piso"] is None:
            continue
        ft = QgsFeature(fos.fields())
        ft.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(r["plng"], r["plat"])))
        ft.setAttributes([r["occ"], r["coll"], r["nombre"], r["rango"], r["genero"],
                          r["familia"], r["grupo"], r["intervalo"], r["max_ma"],
                          r["min_ma"], r["edad"], r["piso"], r["lng"], r["lat"],
                          r["plng"], r["plat"]] + enlaces(r["genero"]))
        feats.append(ft)
    fos.dataProvider().addFeatures(feats)
    _guardar(fos, destino, "fosiles", primera=True)

    por_coll = defaultdict(list)
    for r in registros:
        por_coll[r["coll"]].append(r)
    yac = _capa("Point", [("collection_no", QVariant.Int), ("n_registros", QVariant.Int),
                          ("generos", QVariant.String), ("grupo", QVariant.String),
                          ("intervalo", QVariant.String), ("edad_ma", QVariant.Double),
                          ("piso_id", QVariant.Int)])
    feats = []
    for coll, rs in por_coll.items():
        generos = sorted({r["genero"] for r in rs if r["genero"]})
        ft = QgsFeature(yac.fields())
        ft.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(rs[0]["lng"], rs[0]["lat"])))
        ft.setAttributes([coll, len(rs), ", ".join(generos)[:250],
                          Counter(r["grupo"] for r in rs).most_common(1)[0][0],
                          rs[0]["intervalo"], rs[0]["edad"], rs[0]["piso"]])
        feats.append(ft)
    yac.dataProvider().addFeatures(feats)
    _guardar(yac, destino, "yacimientos", primera=False)

    # 4. Costas antiguas
    cst = _capa("MultiPolygon", [("piso_id", QVariant.Int), ("edad_ma", QVariant.Double)])
    feats = []
    tierra = defaultdict(list)   # piso -> geometrías de costa (para recortar las zonas)
    for k, p in enumerate(PISOS):
        paso(55 + int(30 * k / len(PISOS)), f"GPlates: costas {p[2]}")
        edad = _edad_piso(p)
        ruta = bajar(f"{GWS}coastlines/?time={edad}&model={MODELO}",
                     f"costas_{MODELO}_{edad}.geojson")
        tmp = QgsVectorLayer(ruta, "tmp", "ogr")
        for g in tmp.getFeatures():
            geom = g.geometry()
            if geom.isEmpty():
                continue
            geom.convertToMultiType()
            tierra[p[0]].append(geom)
            ft = QgsFeature(cst.fields())
            ft.setGeometry(geom)
            ft.setAttributes([p[0], edad])
            feats.append(ft)
    cst.dataProvider().addFeatures(feats)
    _guardar(cst, destino, "costas", primera=False)

    # 5. Hexágonos de grupo dominante
    paso(87, "Hexágonos")
    celdas = defaultdict(list)
    for r in registros:
        if r["piso"] is not None and r["plng"] is not None:
            celdas[(r["piso"],) + _hex_de(r["plng"], r["plat"], TAM_HEX)].append(r)
    campos = [("piso_id", QVariant.Int), ("grupo", QVariant.String),
              ("n_registros", QVariant.Int), ("n_generos", QVariant.Int)]
    campos += [("pct_" + c, QVariant.Double) for c in CODIGOS + ["indet"]]
    hx = _capa("MultiPolygon", campos)
    feats = []
    indices = {}
    for (piso, q, rr), rs in celdas.items():
        cuenta = Counter(x["grupo"] for x in rs)
        det = [g for g, _ in cuenta.most_common() if g != "indet"]
        if piso not in indices:
            indices[piso] = _indice(tierra.get(piso, []))
        geom = _recortar(_poligono_hex(q, rr, TAM_HEX), tierra.get(piso, []), indices[piso])
        if geom is None:
            continue
        ft = QgsFeature(hx.fields())
        ft.setGeometry(geom)
        ft.setAttributes([piso, det[0] if det else "indet", len(rs),
                          len({x["genero"] for x in rs if x["genero"]})] +
                         [round(100 * cuenta.get(c, 0) / len(rs), 1)
                          for c in CODIGOS + ["indet"]])
        feats.append(ft)
    hx.dataProvider().addFeatures(feats)
    _guardar(hx, destino, "hexagonos", primera=False)

    # 6. Nombres de continentes y mares
    nom = _capa("Point", [("nombre_es", QVariant.String), ("nombre_en", QVariant.String),
                          ("tipo", QVariant.String), ("piso_id", QVariant.Int)])
    feats = []
    for k, p in enumerate(PISOS):
        paso(90 + int(9 * k / len(PISOS)), f"GPlates: nombres {p[2]}")
        edad = _edad_piso(p)
        validos = [n for n in NOMBRES if n[6] <= edad <= n[5]]
        if not validos:
            continue
        pts = ",".join(f"{n[3]},{n[4]}" for n in validos)
        url = f"{GWS}reconstruct_points/?points={pts}&time={edad}&model={MODELO}"
        try:
            coords = _coords_gws(bajar(url, f"nombres_{MODELO}_{edad}.json"), len(validos))
        except Exception as e:
            if log:
                log(f"Aviso: {e}")
            continue
        for n, c in zip(validos, coords):
            if c:
                ft = QgsFeature(nom.fields())
                ft.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(c[0], c[1])))
                ft.setAttributes([n[0], n[1], n[2], p[0]])
                feats.append(ft)
    nom.dataProvider().addFeatures(feats)
    _guardar(nom, destino, "nombres", primera=False)
    paso(100, "OK")
    return len(registros)


class TareaDatos(QgsTask):
    """Construye el GeoPackage en segundo plano."""
    mensaje = pyqtSignal(str)

    def __init__(self, destino):
        super().__init__("DinoAtlas", QgsTask.CanCancel)
        self.destino = destino
        self.error = None
        self.n = 0

    def run(self):
        try:
            self.n = construir(self.destino, progreso=self.setProgress,
                               cancelado=self.isCanceled, log=self.mensaje.emit)
            return True
        except InterruptedError:
            return False
        except Exception as e:
            self.error = str(e)
            return False
