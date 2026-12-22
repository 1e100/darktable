"""Expand the configuration templates consumed by the C and XSLT sources."""

import argparse
import re
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("template", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("assignments", nargs="*")
args = parser.parse_args()
values = dict(value.split("=", 1) for value in args.assignments)

def define(match):
    name, definition = match.groups()
    if values.get(name):
        return "#define " + name + (definition or "")
    return "/* #undef " + name + " */"

source = args.template.read_text()
source = re.sub(r"^#cmakedefine (\w+)(.*)$", define, source, flags=re.MULTILINE)
source = re.sub(r"@(\w+)@|\${(\w+)}",
                lambda match: values.get(match[1] or match[2], ""), source)
args.output.write_text(source)
