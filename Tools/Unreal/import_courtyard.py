"""The old name of import_stage.py, which imports the courtyard when it is not told otherwise. import_loot.py uses its helpers."""

import sys

import unreal

sys.path.insert(0, unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Unreal")
sys.dont_write_bytecode = True

from import_stage import *
