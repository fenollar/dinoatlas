# -*- coding: utf-8 -*-
"""Textos de la interfaz en español e inglés, y tablas de pisos y grupos."""
from qgis.core import QgsSettings

CLAVE_IDIOMA = "dinoatlas/idioma"


def idioma():
    return QgsSettings().value(CLAVE_IDIOMA, "es")


def set_idioma(cod):
    QgsSettings().setValue(CLAVE_IDIOMA, cod)


TEXTOS = {
    "titulo": ("DinoAtlas", "DinoAtlas"),
    "idioma": ("Idioma", "Language"),
    "descargar": ("Descargar / actualizar datos", "Download / update data"),
    "sin_datos": ("Aún no hay datos. Pulsa «Descargar / actualizar datos» "
                  "(tarda unos minutos la primera vez).",
                  "No data yet. Press “Download / update data” "
                  "(it takes a few minutes the first time)."),
    "descargando": ("Descargando y preparando datos…", "Downloading and preparing data…"),
    "datos_ok": ("Datos listos.", "Data ready."),
    "datos_error": ("Error al preparar los datos", "Error while preparing the data"),
    "cancelado": ("Descarga cancelada.", "Download cancelled."),
    "edad": ("Edad", "Age"),
    "reproducir": ("▶ Reproducir", "▶ Play"),
    "pausa": ("⏸ Pausa", "⏸ Pause"),
    "ver": ("Mostrar", "Show"),
    "ver_fosiles": ("Fósiles", "Fossils"),
    "ver_hex": ("Grupo dominante", "Dominant group"),
    "ver_nombres": ("Continentes y mares", "Continents and seas"),
    "ver_actual": ("Yacimientos en el mapa actual", "Sites on today's map"),
    "info": ("Haz clic en un fósil o hexágono para ver su ficha.",
             "Click a fossil or hexagon to see its card."),
    "ficha": ("Ficha", "Info card"),
    "autores": ("Autores: Alejandro Fenollar Rueda y Daniel Ibarra Marinas",
                "Authors: Alejandro Fenollar Rueda and Daniel Ibarra Marinas"),
    "tab_mapa": ("Mapa", "Map"),
    "tab_creditos": ("Créditos", "Credits"),
    "c_lema": ("Dinosaurios y paleogeografía del Mesozoico en QGIS",
               "Mesozoic dinosaurs and palaeogeography in QGIS"),
    "c_version": ("Versión", "Version"),
    "c_autores": ("Autores", "Authors"),
    "c_fuentes": ("Datos y fuentes", "Data and sources"),
    "c_pbdb": ("Registros de fósiles de dinosaurios no avianos.",
               "Non-avian dinosaur fossil records."),
    "c_gplates": ("Costas antiguas y posiciones antiguas de los yacimientos, "
                  "modelo PALEOMAP (C. R. Scotese).",
                  "Ancient coastlines and ancient site positions, "
                  "PALEOMAP model (C. R. Scotese)."),
    "c_wiki": ("Textos e imágenes; cada imagen muestra su autor y licencia.",
               "Texts and images; each image shows its author and licence."),
    "c_licencia": ("Licencia del plugin", "Plugin licence"),
    "c_codigo": ("Código fuente y avisos de errores", "Source code and bug reports"),
    "c_nota": ("Plugin no oficial, sin relación con estos proyectos. Las edades de los "
               "pisos son aproximadas.",
               "Unofficial plugin, not affiliated with these projects. Stage ages are "
               "approximate."),
    "datos_breve": ("Datos: PBDB · GPlates (PALEOMAP) · Wikimedia. Más en «Créditos».",
                    "Data: PBDB · GPlates (PALEOMAP) · Wikimedia. More in “Credits”."),
    "creditos": ("Datos: Paleobiology Database (PBDB) · costas antiguas: GPlates Web "
                 "Service, modelo PALEOMAP (Scotese) · imágenes: Wikipedia/Wikimedia "
                 "Commons (licencia indicada en cada una).",
                 "Data: Paleobiology Database (PBDB) · ancient coastlines: GPlates Web "
                 "Service, PALEOMAP model (Scotese) · images: Wikipedia/Wikimedia "
                 "Commons (licence shown on each)."),
    "aviso_sesgo": ("Ojo: los registros reflejan dónde se ha excavado más, no solo dónde "
                    "vivían más dinosaurios.",
                    "Note: records reflect where most digging has happened, not only "
                    "where most dinosaurs lived."),
    "ma": ("millones de años", "million years ago"),
    "hace": ("hace", ""),
    # capas
    "capa_grupo": ("DinoAtlas", "DinoAtlas"),
    "capa_fosiles": ("Fósiles (posición antigua)", "Fossils (ancient position)"),
    "capa_hex": ("Grupo dominante", "Dominant group"),
    "capa_costas": ("Costas antiguas", "Ancient coastlines"),
    "capa_nombres": ("Continentes y mares", "Continents and seas"),
    "capa_actual": ("Yacimientos (posición actual)", "Sites (present-day position)"),
    # ficha
    "f_grupo": ("Grupo", "Group"),
    "f_familia": ("Familia", "Family"),
    "f_edad": ("Edad", "Age"),
    "f_intervalo": ("Intervalo", "Interval"),
    "f_piso": ("Piso", "Stage"),
    "f_yacimiento": ("Yacimiento (colección PBDB)", "Site (PBDB collection)"),
    "f_hoy": ("Posición actual", "Present-day position"),
    "f_antes": ("Posición antigua", "Ancient position"),
    "f_en_yac": ("Registros en este yacimiento y piso", "Records at this site and stage"),
    "f_wiki": ("Leer más en Wikipedia", "Read more on Wikipedia"),
    "f_pbdb": ("Ver en la PBDB", "View in the PBDB"),
    "f_sin_wiki": ("No se ha encontrado artículo en Wikipedia.",
                   "No Wikipedia article found."),
    "a_recreacion": ("Ver recreación (Wikimedia Commons)", "See reconstruction (Wikimedia Commons)"),
    "a_wiki": ("Abrir en Wikipedia", "Open in Wikipedia"),
    "f_recreacion": ("Recreación", "Reconstruction"),
    "f_mas_recre": ("Buscar más recreaciones en Commons", "Find more reconstructions on Commons"),
    "f_imagen": ("Imagen", "Image"),
    "f_licencia": ("licencia", "licence"),
    "f_dominante": ("Grupo dominante", "Dominant group"),
    "f_registros": ("Registros", "Records"),
    "f_generos": ("Géneros distintos", "Distinct genera"),
    "f_reparto": ("Reparto por grupos", "Share by group"),
    "f_nota_hex": ("Hexágono de 4° en coordenadas antiguas.",
                   "4° hexagon in ancient coordinates."),
}


