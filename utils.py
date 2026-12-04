"""
Helper functions of the plugin.

They do not belong to a specific MVC component and keep no state, so they can be
used by the model, the view and the controller:

    - datasets: open a NetCDF/THREDDS dataset and select ranges of its coordinates (xarray);
    - dates: convert between numpy, Python and Qt date/time types (always in UTC);
    - widgets: set the ranges of the spin boxes;
    - files: create/delete the temporary NetCDF files;
    - map: get the map canvas extent in longitude/latitude;
    - animation: access the QGIS Temporal Controller (the "clock" that animates temporal layers).
"""

from qgis.utils import iface
from qgis.core import Qgis, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject, QgsTemporalNavigationObject
from qgis.gui import QgsTemporalControllerWidget
from qgis.PyQt.QtCore import Qt, QDate, QTime, QDateTime
from qgis.PyQt.QtWidgets import QDockWidget

import numpy as np

import datetime
import math
import os
import tempfile
from pathlib import Path

import pandas as pd
import xarray as xr

# ------------------------------------------------------------------------------
# Datasets
# ------------------------------------------------------------------------------

# Alternative names commonly used for each coordinate in THREDDS/NetCDF datasets.
# The first name of each list is the one used by the rest of the plugin.
COORD_ALIASES = {
    'time': ['time', 't'],
    'latitude': ['latitude', 'lat'],
    'longitude': ['longitude', 'lon', 'long'],
    'depth': ['depth', 'lev', 'level', 'deptht'],
}

def findCoordName(ds, role):
    """ Return the name of the 1D coordinate of the dataset that plays the given role
        (time, latitude, longitude or depth), or None if it is not found. """

    candidates = [n for n in COORD_ALIASES[role] if n in ds.variables]
    # CF convention: the coordinate may be identified only by its standard_name
    candidates += [n for n, v in ds.variables.items() if v.attrs.get('standard_name') == role]

    for name in candidates:
        if ds[name].dims == (name,): # only dimension coordinates can be sliced with .sel()
            return name

    return None

def openDataset(url):
    """ Open a NetCDF/THREDDS dataset renaming its coordinates to
        time, latitude, longitude and depth when they use other names.
        The data is read lazily: nothing is downloaded until it is used. """

    ds = xr.open_dataset(url)

    renames = {}
    for role in COORD_ALIASES:
        name = findCoordName(ds, role)
        if name is not None and name != role and role not in ds.variables:
            renames[name] = role

    ds = ds.rename(renames) if renames else ds

    return toStandardCalendar(ds)

def toStandardCalendar(ds):
    """ Convert the time coordinate of datasets with a non-standard CF calendar (noleap, 360_day...,
        common in climate model outputs) to standard dates.

        xarray decodes these times as cftime objects, which can not be compared with
        datetime.datetime nor converted by pandas. Dates that do not exist in the standard
        calendar (e.g. 30 February in a 360_day calendar) raise a ValueError. """

    index = ds.indexes.get('time')

    if not isinstance(index, xr.CFTimeIndex):
        return ds

    try:
        times = index.to_datetimeindex(unsafe=True) # unsafe: no warning for the non-standard calendar
    except TypeError: # xarray versions without the "unsafe" argument
        times = index.to_datetimeindex()

    newTime = xr.DataArray(times, dims='time', attrs=ds['time'].attrs)

    return ds.assign_coords(time=newTime)

def selectRange(ds, coord, vmin, vmax):
    """ Slice a coordinate between vmin and vmax whatever its order
        (some datasets store latitude/depth in descending order). """

    lo, hi = min(vmin, vmax), max(vmin, vmax)
    values = ds[coord].values

    # xarray slices follow the order of the coordinate: a descending coordinate needs slice(max, min)
    if values.size > 1 and values[0] > values[-1]:
        return ds.sel({coord: slice(hi, lo)})

    return ds.sel({coord: slice(lo, hi)})

def toLongitude180(ds, minLon):
    """ If the dataset uses longitudes from 0 to 360 and the requested region has
        negative longitudes, convert the dataset longitudes to -180..180. """

    lon = ds['longitude']

    if minLon < 0 and float(lon.max()) > 180:

        newLon = ((lon + 180) % 360) - 180
        newLon.attrs = lon.attrs # keep units/standard_name so that MDAL recognizes it
        ds = ds.assign_coords(longitude=newLon).sortby('longitude')

    return ds

# ------------------------------------------------------------------------------
# Dates (all the dates of the plugin are naive datetime.datetime in UTC)
# ------------------------------------------------------------------------------

def toDatetime(dt):
    """ Convert a numpy.datetime64 to a (naive, UTC) datetime.datetime. """

    return pd.Timestamp(dt).to_pydatetime()

