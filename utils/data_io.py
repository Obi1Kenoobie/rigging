import getpass
import json
import os
import maya.cmds as cmds

# getuser() reads USER and falls back to USERNAME (always set on Windows), importing never fails
DEFAULT_PATH = 'C://Users//{}//Documents//maya'.format(getpass.getuser())


class Data(object):
    """Dictionary-like container storing its items as instance attributes (data.key or data['key']).

    Used to collect data for data_io exports, which write its __dict__.

    Args:
        init (dict | None): Initial items.
    """
    def __init__(self, init=None):
        if init is not None:
            self.__dict__.update(init)

    def __getitem__(self, key):
        """Returns the value of key."""
        return self.__dict__[key]

    def __setitem__(self, key, value):
        """Sets key to value."""
        self.__dict__[key] = value

    def __delitem__(self, key):
        """Deletes key."""
        del self.__dict__[key]

    def __contains__(self, key):
        """Returns True if key is stored."""
        return key in self.__dict__

    def __len__(self):
        """Returns the number of stored items."""
        return len(self.__dict__)

    def __repr__(self):
        """Returns the repr of the stored items dictionary."""
        return repr(self.__dict__)

    def clear(self):
        """Removes all items."""
        return self.__dict__.clear()

    def copy(self):
        """Returns a shallow copy of the items as a dict."""
        return self.__dict__.copy()

    def has_key(self, k):
        """Returns True if k is stored."""
        return k in self.__dict__

    def update(self, *args, **kwargs):
        """Updates the items like dict.update."""
        return self.__dict__.update(*args, **kwargs)

    def keys(self):
        """Returns the stored keys."""
        return self.__dict__.keys()

    def values(self):
        """Returns the stored values."""
        return self.__dict__.values()

    def items(self):
        """Returns the stored (key, value) pairs."""
        return self.__dict__.items()

    def pop(self, *args):
        """Removes a key and returns its value, like dict.pop."""
        return self.__dict__.pop(*args)

    def __iter__(self):
        """Iterates over the stored keys."""
        return iter(self.__dict__)

    def __unicode__(self):
        """Returns the repr of the stored items dictionary as a string."""
        return str(repr(self.__dict__))


def data_io(data=None, mode='export', file_name=None, asset_name=None, file_path=None, file_type=None, force_export=False):
    """Exports data to, or imports data from, a json file.

    Without file_path the folder is DEFAULT_PATH/MayaIO/<SkinIO | CtrlIO | MiscIO>/<asset_name>,
    created on export and erroring on import if missing.

    Args:
        data (dict | Data | None): Data to export, unused on import.
        mode (str): 'export' or 'import'.
        file_name (str | None): File name without extension, defaults to 'tmp'.
        asset_name (str | None): Asset folder name for the default path, defaults to 'Default'.
        file_path (str | None): Folder to use instead of the default path.
        file_type (str | None): 'skinCluster' (SkinIO) or 'controlShape' (CtrlIO) to pick the default folder,
            anything else uses MiscIO.
        force_export (bool): If True overwrites an existing file without asking for confirmation.

    Returns:
        dict | str | None: Imported data on import. On export a success message with the file path, or None
            if overwriting was declined.
    """
    if mode == 'export':
        if isinstance(data, Data):
            data = data.__dict__
        elif not isinstance(data, dict):
            cmds.error('Data must be either a dictionary or a Data() object')

    path = file_path
    if not path:
        root_name = 'MayaIO'
        root_path = DEFAULT_PATH + "\\" + root_name
        if not os.path.exists(root_path):
            if mode == 'export':
                os.mkdir(root_path)
            else:
                cmds.error('Root directory not found!')

        folder_name = 'MiscIO'
        if file_type == 'skinCluster':
            folder_name = 'SkinIO'
        elif file_type == 'controlShape':
            folder_name = 'CtrlIO'

        if not asset_name:
            asset_name = 'Default'

        path = root_path + "\\" + folder_name + "\\" + asset_name
        if not os.path.exists(path):
            if mode == 'export':
                os.mkdir(path)
            else:
                return cmds.error('directory not found!')

    if not file_name:
        file_name = 'tmp'

    if not os.path.exists(path):
        os.makedirs(path)

    full_path = '{}\\{}.json'.format(path, file_name)

    if mode == 'export':
        if os.path.exists(full_path) and force_export is False:
            status = cmds.confirmDialog(title='Confirm', message='Override exsisting file?', button=['Yes', 'No'],
                                        defaultButton='Yes', cancelButton='No', dismissString='No')
            if not status == 'Yes':
                return None
        with open(full_path, "w") as write_file:
            json.dump(data, write_file, indent=4, sort_keys=True)

        return 'Data exported successfully! path: {}'.format(full_path)

    elif mode == 'import':
        with open(full_path, "r") as read_file:
            data = json.load(read_file)
            return data

