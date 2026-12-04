# -*- coding: utf-8 -*-

import os

from qgis.PyQt import QtWidgets, uic

FORM_CLASS, _ = uic.loadUiType(os.path.join(os.path.dirname(__file__), 'addDatasetDialog.ui'))


class addDatasetDialog(QtWidgets.QDialog, FORM_CLASS):
    """ Dialog with the fields of a new dataset (name, url, style), loaded from addDatasetDialog.ui.
    It is used by addDialogView. """

    def __init__(self, parent=None):
        """Constructor."""
        super(addDatasetDialog, self).__init__(parent)
        # Set up the user interface from Designer.
        # After setupUI you can access any designer object by doing
        # self.<objectname>, and you can use autoconnect slots - see
        # http://qt-project.org/doc/qt-4.8/designer-using-a-ui-file.html
        # #widgets-and-dialogs-with-auto-connect
        self.setupUi(self)
