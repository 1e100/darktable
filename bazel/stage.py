"""Stage a relocatable darktable tree from Bazel's linked outputs and resources."""

import shutil
import sys
from pathlib import Path

output = Path(sys.argv[1])
for mapping in sys.argv[2:]:
    source, relative = mapping.split("=", 1)
    destination = output / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    shutil.copymode(source, destination)
