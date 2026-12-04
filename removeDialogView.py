from qgis.PyQt.QtWidgets import QMessageBox

class removeDialogView():
    """ Confirmation dialog used by the "Remove" button. """

    def show(self, name):
        """ Ask the user to confirm the removal. Return True only if "Ok" was clicked. """

        msgBox = QMessageBox()
        msgBox.setWindowTitle("Remove Dataset")
        msgBox.setText(f"Remove dataset {name}?")
        msgBox.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)

        # exec() returns the clicked button: Cancel is a non zero value, so it can not be used as a boolean
        return msgBox.exec() == QMessageBox.StandardButton.Ok
