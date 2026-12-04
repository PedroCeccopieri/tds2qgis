# TDS2QGIS

QGIS plugin to retrieve data from a THREDDS server (or local NetCDF files) and load it as a Mesh Layer, with time animation.

This plugin allows the user to retrieve data from a [THREDDS](https://github.com/Unidata/tds) (Thematic Real-time Environmental Distributed Data Services) server. This type of server is the standard to host environmental forecast and hindcast data, like wind, wave and ocean currents. There were already some previous methods to load this type of data (NetCDF) in QGIS using WMS (Web Map Service), but they didn't allow the user the flexibility of easily selecting the desired time, changing the color scale range, etc.

With this plugin the user can select and load a subset of a dataset hosted in a THREDDS server, avoiding downloading the full dataset. Only the desired data is downloaded and stored locally as a NetCDF file. The file is then loaded on QGIS using the Mesh Layer format. Mesh Layer is used in favor of Raster for its capability of displaying vector variables (e.g.: currents and wind), and of displaying non-orthogonal and non-structured grids. Note that the subset made by the plugin only supports regular grids, with one-dimensional latitude and longitude (see [Known limitations](#known-limitations)).

When the selected date range has more than one time step, the layer can be played like a video with the QGIS Temporal Controller (the clock icon).

See [CHANGELOG.md](CHANGELOG.md) for the changes of each version.

## Features

- Datasets list loaded from a JSON configuration file, and edited in the plugin window (**Add**, **Remove**, **Save**).
- Subset by date range, region (typed or taken from the map canvas), depth and variables: only that subset is downloaded.
- Each dataset can have a style (`.qml`) applied to its layers, so the colors are the same every time.
- Time animation: the QGIS Temporal Controller is configured automatically, with one frame per time step.
- Works with local NetCDF files and THREDDS/OPeNDAP urls, with coordinates named `latitude`/`lat`, `longitude`/`lon`, `depth`/`lev`/`deptht` (or identified by the CF `standard_name`), in ascending or descending order, and longitudes from -180 to 180 or from 0 to 360.
- Datasets with non-standard CF calendars (`noleap`, `360_day`...), common in climate model outputs, are converted to standard dates.

## Requirements

- QGIS **3.14** or newer.
- The Python packages [xarray](https://pypi.org/project/xarray/), [netCDF4](https://pypi.org/project/netCDF4/) and [h5netcdf](https://pypi.org/project/h5netcdf/), installed in the Python used by QGIS.

On Windows, they can be installed from the **OSGeo4W Shell** (installed with QGIS):

```
python -m pip install xarray netCDF4 h5netcdf
```

## Installation

### From a ZIP file (recommended)

1. Download the plugin as a ZIP file:
   - the `tds2qgis.zip` attached to a [release](https://github.com/PedroCeccopieri/tds2qgis/releases), if available; or
   - the current code, in the GitHub page: **Code > Download ZIP** (`tds2qgis-main.zip`).
2. In QGIS, open *Plugins > Manage and Install Plugins > Install from ZIP*, choose the ZIP file and click **Install Plugin**.
3. Install the [required Python packages](#requirements), if they are not installed yet.

> **Note:** do not use the *Source code (zip)* that GitHub creates automatically for each release or tag.
> Its folder is named with the version (e.g. `tds2qgis-2.0`), and QGIS can not load a plugin whose folder
> name has a dot. The **Code > Download ZIP** file works because its folder is named `tds2qgis-main`.
>
> A plugin installed from `tds2qgis-main.zip` is saved in a folder named `tds2qgis-main`: remove it before
> installing the plugin in another way, so that QGIS does not have it twice.

### Manually

1. Copy the plugin folder to the QGIS plugins folder, with the name `tds2qgis`:
   - Windows: `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins`
   - Linux: `~/.local/share/QGIS/QGIS3/profiles/default/python/plugins`
   - macOS: `~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins`
2. Restart QGIS and enable **TDS2QGIS** in *Plugins > Manage and Install Plugins*.

### With make (for development)

From the repository folder, `make deploy` copies the plugin to the QGIS plugins folder of the system
(Linux, macOS or Windows) and `make derase` removes it. It needs GNU make, git and Python 3; on Windows,
run it from **Git Bash** (installed with Git for Windows), after installing make
(e.g. `winget install ezwinports.make`).

- `make info` shows the folders used.
- Another QGIS profile: `make deploy QGIS_PROFILE=<profile name>`.
- Another plugins folder: `make deploy QGIS_PROFILES_DIR=<folder of the QGIS profiles>`.

The plugin can also be deployed with [pb_tool](https://github.com/jonah-sullivan/plugin_build_tool): install it with `pip install pb_tool` and run `pb_tool deploy` from the repository folder.

### Creating the release ZIP

From the repository folder, any of these commands creates `tds2qgis.zip`, with the folder named `tds2qgis`,
ready to be attached to the GitHub release (or uploaded to the [QGIS plugins repository](https://plugins.qgis.org)):

- `make package VERSION=v2.0`: from the git tag `v2.0` (only committed files);
- `make zip`: from the current files, with only the plugin files (no test datasets);
- without make: `git archive --prefix=tds2qgis/ -o tds2qgis.zip v2.0`.

`make clean` removes the created zip file.

## Usage

Click the plugin button in the toolbar to show or hide the plugin window.

### 1. Datasets list

The datasets are listed in a JSON file. Each dataset has a unique `name`, an `url` (THREDDS/OPeNDAP url or local NetCDF file) and an optional `style` (`.qml` file):

```json
[
    {
        "name": "sea level",
        "url": "https://my-thredds-server/thredds/dodsC/path/to/dataset",
        "style": "C:\\styles\\sea_level_anomaly.qml"
    },
    {
        "name": "local file",
        "url": "C:\\data\\netcdf_file_example.nc",
        "style": ""
    }
]
```

- Choose the file in **Datasets configuration file (JSON)** and click **Load**.
- **Add** creates a new dataset, **Remove** removes the selected one and **Save** saves the list to a JSON file.

### 2. Subset

When a dataset is selected, the window boxes are filled with the limits of the dataset:

- **Date Range**: the start and end dates (UTC). By default the whole range of the dataset is selected.
- **Region**: longitude and latitude limits. Check **Use the canvas limits** to use the area shown in the map.
- **Depth**: only enabled when the dataset has a depth coordinate.
- **Variables**: select the variables to download. If none is selected, all variables are downloaded.
- **Temp Directory**: folder where the downloaded data is saved (the system temporary folder by default).

### 3. Plot

Click **Plot** to download the subset and load it as a mesh layer in the `datasets` group of the layers panel.

- If no time step exists inside the date range, the time step nearest to the start date is used (with a warning if it is more than 1 day away).
- Every time step in the date range is downloaded. If the download is larger than 500 MB, the plugin asks for confirmation and shows how many time steps make it big. Choose a smaller date range (or region, or fewer variables) to download less data.

#### Temporary files

Each layer reads its data from a NetCDF file (`tds2qgis_*.nc`) saved in the **Temp Directory**.

- The file is deleted when its layer is removed from the layers panel (unless another layer, e.g. a duplicated layer, still uses it).
- The files are **not** deleted when the project is closed or QGIS exits, so that a saved project can open them again. They stay in the Temp Directory until they are deleted by hand or by the system.
- To save a project with plugin layers, choose a permanent folder as **Temp Directory** before clicking **Plot**: the system temporary folder (the default) may be cleaned by the system, and the layers of the project would then be unavailable.

### 4. Animation

When the layer has more than one time step, the plugin configures the QGIS **Temporal Controller** and opens its panel (*View > Panels > Temporal Controller*). In the panel:

- click **▶** to play the animation, and use the other buttons to pause, go back or forward one frame, and loop;
- change the speed in the settings of the panel (frames per second);
- use the export button of the panel to save the frames as images, which can be joined into a video with a tool like [FFmpeg](https://ffmpeg.org/).

## Test datasets

The folder `datasets for tests` has two NetCDF files and a style to test the plugin:

1. Run `datasets for tests/jsonCreate.py` to create `datasets.json` (in the folder where it is run), pointing to the test files.
2. In the plugin window, choose this JSON file and click **Load**.
3. Select the date range, region, depth and variables, and click **Plot**.

## Project structure

The plugin follows the MVC (Model-View-Controller) pattern:

| File | Role |
|---|---|
| `tds2qgis.py` | Entry point: toolbar button and menu entry. |
| `windowControl.py` | Controller: reacts to the window actions, downloads the subset, creates the layers and configures the animation. |
| `windowModel.py` | Model: the datasets list (JSON) and the coordinates of each dataset. |
| `windowView.py` | View: reads and sets the widgets of the plugin window. |
| `utils.py` | Helper functions: datasets (xarray), dates, files, map extent and Temporal Controller. |
| `infoWindow.py`, `infoWindow_dockwidget.ui` | Plugin window (dock panel). |
| `addDatasetDialog.py`, `addDatasetDialog.ui`, `addDialogView.py` | "Add Dataset" dialog. |
| `removeDialogView.py`, `saveDialogView.py` | "Remove" confirmation and "Save" file dialogs. |

## Known limitations

### Datasets

- Only **regular grids** are supported: latitude and longitude must be one-dimensional coordinates (dimensions of the data). Curvilinear grids (2D latitude/longitude, e.g. many ocean models) and unstructured grids (e.g. finite element models) can not be subset by the plugin, even though QGIS Mesh Layers can display them.
- The dataset must have `time`, `latitude` and `longitude` coordinates. Datasets without a time dimension are not supported.
- Regions that cross the antimeridian (longitude 180°) are not supported: the region is always taken from the minimum to the maximum longitude.
- In non-standard calendars, dates that do not exist in the standard calendar (e.g. 30 February in a `360_day` calendar) can not be read, and the dataset shows the message "Could not read the dataset".
- Only the `time` coordinate is saved with the units read by QGIS (`seconds since 1970-01-01`). Other date variables of the dataset (e.g. `time_bnds`) keep their original units.
- The coordinates of each dataset are read only once per JSON file load. If a remote dataset receives new time steps while QGIS is open, click **Load** again to see them.

### Download

- QGIS does not respond while the data is downloaded: big date ranges from remote servers can take a while, and the download can not be cancelled.
- The 500 MB limit is fixed in the code (`LARGE_DOWNLOAD_MB` in `windowControl.py`) and is an estimate of the uncompressed size of the data.
- With **Use the canvas limits** checked, all the depth levels are downloaded (the depth boxes are disabled).

### Animation

- The animation step is the median interval between the time steps of the layer. With irregular time steps, a frame may repeat the previous time step (e.g. missing days) or skip a time step (intervals shorter than the step).
- The Temporal Controller is shared by all the layers of the project: each new layer with more than one time step replaces the animation range and step with its own. Layers plotted before it are only shown in the frames inside their own time range.

### Temporary files

- The temporary files are kept after the project is closed or QGIS exits (see [Temporary files](#temporary-files)), so the Temp Directory may need to be cleaned by hand.
- The **Temp Directory** is not remembered: it goes back to the system temporary folder every time QGIS is opened.
- On Windows, a temporary file may not be deleted if QGIS still has it open; it stays in the **Temp Directory**.
- Removing a plugin layer from a reopened project also deletes its file, which may still be used by other saved copies of the project.

## Authors

Pedro Ceccopieri, Marcelo Andrioni and Thiago Pires de Paula.

## License

This program is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation; either version 2 of the License, or (at your option) any later version. See [LICENSE](LICENSE).
