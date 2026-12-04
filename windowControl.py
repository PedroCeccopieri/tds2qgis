"""
Controller of the plugin (MVC pattern).

It connects the widgets of the window (windowView) to the datasets list (windowModel)
and contains the main workflow of the plugin:

    1. the user chooses a dataset (local NetCDF file or THREDDS/OPeNDAP url);
    2. the window limits (time, longitude, latitude, depth, variables) are read from the dataset;
    3. when "Plot" is clicked, only the selected subset is downloaded and saved as a temporary NetCDF file;
    4. the temporary file is loaded in QGIS as a Mesh Layer (MDAL provider) with the dataset style;
    5. if the date range has more than one time step, the QGIS Temporal Controller (the "clock")
       is configured to animate the layer like a video.
"""

from .infoWindow import infoWindow

from .windowModel import windowModel
from .windowView import windowView

from .addDialogView import addDialogView
from .removeDialogView import removeDialogView
from .saveDialogView import saveDialogView

from .utils import (openDataset, selectRange, toLongitude180, toDatetime, toQDateTime, newTempFile, removeFile, normPath,
                    canvasExtentWgs84, temporalController, showTemporalControllerPanel, animatedNavigationMode,
                    timeStepSeconds)

from qgis.utils import iface
from qgis.core import (Qgis, QgsMeshLayer, QgsProject, QgsLayerTreeLayer, QgsCsException, QgsDateTimeRange,
                       QgsInterval, QgsMeshDataProviderTemporalCapabilities)

import datetime
import numpy as np

# above this size (in MB) the user is asked before downloading the data
LARGE_DOWNLOAD_MB = 500

# custom property of the plugin layers with the path of their temp NetCDF file. It is saved with the
# layer (also in the project file), so the file is still known after the plugin is reloaded
TEMP_FILE_PROPERTY = 'tds2qgis/tempFile'

