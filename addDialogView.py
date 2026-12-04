from .addDatasetDialog import addDatasetDialog

from qgis.PyQt.QtWidgets import QFileDialog, QMessageBox

class addDialogView():
    """ Dialog used by the "Add" button to create a new dataset (name, url and style). """

    def __init__(self):
        """ Create the dialog and connect its browse buttons. """

        self.dlg = addDatasetDialog()

        self.dlg.datasetUrlBrowseButton.clicked.connect(self.browseDatasetUrl)
        self.dlg.datasetStyleBrowseButton.clicked.connect(self.browseDatasetStyle)

    def show(self):
        """ Show the dialog and wait for the user.
            Return [name, url, style] if Ok was clicked, 0 if the name or url is empty, None if cancelled. """

        if (self.dlg.exec()):

            name, url, style = self.getDatasetName(), self.getDatasetUrl(), self.getDatasetStyle()
            self.clearLineEdits()

            if (name and url):

                return [name, url, style]

            else:

                return 0

        return None

    def showError(self, code):
        """ Show an error message: 1 = name or url empty, 2 = name already used. """

        msgBox = QMessageBox()
        msgBox.setWindowTitle("Add Error")
        msgBox.setStandardButtons(QMessageBox.StandardButton.Ok)

        if (code == 1):
            msgBox.setText(f"name or url is empty")
        elif (code == 2):
            msgBox.setText(f"already exist a dataset with that name")

        msgBox.exec()

    def browseDatasetUrl(self):
        """ Choose a local NetCDF file as the dataset url. """

        fileName = QFileDialog.getOpenFileName(self.dlg, "Open File", '', 'NetCDF (*.nc)')
        if fileName[0]: # keep the current text if the dialog was cancelled
            self.dlg.datasetUrlLineEdit.setText(fileName[0])

    def browseDatasetStyle(self):
        """ Choose the .qml style file of the dataset. """

        fileName = QFileDialog.getOpenFileName(self.dlg, "Open File", '', 'Qt Meta-object Language (*.qml)')
        if fileName[0]: # keep the current text if the dialog was cancelled
            self.dlg.datasetStyleLineEdit.setText(fileName[0])

    def getDatasetName(self):
        """ Return the name typed in the dialog. """

        return self.dlg.datasetNameLineEdit.text()

    def getDatasetUrl(self):
        """ Return the url (or local path) typed in the dialog. """

        return self.dlg.datasetUrlLineEdit.text()

    def getDatasetStyle(self):
        """ Return the style path typed in the dialog. """

        return self.dlg.datasetStyleLineEdit.text()

    def clearLineEdits(self):
        """ Clear the dialog fields for the next use. """

        self.dlg.datasetNameLineEdit.clear()
        self.dlg.datasetUrlLineEdit.clear()
        self.dlg.datasetStyleLineEdit.clear()