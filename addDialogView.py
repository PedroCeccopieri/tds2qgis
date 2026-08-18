from .addDatasetDialog import addDatasetDialog

from PyQt5.QtWidgets import QFileDialog, QMessageBox

class addDialogView():

    def __init__(self):

        self.dlg = addDatasetDialog()

        self.dlg.datasetUrlBrowseButton.clicked.connect(self.browseDatasetUrl)
        self.dlg.datasetStyleBrowseButton.clicked.connect(self.browseDatasetStyle)

    def show(self):

        self.dlg.show()

        if (self.dlg.exec()):

            name, url, style = self.getDatasetName(), self.getDatasetUrl(), self.getDatasetStyle()
            self.clearLineEdits()

            if (name and url):

                return [name, url, style]

            else:

                return 0

        return None

    def showError(self, code):

        msgBox = QMessageBox()
        msgBox.setWindowTitle("Add Error")
        msgBox.setStandardButtons(QMessageBox.Ok)

        if (code == 1):
            msgBox.setText(f"name or url is empty")
        elif (code == 2):
            msgBox.setText(f"already exist a dataset with that name")

        msgBox.exec()

    def browseDatasetUrl(self):

        fileName = QFileDialog.getOpenFileName(self.dlg, "Open File", '', 'NetCDF (*.nc)')
        self.dlg.datasetUrlLineEdit.setText(fileName[0])
        print(fileName)

    def browseDatasetStyle(self):

        fileName = QFileDialog.getOpenFileName(self.dlg, "Open File", '', 'Qt Meta-object Language (*.qml)')
        self.dlg.datasetStyleLineEdit.setText(fileName[0])
        print(fileName)

    def getDatasetName(self):

        return self.dlg.datasetNameLineEdit.text()

    def getDatasetUrl(self):

        return self.dlg.datasetUrlLineEdit.text()

    def getDatasetStyle(self):

        return self.dlg.datasetStyleLineEdit.text()

    def clearLineEdits(self):

        self.dlg.datasetNameLineEdit.clear()
        self.dlg.datasetUrlLineEdit.clear()
        self.dlg.datasetStyleLineEdit.clear()