# Changelog

All notable changes to the TDS2QGIS plugin are documented in this file.

## [2.0] - 2026-12-04

### Added

- **Time animation (the "clock")**: all the time steps between the start and the end of the
  *Date Range* are downloaded, and the layer can be played like a video with the QGIS
  Temporal Controller. The plugin configures the controller automatically (one frame per time
  step, using the time step of the data) and opens its panel.
- Confirmation before downloads larger than 500 MB, explaining that the size comes from the
  date range (number of time steps and size of each one). The animation has exactly one frame
  per time step, with no empty frame at the end.
- **Add**, **Remove** and **Save** buttons to edit the datasets list in the plugin window and
  save it as a JSON configuration file.
- The plugin window is now a dock panel, and the toolbar button shows or hides it (and brings it
  to the front when it is a tab behind another panel).
- Support for datasets whose coordinates are named `lat`/`lon`/`lev`/`deptht` (or identified by
  the CF `standard_name`), and not only `latitude`/`longitude`/`depth`.
- Support for datasets with latitude or depth in descending order, and with longitude
  from 0 to 360.
- Error and warning messages are shown in the QGIS message bar, not only in the Python console.
- Temporary NetCDF files are deleted when their layer is removed from the project (but not
  while a duplicated layer still uses the file, and not when the project is closed, so a saved
  project can still open them).
- Support for datasets with non-standard CF calendars (`noleap`, `360_day`...), common in
  climate model outputs: their times are converted to standard dates.
- `LICENSE` file (GNU GPL v2), required by the QGIS plugins repository.
- Docstrings and comments in every class and function, and a new `utils.py` module with the
  helper functions shared by the model, the view and the controller.

### Changed

- **The minimum QGIS version is now 3.14** (the first version with the Temporal Controller).
- New plugin icon (a "tds" server rack over the sea), 64×64 instead of the default Plugin Builder icon.
- Layers with more than one time step are named with the time range
  (e.g. `dataset - 2020-01-01 00:00:00 to 2020-01-03 00:00:00`).
- The temporal settings saved in the dataset style (`.qml`) no longer disable the animation.
- The dates of the window are handled in UTC.
- The datasets coordinates are read only once per JSON file load (faster when changing the
  selected dataset of a remote THREDDS server).
- The Qt imports use `qgis.PyQt` and the Qt/QGIS enums use their full (scoped) names, preparing the plugin for QGIS 4 (Qt6).
- `pb_tool.cfg` lists all the plugin files.
- The `Makefile` was rewritten: it did not work (no tabs, dependencies on files that do not exist,
  wrong plugins folder). It now works on Linux, macOS and Windows (Git Bash) with the targets
  `deploy`, `derase`, `zip`, `package`, `clean` and `info`.

### Removed

- `resources.qrc` and the compiled `resources.py`: the toolbar icon is read directly from `icon.png`,
  so there is nothing to compile (no `pyrcc5`) before deploying or packaging the plugin.

### Fixed

- Time steps shifted when the source file uses a reference time that is not at 00:00
  (e.g. `days since 1993-01-01 12:00:00`): the temporary file now stores the time as
  `seconds since 1970-01-01 00:00:00`, which is read correctly by QGIS (MDAL).
- Error when the nearest available time was more than 1 day away from the requested time.
- Error when no variable of the dataset had a `long_name` attribute.
- Adding a dataset after removing another one could overwrite an existing dataset.
- Clicking **Cancel** in the remove confirmation still removed the dataset.
- *Use the canvas limits* used the map coordinates without converting them to longitude/latitude
  (wrong region when the project is not in EPSG:4326).
- Empty region ("There is no datasets on this range") for datasets with descending latitude.
- Error when clicking **Plot** with no dataset selected.
- A `null` or missing style in the JSON file was used as a file name.
- Invalid layers were added to the project without a message.
- The toolbar button needed two clicks to reopen the window after it was closed by its "X".
- Reloading the plugin left the old window in QGIS.
- Dates could be shifted around daylight saving time changes.
- The rounding of the region boxes could cut the first/last row or column of the grid.
- Error when saving data downloaded from a THREDDS server (`NetCDF: String match to name in use`).
- `datasets for tests/jsonCreate.py` created invalid paths on Linux and macOS.

## [1.0] - 2022-10-14

First release.

- Load a list of datasets (local NetCDF files or THREDDS/OPeNDAP urls) from a JSON configuration file.
- Select the time, region (or use the map canvas limits), depth and variables of a dataset.
- Download only the selected subset, save it as a local NetCDF file and load it in QGIS as a
  mesh layer, with the dataset style.
