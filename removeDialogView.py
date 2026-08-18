from PyQt5.QtWidgets import QMessageBox

class removeDialogView():

    def show(self, name):

        msgBox = QMessageBox()
        msgBox.setWindowTitle("Remove Dataset")
        msgBox.setText(f"Remove dataset {name}?")
        msgBox.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)

        return msgBox.exec()
