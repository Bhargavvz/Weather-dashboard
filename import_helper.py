"""
import_helper.py — Helper for importing modules with numeric names
===================================================================
Python module names can't start with numbers, so we can't do:
    import 01_ingest
Instead, we use importlib to import them dynamically.
"""

import importlib
import importlib.util
import os
import sys

# Add the project directory to the Python path
project_dir = os.path.dirname(os.path.abspath(__file__))
if project_dir not in sys.path:
    sys.path.insert(0, project_dir)


def import_step(module_name):
    """
    Import a module by name, supporting names that start with numbers.

    ARGS:
        module_name (str): The module name (e.g., "01_ingest")

    RETURNS:
        module: The imported module
    """
    # importlib.import_module can handle any valid module name
    # even if it starts with a number.
    spec = importlib.util.spec_from_file_location(
        module_name,
        os.path.join(project_dir, f"{module_name}.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
