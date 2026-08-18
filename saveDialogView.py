from PyQt5.QtWidgets import QFileDialog

class saveDialogView():

    def save(self, wnd):

        filename, _ = QFileDialog.getSaveFileName(wnd, "Salvar arquivo JSON", "", "JSON (*.json)")

        return filename