def toQDateTime(dt):
    """ Convert a (naive, UTC) datetime.datetime to a UTC QDateTime. """

    return QDateTime(QDate(dt.year, dt.month, dt.day), QTime(dt.hour, dt.minute, dt.second), Qt.TimeSpec.UTC)

def toPyDateTime(qdt):
    """ Convert a QDateTime to a naive datetime.datetime in UTC. """

    qdt = qdt.toUTC()
    d, t = qdt.date(), qdt.time()
    return datetime.datetime(d.year(), d.month(), d.day(), t.hour(), t.minute(), t.second())

# ------------------------------------------------------------------------------
# Widgets
# ------------------------------------------------------------------------------

def setBoxRange(minBox, maxBox, vmin, vmax):
    """ Set the range of a pair of spin boxes rounding the limits outwards,
        so that the first/last points of the grid are not lost by the rounding of the decimals. """

    factor = 10 ** minBox.decimals()
    lo = math.floor(vmin * factor) / factor
    hi = math.ceil(vmax * factor) / factor

    minBox.setRange(lo, hi)
    maxBox.setRange(lo, hi)

    minBox.setValue(lo)
    maxBox.setValue(hi)

# ------------------------------------------------------------------------------
# Files
# ------------------------------------------------------------------------------

def newTempFile(directory):
    """ Create a new empty NetCDF file with a unique name in the given directory and return its path. """

    fd, path = tempfile.mkstemp(prefix='tds2qgis_', suffix='.nc', dir=str(directory))
    os.close(fd)
    return Path(path)

def removeFile(path):
    """ Delete a file, only printing a message if it is not possible (e.g. still open by QGIS on Windows). """

    try:
        os.remove(path)
    except OSError as e:
        print(f"Could not delete the temp file '{path}': {e}")

def normPath(text):
    """ Normalize a path (or a layer source that contains a path) to compare it with other paths:
        same case on Windows and '/' as separator. """

    return os.path.normcase(str(text)).replace('\\', '/')

# ------------------------------------------------------------------------------
# Map
# ------------------------------------------------------------------------------

def canvasExtentWgs84(canvas):
    """ Return the extent of the map canvas as ([minLon, maxLon], [minLat, maxLat]) in WGS84,
        whatever the CRS of the project is. Raise QgsCsException if it can not be converted. """

    extent = canvas.extent()
    crsSrc = canvas.mapSettings().destinationCrs()
    crsDst = QgsCoordinateReferenceSystem('EPSG:4326')

    # the canvas extent is in the project CRS (e.g. meters in EPSG:3857), the datasets are in degrees
    if (crsSrc != crsDst):
        transform = QgsCoordinateTransform(crsSrc, crsDst, QgsProject.instance())
        extent = transform.transformBoundingBox(extent)

    lon = [max(extent.xMinimum(), -180.0), min(extent.xMaximum(), 180.0)]
    lat = [max(extent.yMinimum(), -90.0), min(extent.yMaximum(), 90.0)]

    return lon, lat

# ------------------------------------------------------------------------------
# Animation (QGIS Temporal Controller)
# ------------------------------------------------------------------------------

def temporalController():
    """ Return the Temporal Controller of QGIS (QgsTemporalNavigationObject), or None if it is not found.

        Depending on the QGIS version, the map canvas gives it only as its base class (without the
        animation methods): in this case it is taken from the Temporal Controller panel. """

    controller = iface.mapCanvas().temporalController()
    if isinstance(controller, QgsTemporalNavigationObject):
        return controller

    widget = iface.mainWindow().findChild(QgsTemporalControllerWidget)
    return widget.temporalController() if widget is not None else None

def showTemporalControllerPanel():
    """ Show the Temporal Controller panel (View > Panels > Temporal Controller) if it is hidden. """

    widget = iface.mainWindow().findChild(QgsTemporalControllerWidget)

    # the widget is inside a dock widget: that is what must be shown
    while widget is not None and not isinstance(widget, QDockWidget):
        widget = widget.parent()

    if widget is not None:
        widget.show()
        widget.raise_()

def animatedNavigationMode():
    """ Return the "Animated" navigation mode of the Temporal Controller
        (the enum moved to Qgis.TemporalNavigationMode in QGIS 3.36). """

    try:
        return Qgis.TemporalNavigationMode.Animated
    except AttributeError:
        return QgsTemporalNavigationObject.NavigationMode.Animated

def timeStepSeconds(times):
    """ Return the time step (in seconds) of a list of datetimes: the median of the differences,
        so that a few missing time steps do not change it. 1 hour if it can not be computed. """

    if len(times) < 2:
        return 3600.0

    diffs = [(b - a).total_seconds() for a, b in zip(times[:-1], times[1:])]
    step = float(np.median(diffs))

    return step if step > 0 else 3600.0
