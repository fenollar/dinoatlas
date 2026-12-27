# -*- coding: utf-8 -*-
"""Clase principal de DinoAtlas."""
import os

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction

from .panel import PanelDinoAtlas

MENU = "&DinoAtlas"


class DinoAtlas:
    def __init__(self, iface):
        self.iface = iface
        self.accion = None
        self.panel = None

    def initGui(self):
        icono = QIcon(os.path.join(os.path.dirname(__file__), "icon.png"))
        self.accion = QAction(icono, "DinoAtlas", self.iface.mainWindow())
        self.accion.setCheckable(True)
        self.accion.toggled.connect(self.mostrar)
        self.iface.addToolBarIcon(self.accion)
        self.iface.addPluginToMenu(MENU, self.accion)

    def mostrar(self, si):
        if si:
            if self.panel is None:
                self.panel = PanelDinoAtlas(self.iface)
                self.panel.visibilityChanged.connect(self._panel_visible)
                self.iface.addDockWidget(Qt.RightDockWidgetArea, self.panel)
            self.panel.show()
            self.panel.activar_herramienta()
        elif self.panel is not None:
            self.panel.hide()

    def _panel_visible(self, si):
        if self.accion.isChecked() != si:
            self.accion.blockSignals(True)
            self.accion.setChecked(si)
            self.accion.blockSignals(False)

    def unload(self):
        if self.panel is not None:
            self.panel.cerrar()
            self.iface.removeDockWidget(self.panel)
            self.panel.deleteLater()
            self.panel = None
        self.iface.removePluginMenu(MENU, self.accion)
        self.iface.removeToolBarIcon(self.accion)
