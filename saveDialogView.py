from qgis.PyQt.QtWidgets import QFileDialog

class saveDialogView():
    """ Dialog used by the "Save" button to choose where the datasets list (JSON) is saved. """

    def save(self, wnd):
        """ Return the chosen file name, or "" if cancelled. """

        filename, _ = QFileDialog.getSaveFileName(wnd, "Salvar arquivo JSON", "", "JSON (*.json)")

        return filename
