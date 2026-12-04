# -*- coding: utf-8 -*-

import os

from qgis.PyQt import QtWidgets, uic

FORM_CLASS, _ = uic.loadUiType(os.path.join(os.path.dirname(__file__), 'infoWindow_dockwidget.ui'))


class infoWindow(QtWidgets.QDockWidget, FORM_CLASS):
    """ Main window of the plugin (dock widget) loaded from infoWindow_dockwidget.ui.
    The widgets are used by windowView and the signals are connected in windowControl. """

    def __init__(self, parent=None):
        """Constructor."""
        super(infoWindow, self).__init__(parent)
        # Set up the user interface from Designer.
        # After setupUI you can access any designer object by doing
        # self.<objectname>, and you can use autoconnect slots - see
        # http://qt-project.org/doc/qt-4.8/designer-using-a-ui-file.html
        # #widgets-and-dialogs-with-auto-connect
        self.setupUi(self)
