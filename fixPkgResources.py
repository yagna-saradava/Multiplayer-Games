try:
    import pkg_resources
except ImportError:
    import os, types, importlib, sys
    m = types.ModuleType('pkg_resources')
    def resource_filename(package_name, resource_name):
        pkg = importlib.import_module(package_name)
        return os.path.join(os.path.dirname(pkg.__file__), resource_name)
    m.resource_filename = resource_filename
    sys.modules['pkg_resources'] = m