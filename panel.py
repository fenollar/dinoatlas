# -*- coding: utf-8 -*-
"""Panel lateral de DinoAtlas."""
import os

from qgis.core import QgsApplication, QgsFeatureRequest
from qgis.PyQt.QtCore import Qt, QTimer
from qgis.PyQt.QtGui import QPixmap
from qgis.PyQt.QtWidgets import (QDockWidget, QWidget, QVBoxLayout, QHBoxLayout,
                                 QLabel, QPushButton, QSlider, QComboBox, QCheckBox,
                                 QProgressBar, QGroupBox, QTabWidget, QScrollArea,
                                 QFrame)

from .i18n import (t, idioma, set_idioma, PISOS, PERIODOS, nombre_piso,
                   nombre_periodo, fmt_num)
from .capas import GestorCapas
from .datos import TareaDatos, hay_datos, ruta_gpkg
from .ficha import HerramientaFicha, DialogoFicha

PISO_INICIAL = 12   # Kimmeridgiense
INTERVALO_MS = 1600
VERSION = "0.1.1"
REPO = "https://github.com/fenollar/dinoatlas"


class PanelDinoAtlas(QDockWidget):
    def __init__(self, iface):
        super().__init__(iface.mainWindow())
        self.iface = iface
        self.setObjectName("DinoAtlasPanel")
        self.gestor = GestorCapas()
        self.tarea = None
        self.ficha = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._avanzar)
        self.herramienta = HerramientaFicha(iface.mapCanvas(), self.gestor)
        self.herramienta.encontrado.connect(self._abrir_ficha)
        self._montar()
        self.textos()
        if hay_datos():
            self._cargar_capas()
        else:
            self._activar(False)

    # -------------------------------------------------------------- interfaz
    def _montar(self):
        w = QWidget()
        lay = QVBoxLayout(w)

        fila = QHBoxLayout()
        self.lbl_idioma = QLabel()
        self.cmb_idioma = QComboBox()
        self.cmb_idioma.addItem("Español", "es")
        self.cmb_idioma.addItem("English", "en")
        self.cmb_idioma.setCurrentIndex(0 if idioma() == "es" else 1)
        self.cmb_idioma.currentIndexChanged.connect(self._cambiar_idioma)
        fila.addWidget(self.lbl_idioma)
        fila.addWidget(self.cmb_idioma)
        fila.addStretch()
        lay.addLayout(fila)

        self.btn_datos = QPushButton()
        self.btn_datos.clicked.connect(self._descargar)
        lay.addWidget(self.btn_datos)
        self.progreso = QProgressBar()
        self.progreso.hide()
        lay.addWidget(self.progreso)
        self.lbl_estado = QLabel()
        self.lbl_estado.setWordWrap(True)
        lay.addWidget(self.lbl_estado)

        self.grp_edad = QGroupBox()
        ge = QVBoxLayout(self.grp_edad)
        self.lbl_piso = QLabel()
        self.lbl_piso.setAlignment(Qt.AlignCenter)
        self.lbl_piso.setStyleSheet("font-size: 15px; font-weight: bold;")
        self.lbl_edad = QLabel()
        self.lbl_edad.setAlignment(Qt.AlignCenter)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, len(PISOS) - 1)
        self.slider.setInvertedAppearance(False)
        self.slider.setTickPosition(QSlider.TicksBelow)
        self.slider.setTickInterval(1)
        self.slider.setValue(PISO_INICIAL)
        self.slider.valueChanged.connect(self._cambiar_piso)
        ge.addWidget(self.lbl_piso)
        ge.addWidget(self.lbl_edad)
        ge.addWidget(self.slider)
        filap = QHBoxLayout()
        self.btn_periodos = []
        for inicio, _, _ in PERIODOS:
            b = QPushButton()
            b.clicked.connect(lambda _c, i=inicio: self.slider.setValue(i))
            filap.addWidget(b)
            self.btn_periodos.append(b)
        ge.addLayout(filap)
        self.btn_play = QPushButton()
        self.btn_play.setCheckable(True)
        self.btn_play.toggled.connect(self._reproducir)
        ge.addWidget(self.btn_play)
        lay.addWidget(self.grp_edad)

        self.grp_ver = QGroupBox()
        gv = QVBoxLayout(self.grp_ver)
        self.chk = {}
        for clave, por_defecto in (("fosiles", True), ("hex", False),
                                   ("nombres", True), ("actual", False)):
            c = QCheckBox()
            c.setChecked(por_defecto)
            c.toggled.connect(lambda si, k=clave: self.gestor.visible(k, si))
            gv.addWidget(c)
            self.chk[clave] = c
        lay.addWidget(self.grp_ver)

        self.lbl_info = QLabel()
        self.lbl_info.setWordWrap(True)
        lay.addWidget(self.lbl_info)
        lay.addStretch()
        self.lbl_breve = QLabel()
        self.lbl_breve.setWordWrap(True)
        self.lbl_breve.setStyleSheet("color: #666; font-size: 10px;")
        lay.addWidget(self.lbl_breve)

        # Pestañas: Mapa y Créditos
        self.tabs = QTabWidget()
        self.tabs.addTab(w, "")
        self.tabs.addTab(self._pestana_creditos(), "")
        self.setWidget(self.tabs)

    def _pestana_creditos(self):
        cont = QWidget()
        lay = QVBoxLayout(cont)
        lay.setContentsMargins(14, 16, 14, 16)
        logo = QLabel()
        pix = QPixmap(os.path.join(os.path.dirname(__file__), "icon.png"))
        if not pix.isNull():
            logo.setPixmap(pix.scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        logo.setAlignment(Qt.AlignCenter)
        lay.addWidget(logo)
        self.c_titulo = QLabel()
        self.c_titulo.setAlignment(Qt.AlignCenter)
        self.c_titulo.setTextFormat(Qt.RichText)
        lay.addWidget(self.c_titulo)
        caja = QFrame()
        caja.setObjectName("cajaAutores")
        caja.setStyleSheet("#cajaAutores { background: #eef6e8; border: 2px solid #6cc24a;"
                           " border-radius: 10px; }")
        cl = QVBoxLayout(caja)
        self.c_autores = QLabel()
        self.c_autores.setAlignment(Qt.AlignCenter)
        self.c_autores.setTextFormat(Qt.RichText)
        self.c_autores.setWordWrap(True)
        cl.addWidget(self.c_autores)
        lay.addWidget(caja)
        self.c_texto = QLabel()
        self.c_texto.setTextFormat(Qt.RichText)
        self.c_texto.setWordWrap(True)
        self.c_texto.setOpenExternalLinks(True)
        self.c_texto.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        lay.addWidget(self.c_texto)
        lay.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(cont)
        return scroll

    def _textos_creditos(self):
        self.c_titulo.setText(
            "<div style='font-size:24px; font-weight:bold; color:#173b2f;'>DinoAtlas</div>"
            f"<div style='font-size:12px; color:#555;'>{t('c_lema')}</div>"
            f"<div style='font-size:11px; color:#888;'>{t('c_version')} {VERSION}</div>")
        self.c_autores.setText(
            f"<div style='font-size:12px; color:#4e9a33; font-weight:bold;'>"
            f"{t('c_autores').upper()}</div>"
            "<div style='font-size:16px; font-weight:bold; color:#173b2f;'>"
            "Alejandro Fenollar Rueda</div>"
            "<div style='font-size:16px; font-weight:bold; color:#173b2f;'>"
            "Daniel Ibarra Marinas</div>")

        def fuente(nombre, url, texto):
            return (f"<p style='margin:6px 0;'><a href='{url}'><b>{nombre}</b></a><br>"
                    f"<span style='color:#444;'>{texto}</span></p>")
        self.c_texto.setText(
            f"<h3 style='color:#173b2f;'>🦕 {t('c_fuentes')}</h3>"
            + fuente("Paleobiology Database (PBDB)", "https://paleobiodb.org", t("c_pbdb"))
            + fuente("GPlates Web Service · EarthByte", "https://gwsdoc.gplates.org",
                     t("c_gplates"))
            + fuente("Wikipedia · Wikimedia Commons", "https://commons.wikimedia.org",
                     t("c_wiki"))
            + f"<p style='color:#8a5a00;'>⚠ {t('aviso_sesgo')}</p>"
            + f"<h3 style='color:#173b2f;'>📜 {t('c_licencia')}</h3><p>GNU GPL v2+</p>"
            + f"<h3 style='color:#173b2f;'>💻 {t('c_codigo')}</h3>"
            + f"<p><a href='{REPO}'>{REPO}</a></p>"
            + f"<p style='color:#777; font-size:10px;'>{t('c_nota')}</p>")

    def textos(self):
        self.setWindowTitle(t("titulo"))
        self.lbl_idioma.setText(t("idioma"))
        self.btn_datos.setText(t("descargar"))
        self.grp_edad.setTitle(t("edad"))
        self.grp_ver.setTitle(t("ver"))
        for b, (_, es, en) in zip(self.btn_periodos, PERIODOS):
            b.setText(es if idioma() == "es" else en)
        self.btn_play.setText(t("pausa") if self.btn_play.isChecked() else t("reproducir"))
        for clave, texto in (("fosiles", "ver_fosiles"), ("hex", "ver_hex"),
                             ("nombres", "ver_nombres"), ("actual", "ver_actual")):
            self.chk[clave].setText(t(texto))
        self.lbl_info.setText(t("info"))
        self.lbl_breve.setText(t("datos_breve"))
        self.tabs.setTabText(0, "🗺 " + t("tab_mapa"))
        self.tabs.setTabText(1, "⭐ " + t("tab_creditos"))
        self._textos_creditos()
        if not hay_datos():
            self.lbl_estado.setText(t("sin_datos"))
        self._rotulo()

    def _rotulo(self):
        i = self.slider.value()
        p = PISOS[i]
        self.lbl_piso.setText(f"{nombre_piso(i)} · {nombre_periodo(i)}")
        if idioma() == "es":
            self.lbl_edad.setText(f"hace {fmt_num(p[5])} – {fmt_num(p[6])} {t('ma')}")
        else:
            self.lbl_edad.setText(f"{fmt_num(p[5])} – {fmt_num(p[6])} {t('ma')}")

    def _activar(self, si):
        self.grp_edad.setEnabled(si)
        self.grp_ver.setEnabled(si)

    # -------------------------------------------------------------- acciones
    def _cambiar_idioma(self, _i):
        set_idioma(self.cmb_idioma.currentData())
        self.textos()
        self.gestor.idioma_cambiado()
        if self.ficha:
            self.ficha.close()
            self.ficha = None

    def _cambiar_piso(self, i):
        self._rotulo()
        if self.gestor.cargadas():
            self.gestor.filtrar(i)

    def _reproducir(self, si):
        self.btn_play.setText(t("pausa") if si else t("reproducir"))
        if si:
            self.timer.start(INTERVALO_MS)
        else:
            self.timer.stop()

    def _avanzar(self):
        i = self.slider.value() + 1
        if i >= len(PISOS):
            i = 0
        self.slider.setValue(i)

    def _cargar_capas(self):
        try:
            self.gestor.cargar(self.slider.value())
            for clave, c in self.chk.items():
                self.gestor.visible(clave, c.isChecked())
            self._activar(True)
            self.lbl_estado.setText("")
            self.iface.mapCanvas().setMapTool(self.herramienta)
            self.iface.mapCanvas().zoomToFullExtent()
        except Exception as e:
            self._activar(False)
            self.lbl_estado.setText(f"{t('datos_error')}: {e}")

    def activar_herramienta(self):
        if self.gestor.cargadas():
            self.iface.mapCanvas().setMapTool(self.herramienta)

    def _descargar(self):
        if self.tarea is not None:
            self.tarea.cancel()
            return
        self.gestor.quitar()
        self._activar(False)
        destino = ruta_gpkg() + ".nuevo.gpkg"
        if os.path.exists(destino):
            os.remove(destino)
        self.tarea = TareaDatos(destino)
        self.tarea.progressChanged.connect(lambda v: self.progreso.setValue(int(v)))
        self.tarea.mensaje.connect(self.lbl_estado.setText)
        self.tarea.taskCompleted.connect(self._fin_ok)
        self.tarea.taskTerminated.connect(self._fin_mal)
        self.progreso.setValue(0)
        self.progreso.show()
        self.lbl_estado.setText(t("descargando"))
        QgsApplication.taskManager().addTask(self.tarea)

    def _fin_ok(self):
        destino = self.tarea.destino
        self.tarea = None
        self.progreso.hide()
        try:
            os.replace(destino, ruta_gpkg())
        except OSError as e:
            self.lbl_estado.setText(f"{t('datos_error')}: {e}")
            return
        self._cargar_capas()
        self.lbl_estado.setText(t("datos_ok"))

    def _fin_mal(self):
        error = self.tarea.error if self.tarea else None
        self.tarea = None
        self.progreso.hide()
        self.lbl_estado.setText(f"{t('datos_error')}: {error}" if error else t("cancelado"))
        if hay_datos():
            self._cargar_capas()

    # -------------------------------------------------------------- ficha
    def _abrir_ficha(self, tipo, f):
        if self.ficha is None:
            self.ficha = DialogoFicha(self.iface.mainWindow())
        if tipo == "fosil":
            capa = self.gestor.capas["fosiles"]
            expr = (f"\"collection_no\" = {int(f['collection_no'])} AND "
                    f"\"piso_id\" = {int(f['piso_id'])}")
            n = sum(1 for _ in capa.dataProvider().getFeatures(
                QgsFeatureRequest().setFilterExpression(expr).setNoAttributes()
                .setFlags(QgsFeatureRequest.NoGeometry)))
            self.ficha.mostrar_fosil(f, n)
        else:
            self.ficha.mostrar_hex(f)

    def cerrar(self):
        self.timer.stop()
        if self.tarea is not None:
            self.tarea.cancel()
        if self.ficha:
            self.ficha.close()
        canvas = self.iface.mapCanvas()
        if canvas.mapTool() == self.herramienta:
            canvas.unsetMapTool(self.herramienta)
