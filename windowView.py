"""
View of the plugin (MVC pattern).

It is the only component that touches the widgets of the plugin window (infoWindow):
it reads what the user selected (dataset, date range, region, depth, variables, temp
directory) and sets the ranges/values of the boxes. It does not read the datasets
and does not create layers: that is done by the model and the controller.
"""

from qgis.utils import iface
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QFileDialog, QMessageBox

from .utils import toQDateTime, toPyDateTime, setBoxRange

from pathlib import Path
import datetime
import tempfile

class windowView():
    """ Access to the widgets of the plugin window: reads the user selections and
        sets the boxes ranges/values. It does not know anything about the datasets. """

    def __init__(self, wnd):
        """ Keep the window (infoWindow) and set the default "Temp Directory" (system temp folder). """

        self.wnd = wnd
        self.tempDir = Path(tempfile.gettempdir())
        self.wnd.tempLineEdit.setText(str(self.tempDir))

        # the datasets times are in UTC: using local time would skip/shift times in daylight saving changes
        self.wnd.minDateTime.setTimeSpec(Qt.TimeSpec.UTC)
        self.wnd.maxDateTime.setTimeSpec(Qt.TimeSpec.UTC)

    def addWindow(self):
        """ Add the window to the left dock area of QGIS and show it. """

        iface.mainWindow().addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.wnd)
        self.wnd.show()

    def removeWindow(self):
        """ Remove the window from QGIS and delete it (plugin unloaded). """

        iface.removeDockWidget(self.wnd)
        self.wnd.deleteLater()

    def isVisible(self):
        """ Return True if the window is shown. """

        return self.wnd.isVisible()

    def showWindow(self):
        """ Show the window and bring it to the front (it may be a tab behind another panel). """

        self.wnd.show()
        self.wnd.raise_()

    def hideWindow(self):
        """ Hide the window. """

        self.wnd.hide()

    def askConfirmation(self, title, text):
        """ Show a Yes/No question to the user. Return True if "Yes" was clicked. """

        answer = QMessageBox.question(self.wnd, title, text,
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)

        return answer == QMessageBox.StandardButton.Yes

    def browseJson(self):
        """ Open a file dialog to choose the datasets configuration file (JSON). """

        fileName = QFileDialog.getOpenFileName(self.wnd, "Open File", '', 'JSON (*.json)')
        self.wnd.jsonLineEdit.setText(fileName[0])

    def browseTempDir(self):
        """ Open a dialog to choose the directory where the downloaded data (temp NetCDF files) is saved. """

        dirName = QFileDialog.getExistingDirectoryUrl(self.wnd, "Choose the directory")
        if not (dirName.isEmpty()):
            self.tempDir = Path(dirName.toLocalFile())
            self.wnd.tempLineEdit.setText(str(self.tempDir))

    def addNamesComboBox(self, names = None):
        """ Replace the items of the datasets combo box by the given names. """

        self.wnd.datasetsComboBox.clear()

        if (names):

            for name in names:
                self.wnd.datasetsComboBox.addItem(name)

    def isDepthEnable(self):
        """ Return True if the depth boxes are enabled (the selected dataset has depth). """

        return self.wnd.maxDepthBox.isEnabled()

    def getMaxDateTime(self):
        """ Return the end of the date range as a datetime.datetime in UTC. """

        return toPyDateTime(self.wnd.maxDateTime.dateTime())

    def getMinDateTime(self):
        """ Return the start of the date range as a datetime.datetime in UTC. """

        return toPyDateTime(self.wnd.minDateTime.dateTime())

    def getMaxLongitude(self):
        """ Return the maximum longitude of the region. """

        return self.wnd.maxLongitudeBox.value()

    def getMinLongitude(self):
        """ Return the minimum longitude of the region. """

        return self.wnd.minLongitudeBox.value()

    def getMaxLatitude(self):
        """ Return the maximum latitude of the region. """

        return self.wnd.maxLatitudeBox.value()

    def getMinLatitude(self):
        """ Return the minimum latitude of the region. """

        return self.wnd.minLatitudeBox.value()

    def getMaxDepth(self):
        """ Return the maximum depth. """

        return self.wnd.maxDepthBox.value()

    def getMinDepth(self):
        """ Return the minimum depth. """

        return self.wnd.minDepthBox.value()

    def getVariables(self):
        """ Return the selected items of the variables list. """

        return self.wnd.variableList.selectedItems()

    def getCheckBoxState(self):
        """ Return True if "Use the canvas limits" is checked. """

        return self.wnd.canvasLimitCheckBox.isChecked()

    def getCurrentDatasetName(self):
        """ Return the name of the selected dataset ("" if the list is empty). """

        return self.wnd.datasetsComboBox.currentText()

    def getJsonUrl(self):
        """ Return the path/url written in "Datasets configuration file". """

        return self.wnd.jsonLineEdit.text()

    def setDateTimeEnabled(self, val):
        """ Enable/disable the date range boxes. """

        self.wnd.minDateTime.setEnabled(val)
        self.wnd.maxDateTime.setEnabled(val)

    def setLatitudeEnabled(self, val):
        """ Enable/disable the latitude boxes. """

        self.wnd.minLatitudeBox.setEnabled(val)
        self.wnd.maxLatitudeBox.setEnabled(val)

    def setLongitudeEnabled(self, val):
        """ Enable/disable the longitude boxes. """

        self.wnd.minLongitudeBox.setEnabled(val)
        self.wnd.maxLongitudeBox.setEnabled(val)

    def setDepthEnabled(self, val):
        """ Enable/disable the depth boxes. """

        self.wnd.minDepthBox.setEnabled(val)
        self.wnd.maxDepthBox.setEnabled(val)

    def setDateTimeZero(self):
        """ Reset the date range boxes to a fixed date (used when there is no dataset). """

        zero = toQDateTime(datetime.datetime(2000, 1, 1))

        self.wnd.minDateTime.setDateTimeRange(zero, zero)
        self.wnd.maxDateTime.setDateTimeRange(zero, zero)

    def setLongitudeZero(self):
        """ Reset the longitude boxes to 0. """

        self.wnd.minLongitudeBox.setRange(0, 0)
        self.wnd.maxLongitudeBox.setRange(0, 0)

    def setLatitudeZero(self):
        """ Reset the latitude boxes to 0. """

        self.wnd.minLatitudeBox.setRange(0, 0)
        self.wnd.maxLatitudeBox.setRange(0, 0)

    def setDepthZero(self):
        """ Reset the depth boxes to 0. """

        self.wnd.minDepthBox.setRange(0, 0)
        self.wnd.maxDepthBox.setRange(0, 0)

    def setVariablesClear(self):
        """ Remove all items of the variables list. """

        self.wnd.variableList.clear()

    def setDateTimeLimits(self, minDate, maxDate): # minDate, maxDate: datetime.datetime in UTC
        """ Limit the date range boxes to the dataset times and select the whole range.
            Every time step in the range is downloaded (to be animated): big downloads are
            confirmed by the user before starting (see windowControl.createTempFile). """

        aa = toQDateTime(minDate)
        bb = toQDateTime(maxDate)

        self.wnd.minDateTime.setDateTimeRange(aa, bb)
        self.wnd.maxDateTime.setDateTimeRange(aa, bb)

        self.wnd.minDateTime.setDateTime(aa)
        self.wnd.maxDateTime.setDateTime(bb)

    def setLongitudeLimits(self, minLon, maxLon):
        """ Limit the longitude boxes to the dataset longitudes and select the whole range. """

        setBoxRange(self.wnd.minLongitudeBox, self.wnd.maxLongitudeBox, minLon, maxLon)

    def setLatitudeLimits(self, minLat, maxLat):
        """ Limit the latitude boxes to the dataset latitudes and select the whole range. """

        setBoxRange(self.wnd.minLatitudeBox, self.wnd.maxLatitudeBox, minLat, maxLat)

    def setDepthLimits(self, minDep, maxDep):
        """ Limit the depth boxes to the dataset depths and select the whole range. """

        setBoxRange(self.wnd.minDepthBox, self.wnd.maxDepthBox, minDep, maxDep)

    def setVariblesNames(self, varNames):
        """ Fill the variables list with the dataset variables names. """

        self.wnd.variableList.addItems(varNames)
