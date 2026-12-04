"""
Model of the plugin (MVC pattern).

It keeps the list of datasets (name, url, style) shown in the window, reads/writes it
from/to the JSON configuration file, and reads the coordinates of the datasets
(local NetCDF files or THREDDS/OPeNDAP urls).
"""

from .utils import openDataset

import pandas as pd

class windowModel():
    """ Datasets list of the plugin. Each dataset has a unique name, an url (local NetCDF file
        or THREDDS/OPeNDAP url) and an optional style (.qml file) applied to its layers. """

    COLUMNS = ['name', 'url', 'style']

    def __init__(self):
        """ Start with an empty datasets list and an empty cache. """

        self.datasets = pd.DataFrame(columns=self.COLUMNS)
        self.dataCache = {} # url -> result of getData, avoids reopening remote datasets

    def getDatasets(self):
        """ Return the datasets list as a pandas.DataFrame with the columns name, url and style. """
        return self.datasets

    def saveDatasets(self, filename):
        """ Save the datasets list to a JSON file, in the format read by openJson. """

        self.datasets.to_json(filename, orient="records")

    def addDataset(self, row):
        """ Add a dataset given as [name, url, style].
            Return 1 if it was added or 0 if there is already a dataset with that name. """

        name, _, _ = row

        if (name in self.datasets["name"].values):
            return 0

        newRow = pd.DataFrame([row], columns=self.COLUMNS)
        self.datasets = newRow if self.datasets.empty else pd.concat([self.datasets, newRow], ignore_index=True)
        return 1

    def removeDataset(self, name):
        """ Remove the dataset with the given name from the list. """

        # reset_index keeps the indexes sequential (0, 1, 2...) after a removal
        self.datasets = self.datasets[self.datasets["name"] != name].reset_index(drop=True)

    def openJson(self, url):
        """ Try to access the URL given in "Dataset Configuration File"
            and gets the (name, url, style) for each dataset from the json file. """

        self.dataCache.clear()

        try:

            datasets = pd.read_json(url) # return a pandas.Dataframe

        except Exception as e:

            print(f"Error while loading the json file: {e}")
            self.datasets = pd.DataFrame(columns=self.COLUMNS)
            return False

        if datasets.empty:
            self.datasets = pd.DataFrame(columns=self.COLUMNS)
            return True

        if not {'name', 'url'}.issubset(datasets.columns):
            print("Error while loading the json file: every dataset must have a 'name' and an 'url'")
            self.datasets = pd.DataFrame(columns=self.COLUMNS)
            return False

        if 'style' not in datasets.columns:
            datasets['style'] = ''

        # a null style in the json becomes NaN, which would be used as a file name
        datasets['style'] = datasets['style'].fillna('').astype(str)

        self.datasets = datasets[self.COLUMNS].reset_index(drop=True)
        return True

    def getDatasetsNames(self):
        """ Return a list with all datasets names. """
        return list(self.datasets['name'])

    def getDatasetRow(self, name):
        """ Return the row of a specified dataset, or None if it does not exist. """
        rows = self.datasets[self.datasets["name"] == name]
        return None if rows.empty else rows.iloc[0]

    def getDatasetUrl(self, name):
        """ Get the url from a specified dataset, or None if it does not exist. """
        row = self.getDatasetRow(name)
        return None if row is None else row["url"]

    def getDatasetStyle(self, name):
        """ Get the style from a specified dataset, or None if it does not exist or has no style. """
        row = self.getDatasetRow(name)
        return (row["style"] or None) if row is not None else None

    def getData(self, url):
        """ Access the dataset in the URL and extract its coordinates and variables names.
            Return (time, latitude, longitude, depth, variables), or None for all of them if the
            dataset can not be read. Only the coordinates are downloaded, not the variables data. """

        if url in self.dataCache:
            return self.dataCache[url]

        try:

            with openDataset(url) as ds:

                missing = [c for c in ('time', 'latitude', 'longitude') if c not in ds.variables]
                if missing:
                    raise KeyError(f"coordinates not found: {', '.join(missing)}")

                time = ds['time'].values
                latitude = ds['latitude'].values
                longitude = ds['longitude'].values
                dVars = list(ds.data_vars)
                depth = ds['depth'].values if 'depth' in ds.variables else None

        except Exception as e:

            print(f"Error while loading dataset url '{url}': {e}")
            return (None,)*5

        result = (time, latitude, longitude, depth, dVars)
        self.dataCache[url] = result
        return result