class windowControl():
    """ Controller of the plugin window: reacts to the user actions, asks the model for
        the datasets data and creates the mesh layers in the QGIS project. """

    def __init__(self):
        """ Create the window, the model, the view and the dialogs, and connect the
            buttons/widgets signals to the controller methods. """

        self.wnd = infoWindow()

        self.model = windowModel()
        self.view = windowView(self.wnd)

        self.addDlg = addDialogView()
        self.rmvDlg = removeDialogView()
        self.savDlg = saveDialogView()

        self.removedFiles = []       # temp files of the layers that are being removed
        self.clearingProject = False # True while the project is closed (all its layers are removed)

        # All triggers connections to their functions #

        self.wnd.OKButton.clicked.connect(self.run)
        self.wnd.jsonBrowseButton.clicked.connect(self.view.browseJson)
        self.wnd.jsonSelectButton.clicked.connect(self.selectJson)
        self.wnd.addDatasetButton.clicked.connect(self.addDataset)
        self.wnd.removeDatasetButton.clicked.connect(self.removeDataset)
        self.wnd.saveDatasetButton.clicked.connect(self.saveDatasets)
        self.wnd.tempBrowseButton.clicked.connect(self.view.browseTempDir)
        self.wnd.datasetsComboBox.currentIndexChanged.connect(self.setBoxesLimits)
        self.wnd.canvasLimitCheckBox.toggled.connect(self.toggleUseCheckBox)

        # delete the temp NetCDF file of a layer when the user removes the layer from the project
        project = QgsProject.instance()
        project.removeAll.connect(self.projectClearing)
        project.cleared.connect(self.projectCleared)
        project.layersWillBeRemoved.connect(self.findTempFiles)
        project.layersRemoved.connect(self.deleteTempFiles)

        self.enableBoxes([False,False,False,False])

    def addWindow(self):
        """ Add the plugin window as a dock widget in QGIS (first time the plugin button is clicked). """

        self.view.addWindow()

    def toggle(self):
        """ Show the window if it is hidden (also when closed by its "X" button), otherwise hide it. """

        if (self.view.isVisible()):
            self.view.hideWindow()
        else:
            self.view.showWindow()

    def unload(self):
        """ Disconnect the project signals and remove the window from QGIS (plugin unloaded/reloaded). """

        project = QgsProject.instance()
        project.removeAll.disconnect(self.projectClearing)
        project.cleared.disconnect(self.projectCleared)
        project.layersWillBeRemoved.disconnect(self.findTempFiles)
        project.layersRemoved.disconnect(self.deleteTempFiles)
        self.view.removeWindow()

    def pushMessage(self, text, level = Qgis.MessageLevel.Warning, duration = 10):
        """ Show a message to the user in the QGIS message bar and print it in the Python console. """

        print(text)
        iface.messageBar().pushMessage('TDS2QGIS', text, level = level, duration = duration)

    def addDataset(self):
        """ Open the "Add Dataset" dialog and add the new dataset (name, url, style) to the list. """

        res = self.addDlg.show()

        if (res is not None): # None: the dialog was cancelled

            if (res == 0): # 0: name or url empty
                self.addDlg.showError(1)
                return

            if (self.model.addDataset(res)):
                self.view.addNamesComboBox(self.model.getDatasetsNames())
            else: # there is already a dataset with that name
                self.addDlg.showError(2)

    def removeDataset(self):
        """ Remove the selected dataset from the list, after the user confirms it. """

        name = self.view.getCurrentDatasetName()

        if (name):

            res = self.rmvDlg.show(name)

            if (res):

                self.model.removeDataset(name)
                self.view.addNamesComboBox(self.model.getDatasetsNames())

    def saveDatasets(self):
        """ Save the datasets list to a JSON file chosen by the user
            (the same format read by the "Datasets configuration file"). """

        filename = self.savDlg.save(self.wnd)

        if filename:

            if not filename.lower().endswith(".json"):
                filename += ".json"

            self.model.saveDatasets(filename)

    def enableBoxes(self, boxes = [True,True,True,True]):
        """ Disable and reset the boxes marked as False in [dateTime, longitude, latitude, depth].
            The boxes marked as True are not changed. """

        if (not boxes[0]):
            self.view.setDateTimeEnabled(False)
            self.view.setDateTimeZero()
        if (not boxes[1]):
            self.view.setLongitudeEnabled(False)
            self.view.setLongitudeZero()
        if (not boxes[2]):
            self.view.setLatitudeEnabled(False)
            self.view.setLatitudeZero()
        if (not boxes[3]):
            self.view.setDepthEnabled(False)
            self.view.setDepthZero()

    def selectJson(self):
        """ Load the datasets list from the JSON file given in "Datasets configuration file" ("Load" button). """

        if not (self.model.openJson(self.view.getJsonUrl())):

            self.enableBoxes([False,False,False,False])
            self.pushMessage("Could not load the datasets configuration file. See the Python console for details.")

        # refilling the combo box selects the first dataset, which triggers setBoxesLimits
        self.view.addNamesComboBox(self.model.getDatasetsNames())

    def setBoxesLimits(self):
        """ Read the coordinates of the selected dataset and use them as limits of the window boxes
            (date range, longitude, latitude, depth) and to fill the variables list.
            Called every time the selected dataset changes. """

        name = self.view.getCurrentDatasetName()
        url = self.model.getDatasetUrl(name) if name else None

        if (url is None): # no dataset in the list (e.g. the last one was removed)
            self.enableBoxes([False,False,False,False])
            self.view.setVariablesClear()
            return

        dateTime, latitude, longitude, depth, dVars = self.model.getData(url)

        if (dateTime is None):
            self.pushMessage(f"Could not read the dataset '{name}'. See the Python console for details.")

        useCanvas = self.view.getCheckBoxState() # when using the canvas limits, the region boxes stay disabled

        if (dateTime is not None):

            minDate = toDatetime(dateTime.min())
            maxDate = toDatetime(dateTime.max())

            self.view.setDateTimeEnabled(True)
            self.view.setDateTimeLimits(minDate,maxDate)

        else:

            self.view.setDateTimeZero()
            self.view.setDateTimeEnabled(False)

        if (longitude is not None and not useCanvas):

            self.view.setLongitudeEnabled(True)
            self.view.setLongitudeLimits(float(np.nanmin(longitude)), float(np.nanmax(longitude)))

        else:

            self.view.setLongitudeZero()
            self.view.setLongitudeEnabled(False)

        if (latitude is not None and not useCanvas):

            self.view.setLatitudeEnabled(True)
            self.view.setLatitudeLimits(float(np.nanmin(latitude)), float(np.nanmax(latitude)))

        else:

            self.view.setLatitudeZero()
            self.view.setLatitudeEnabled(False)

        if (depth is not None and not useCanvas):

            self.view.setDepthEnabled(True)
            self.view.setDepthLimits(float(np.nanmin(depth)), float(np.nanmax(depth)))

        else:

            self.view.setDepthZero()
            self.view.setDepthEnabled(False)

        self.view.setVariablesClear()
        if not (dVars is None):

            self.view.setVariblesNames(dVars)

    def run(self):
        """ Main feature of the plugin ("Plot" button): read the selection made in the window,
            download that subset of the selected dataset and load it as a mesh layer. """

        name = self.view.getCurrentDatasetName()
        url = self.model.getDatasetUrl(name) if name else None

        if (url is None):
            self.pushMessage("No dataset selected.")
            return

        # --- read the user selection from the window ---

        style = self.model.getDatasetStyle(name)
        time = [self.view.getMinDateTime(), self.view.getMaxDateTime()]
        var = self.view.getVariables()
        var = [i.text() for i in var] if var != [] else None # no variable selected = all variables

        if (self.view.getCheckBoxState()): # To use the canvas lon/lat

            try:
                lon, lat = canvasExtentWgs84(iface.mapCanvas())
            except QgsCsException as e:
                self.pushMessage(f"Could not convert the canvas extent to longitude/latitude: {e}")
                return

            dep = None

        else:

            lon = [self.view.getMinLongitude(), self.view.getMaxLongitude()]
            lat = [self.view.getMinLatitude(), self.view.getMaxLatitude()]
            dep = [self.view.getMinDepth(), self.view.getMaxDepth()] if self.view.isDepthEnable() else None

        # --- download the subset and create the layer ---

        try:
            existDataset = self.createTempFile(name, url, [time,lon,lat,dep,var])
        except Exception as e:
            self.pushMessage(f"Error while getting data from dataset '{name}': {e}", Qgis.MessageLevel.Critical)
            return

        if (existDataset):
            temp, times = existDataset
            self.createMeshLayer(name, temp, times, style)

    def projectClearing(self):
        """ All the layers will be removed because the project is being closed (new/open project,
            exit QGIS). The temp files are kept: a saved project may still use them. """

        self.clearingProject = True

    def projectCleared(self):
        """ The project was closed: the next removed layers are removed by the user again. """

        self.clearingProject = False
        self.removedFiles = []

    def findTempFiles(self, layerIds):
        """ Before the layers are removed (while they still exist), find the temp files of the
            plugin layers that no other layer uses (e.g. a duplicated layer uses the same file). """

        self.removedFiles = []

        if self.clearingProject:
            return

        layers = QgsProject.instance().mapLayers()
        removed = set(layerIds)

        # files of the plugin layers that are being removed (other layers have no temp file property)
        paths = {layers[i].customProperty(TEMP_FILE_PROPERTY) for i in removed if i in layers}
        paths.discard(None)

        # sources of the layers that stay in the project (the source may have a prefix, e.g. 'NetCDF:"<path>"')
        used = [normPath(layer.source()) for i, layer in layers.items() if i not in removed]

        self.removedFiles = [p for p in paths if not any(normPath(p) in source for source in used)]

    def deleteTempFiles(self, layerIds):
        """ Delete the temp files found by findTempFiles, after their layers were removed
            (on Windows an open file can not be deleted). """

        if self.clearingProject:
            # the signals of a project close end here (projectCleared is not emitted by every QGIS action)
            self.clearingProject = False

        for path in self.removedFiles:
            removeFile(path)

        self.removedFiles = []

    def createTempFile(self, name, url, extent): # extent = [[minTime, maxTime],[minLon, maxLon], [minLat, maxLat], [minDep, maxDep], [dVars]]
        """ Get the data from a NetCDF/THREDDS, make a temporal/spatila subset and
        save it to a local file in the "Temp Directory".

        Only the selected subset is downloaded (xarray reads THREDDS/OPeNDAP data lazily),
        so the full dataset never needs to be transferred.
        Return (temp file path, list of the times of the data) or False if nothing was saved. """

        minTime, maxTime = extent[0]
        minLon, maxLon = extent[1]
        minLat, maxLat = extent[2]
        dep = extent[3]
        dVars = extent[4]

        print(f"Getting data from dataset '{name}'.")
        print(f'Requested time range: {minTime:%Y-%m-%d %H:%M:%S} to {maxTime:%Y-%m-%d %H:%M:%S}')

        with openDataset(url) as source:

            # --- temporal subset: all the time steps between the start and the end of the date range ---
            # with more than one time step the layer can be animated by the QGIS Temporal Controller

            ds = selectRange(source, 'time', minTime, maxTime)

            if (ds.sizes['time'] == 0):

                # no time step inside the range: use the time step nearest to the start
                dt = min(minTime, maxTime)
                ds = source.sel(time=[dt], method='nearest')

                dt_actual = toDatetime(ds['time'].values[0])
                tdelta = dt - dt_actual
                print(f'Nearest available time: {dt_actual:%Y-%m-%d %H:%M:%S}')
                print(f'Time difference: {str(abs(tdelta))}')

                if abs(tdelta.total_seconds()) > 86400: # warn if the nearest data is more than 1 day away

                    msg = (f"Dataset {name}: Nearest available time "
                           f"({dt_actual:%Y-%m-%d %H:%M:%S}) has a significative offset "
                           f"({str(abs(tdelta))}) from the requested time "
                           f"({dt:%Y-%m-%d %H:%M:%S}).")

                    self.pushMessage(msg, Qgis.MessageLevel.Warning, 20)

            times = [toDatetime(t) for t in ds['time'].values]
            print(f'Time steps selected: {len(times)}')

            # --- depth and variables subset ---

            if (dep is not None and 'depth' in ds.dims):
                ds = selectRange(ds, 'depth', dep[0], dep[1])

            if (dVars is not None):
                ds = ds[dVars]

            # --- spatial subset ---

            ds = toLongitude180(ds, minLon)
            ds = selectRange(ds, 'longitude', minLon, maxLon)
            ds = selectRange(ds, 'latitude', minLat, maxLat)

            if not (ds.sizes.get('latitude', 0) > 0 and ds.sizes.get('longitude', 0) > 0):
                self.pushMessage(f"Dataset '{name}' has no data in the selected region.")
                return False

            # many time steps can make a big download (and QGIS stays frozen while downloading)
            sizeMb = ds.nbytes / 1e6
            print(f'Size of the data: {sizeMb:.1f} MB')

            if (sizeMb > LARGE_DOWNLOAD_MB):

                # each time step in the date range is a full copy of the region: the date range is
                # usually what makes the download big (the whole range is selected by default)
                sizeStepMb = sizeMb / max(len(times), 1)

                question = (f"The selected data of '{name}' has {sizeMb:,.0f} MB because the date range "
                            f"is large: it has {len(times)} time steps "
                            f"(from {times[0]:%Y-%m-%d %H:%M} to {times[-1]:%Y-%m-%d %H:%M}), "
                            f"about {sizeStepMb:,.1f} MB each.\n\n"
                            "To download less data, choose a smaller date range "
                            "(or a smaller region, or fewer variables).\n\n"
                            "QGIS will not respond while the data is downloaded. Continue anyway?")

                if not self.view.askConfirmation("Large download", question):
                    return False

            ds.load() # the download from the server happens here

            # fix attributes so that MDAL can recognize u and v components
            for var in ds.data_vars:

                long_name = ds[var].attrs.get('long_name')

                if long_name is None:
                    continue

                ds[var].attrs['long_name'] = (long_name
                                                    .replace('zonal component', 'u component')
                                                    .replace('meridional component', 'v component'))

            # This avoids the following error when reading data from a THREDDS
            # server and writing to file:
            # AttributeError: NetCDF: String match to name in use
            _ = ds.attrs.pop('_NCProperties', None)

            # Write the time always as "seconds since 1970-01-01 00:00:00" instead of keeping the units of
            # the source file. MDAL ignores the hour of the reference date: with units like
            # "days since 1993-01-01 12:00:00" all the time steps were read 12 hours earlier, and the
            # layer did not match the frames of the animation (e.g. empty last frame).
            ds['time'].encoding = {'units': 'seconds since 1970-01-01 00:00:00', 'calendar': 'standard', 'dtype': 'float64'}

            tmp = newTempFile(self.view.tempDir)
            ds.to_netcdf(tmp) # xarray saves the time as "<units> since <date>", read by MDAL as the reference time

        return (tmp, times)

    def createMeshLayer(self, name, temp, times, style, group='datasets'):
        """ Load the temp NetCDF file as a mesh layer (MDAL provider), apply the dataset style
            and add it as the first layer of the "datasets" group in the layers panel.
            If the data has more than one time step, the layer is made temporal and the
            QGIS Temporal Controller is configured to animate it.

            A mesh layer is used instead of a raster because it supports non-orthogonal
            and non-structured grids, and vector variables (e.g. currents and wind). """

        if (len(times) > 1):
            base_name = f'{name} - {times[0]:%Y-%m-%d %H:%M:%S} to {times[-1]:%Y-%m-%d %H:%M:%S}'
        else:
            base_name = f'{name} - {times[0]:%Y-%m-%d %H:%M:%S}'

        # give a unique name if there is already a layer with the same name
        layer_names = {layer.name() for layer in QgsProject.instance().mapLayers().values()}
        layer_name, count = base_name, 2
        while layer_name in layer_names:
            layer_name = f'{base_name} ({count})'
            count += 1

        print(f"Creating layer '{layer_name}'.")

        layer = QgsMeshLayer(str(temp), layer_name, 'mdal')

        if not layer.isValid():
            self.pushMessage(f"Could not open the downloaded data of '{name}' as a mesh layer.", Qgis.MessageLevel.Critical)
            removeFile(temp)
            return

        if style: # .qml file with the colors/symbology of the dataset
            msg, ok = layer.loadNamedStyle(str(style))
            if not ok:
                self.pushMessage(f"Could not load the style '{style}': {msg}")

        # must be after loadNamedStyle: the style also has temporal settings, which would override these
        self.setupTemporalLayer(layer, len(times) > 1)

        root = QgsProject.instance().layerTreeRoot()

        if group is None:

            group_node = root

        else:

            group_node, group_new = ((root.addGroup(group), True) if root.findGroup(group) is None else (root.findGroup(group), False))

            # set as first in layer tree view if newly created group
            # https://www.lutraconsulting.co.uk/blog/2014/07/25/qgis-layer-tree-api-part-2/
            if group_new:
                group_clone = group_node.clone()
                root.insertChildNode(0, group_clone)
                root.removeChildNode(group_node)
                group_node = group_clone

        # remembered to delete the file when the layer is removed
        layer.setCustomProperty(TEMP_FILE_PROPERTY, str(temp))

        # add the layer without showing it
        QgsProject.instance().addMapLayer(layer, addToLegend=False)

        # https://docs.qgis.org/3.22/en/docs/pyqgis_developer_cookbook/loadlayer.html?highlight=insertchildnode#qgsproject-instance
        # group_node.addLayer(layer)   # add layer as last
        group_node.insertChildNode(0, QgsLayerTreeLayer(layer))   # add layer as first

        iface.layerTreeView().refreshLayerSymbology(layer.id())

        # Expand the layer item in the legend
        layer_node = root.findLayer(layer.id())
        layer_node.setExpanded(False)   # must be False and then True
        # layer_node.setExpanded(True)

        if (len(times) > 1):
            self.setupAnimation(times)

        return

    def setupTemporalLayer(self, layer, animated):
        """ Configure the temporal properties of a mesh layer.

            Animated layers follow the time of the map canvas: for each frame of the Temporal
            Controller, the layer shows the last time step before (or at) the frame time.
            Layers with a single time step are not temporal, so they are always shown. """

        props = layer.temporalProperties()

        if not animated:
            props.setIsActive(False)
            return

        # the style (.qml) may have the temporal settings of the file it was made with (e.g. disabled,
        # other reference time): restore the settings read from the data (reference time and time extent)
        props.setDefaultsFromDataProviderTemporalCapabilities(layer.dataProvider().temporalCapabilities())
        props.setMatchingMethod(QgsMeshDataProviderTemporalCapabilities.MatchingTemporalDatasetMethod.FindClosestDatasetBeforeStartRangeTime)
        props.setIsActive(True)

    def setupAnimation(self, times):
        """ The "clock": configure the QGIS Temporal Controller to animate the time steps of the
            new layer (one frame per time step) and show its panel, where the user can play/pause,
            change the speed, loop and export the animation as images. """

        controller = temporalController()

        if (controller is None):
            self.pushMessage("Could not access the Temporal Controller. Open it in View > Panels > Temporal Controller.")
            return

        step = timeStepSeconds(times)

        # each frame covers [frame time, frame time + step). The animation ends at the last time step,
        # so that there is no frame after it (it would be empty: outside the time extent of the layer)
        start = toQDateTime(times[0])
        end = toQDateTime(times[-1])

        controller.setNavigationMode(animatedNavigationMode())
        controller.setFrameDuration(QgsInterval(step))
        controller.setTemporalExtents(QgsDateTimeRange(start, end))

        # some QGIS versions do not create a frame starting at the end of the range, so the last time step
        # would have no frame (the last frame would start before it): in this case the range is extended by one step
        lastFrame = controller.dateTimeRangeForFrameNumber(controller.totalFrameCount() - 1)
        if (lastFrame.begin() < end):
            end = toQDateTime(times[-1] + datetime.timedelta(seconds=step))
            controller.setTemporalExtents(QgsDateTimeRange(start, end))

        controller.rewindToStart()

        showTemporalControllerPanel()

        self.pushMessage(f"{len(times)} time steps loaded. Use the Temporal Controller (clock) to play the animation.",
                         Qgis.MessageLevel.Info)

    def toggleUseCheckBox(self):
        """ "Use the canvas limits" checkbox: when checked, the region comes from the map canvas
            and the longitude/latitude/depth boxes are disabled; when unchecked, they are restored. """

        if (self.view.getCheckBoxState()):
            self.enableBoxes([True,False,False,False])
        else:
            self.setBoxesLimits()
