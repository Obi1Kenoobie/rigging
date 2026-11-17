"""Reloads the rigging package code without restarting Maya.

Modules are reloaded after the rigging modules they import, so names imported with
'from rigging.x import y' pick up the new code.

Example:
    from rigging.utils import reload
    reload.reload_package()
"""
import ast
import importlib
import logging
import sys


logger = logging.getLogger(__name__)


def _rigging_imports(module, loaded):
    """ Returns the loaded package modules imported by a module (function level imports included). """
    path = getattr(module, '__file__', None)
    if not path or not path.endswith('.py'):
        return set()
    with open(path, encoding='utf-8') as module_file:
        tree = ast.parse(module_file.read(), path)
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            imports.add(node.module)
            # 'from package import module' imports a submodule
            imports.update('{}.{}'.format(node.module, alias.name) for alias in node.names)
    return {name for name in imports if name in loaded and name != module.__name__}


def reload_order(package='rigging'):
    """ Returns the loaded modules of a package, each listed after the package modules it imports. """
    loaded = {name: module for name, module in sys.modules.items()
              if module is not None and (name == package or name.startswith(package + '.'))}
    order = []
    visited = set()

    def visit(name):
        """Appends name to order after visiting the package modules it imports (depth first)."""
        if name in visited:
            return
        # marked before its imports, so import cycles stop here
        visited.add(name)
        for dependency in sorted(_rigging_imports(loaded[name], loaded)):
            visit(dependency)
        order.append(name)

    for name in sorted(loaded):
        visit(name)
    return order


def reload_package(package='rigging', exclude=()):
    """ Reloads every loaded module of a package in dependency order.

    Args:
        package (str): Package name.
        exclude (list[str]): Modules (or packages) left out, eg. a UI running the reload.

    Returns:
        list[str]: Reloaded module names.
    """
    reloaded = []
    for name in reload_order(package):
        if any(name == skip or name.startswith(skip + '.') for skip in exclude):
            continue
        try:
            importlib.reload(sys.modules[name])
        except Exception as error:
            raise RuntimeError('Reloading {} failed: {}'.format(name, error)) from error
        reloaded.append(name)
    logger.info('Reloaded %d %s modules.', len(reloaded), package)
    return reloaded