def t(clave):
    par = TEXTOS.get(clave)
    if par is None:
        return clave
    return par[0] if idioma() == "es" else par[1]


# (código, español, inglés, color)
GRUPOS = [
    ("theropoda", "Terópodos", "Theropods", "#d7301f"),
    ("sauropoda", "Saurópodos", "Sauropods", "#2b8cbe"),
    ("sauropodomorpha", "Sauropodomorfos basales", "Basal sauropodomorphs", "#7bccc4"),
    ("ornithopoda", "Ornitópodos", "Ornithopods", "#31a354"),
    ("thyreophora", "Tireóforos", "Thyreophorans", "#fe9929"),
    ("ceratopsia", "Ceratopsios", "Ceratopsians", "#8856a7"),
    ("pachycephalosauria", "Paquicefalosaurios", "Pachycephalosaurs", "#c994c7"),
    ("indet", "Indeterminados / otros", "Indeterminate / other", "#969696"),
]


def nombre_grupo(cod):
    for c, es, en, _ in GRUPOS:
        if c == cod:
            return es if idioma() == "es" else en
    return cod or ""


# (id, español, inglés, periodo_es, periodo_en, inicio_ma, fin_ma)
# Límites aproximados según la tabla cronoestratigráfica internacional.
PISOS = [
    (0, "Carniense", "Carnian", "Triásico superior", "Late Triassic", 237.0, 227.0),
    (1, "Noriense", "Norian", "Triásico superior", "Late Triassic", 227.0, 208.5),
    (2, "Rhaetiense", "Rhaetian", "Triásico superior", "Late Triassic", 208.5, 201.4),
    (3, "Hettangiense", "Hettangian", "Jurásico inferior", "Early Jurassic", 201.4, 199.5),
    (4, "Sinemuriense", "Sinemurian", "Jurásico inferior", "Early Jurassic", 199.5, 192.9),
    (5, "Pliensbachiense", "Pliensbachian", "Jurásico inferior", "Early Jurassic", 192.9, 184.2),
    (6, "Toarciense", "Toarcian", "Jurásico inferior", "Early Jurassic", 184.2, 174.7),
    (7, "Aaleniense", "Aalenian", "Jurásico medio", "Middle Jurassic", 174.7, 170.9),
    (8, "Bajociense", "Bajocian", "Jurásico medio", "Middle Jurassic", 170.9, 168.2),
    (9, "Bathoniense", "Bathonian", "Jurásico medio", "Middle Jurassic", 168.2, 165.3),
    (10, "Calloviense", "Callovian", "Jurásico medio", "Middle Jurassic", 165.3, 161.5),
    (11, "Oxfordiense", "Oxfordian", "Jurásico superior", "Late Jurassic", 161.5, 154.8),
    (12, "Kimmeridgiense", "Kimmeridgian", "Jurásico superior", "Late Jurassic", 154.8, 149.2),
    (13, "Titoniense", "Tithonian", "Jurásico superior", "Late Jurassic", 149.2, 145.0),
    (14, "Berriasiense", "Berriasian", "Cretácico inferior", "Early Cretaceous", 145.0, 139.8),
    (15, "Valanginiense", "Valanginian", "Cretácico inferior", "Early Cretaceous", 139.8, 132.6),
    (16, "Hauteriviense", "Hauterivian", "Cretácico inferior", "Early Cretaceous", 132.6, 125.8),
    (17, "Barremiense", "Barremian", "Cretácico inferior", "Early Cretaceous", 125.8, 121.4),
    (18, "Aptiense", "Aptian", "Cretácico inferior", "Early Cretaceous", 121.4, 113.0),
    (19, "Albiense", "Albian", "Cretácico inferior", "Early Cretaceous", 113.0, 100.5),
    (20, "Cenomaniense", "Cenomanian", "Cretácico superior", "Late Cretaceous", 100.5, 93.9),
    (21, "Turoniense", "Turonian", "Cretácico superior", "Late Cretaceous", 93.9, 89.8),
    (22, "Coniaciense", "Coniacian", "Cretácico superior", "Late Cretaceous", 89.8, 86.3),
    (23, "Santoniense", "Santonian", "Cretácico superior", "Late Cretaceous", 86.3, 83.6),
    (24, "Campaniense", "Campanian", "Cretácico superior", "Late Cretaceous", 83.6, 72.1),
    (25, "Maastrichtiense", "Maastrichtian", "Cretácico superior", "Late Cretaceous", 72.1, 66.0),
]

# Botones de periodo: (id del primer piso, español, inglés)
PERIODOS = [(0, "Triásico", "Triassic"), (3, "Jurásico", "Jurassic"),
            (14, "Cretácico", "Cretaceous")]


def nombre_piso(i):
    p = PISOS[i]
    return p[1] if idioma() == "es" else p[2]


def nombre_periodo(i):
    p = PISOS[i]
    return p[3] if idioma() == "es" else p[4]


def fmt_num(x):
    s = f"{x:.1f}"
    return s.replace(".", ",") if idioma() == "es" else s
