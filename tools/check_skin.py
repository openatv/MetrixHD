#!/usr/bin/env python3
"""Static checks for the MetrixHD skin.

Usage: python3 tools/check_skin.py [--enigma2 PATH] [--skindefault PATH]

--enigma2 is a checkout of openatv/enigma2, needed to check converters and
renderers. --skindefault is a checkout of openatv/oe-alliance-e2-skindefault,
also needed to check images.
"""

from argparse import ArgumentParser
from os import environ
from pathlib import Path
from re import compile as re_compile
from sys import exit as sys_exit
from xml.parsers.expat import ExpatError, ParserCreate

ROOT = Path(__file__).resolve().parent.parent
SHARE = ROOT / "usr/share/enigma2"
SKIN = SHARE / "MetrixHD"
SKINFILES = SKIN / "skinfiles"
PYTHON = ROOT / "usr/lib/enigma2/python"
METRIXLITE = PYTHON / "Plugins/Extensions/MyMetrixLite/ActivateSkinSettings.py"
RESOLUTIONS = ("HD", "FHD", "WQHD")
VARIANT = re_compile(r"#_(?:FHD|WQHD)screen$")
PYTHON_PANEL = re_compile(r'<!?-{0,2}panel name="([^"{}\']+)" ?/')
IMAGE_ATTRIBUTES = ("pixmap", "pixmaps", "backgroundPixmap", "selectionPixmap", "seek_pointer", "pointer")
IMAGE_TYPES = (".png", ".svg", ".jpg", ".gif", ".webp")
PLUGIN_COMPONENTS = ("E2MDB", "EMC", "MSNWeather")  # Converters and renderers that are installed by plugins.


class Element:
	def __init__(self, tag, attributes, path, line, parent):
		self.tag = tag
		self.attributes = attributes
		self.path = path
		self.line = line
		self.parent = parent


class Checker:
	def __init__(self, enigma2, skinDefault):
		self.enigma2 = enigma2
		self.skinDefault = skinDefault
		self.errors = 0

	def error(self, path, line, message):
		self.errors += 1
		name = path.relative_to(ROOT)
		print(f"{name}:{line}: {message}")
		if environ.get("GITHUB_ACTIONS"):
			print(f"::error file={name},line={line}::{message}")

	def parse(self, path):
		elements = []
		stack = []

		def start(tag, attributes):
			element = Element(tag, attributes, path, parser.CurrentLineNumber, stack[-1] if stack else None)
			elements.append(element)
			stack.append(element)

		parser = ParserCreate()
		parser.StartElementHandler = start
		parser.EndElementHandler = lambda tag: stack.pop()
		try:
			parser.Parse(path.read_bytes(), True)
		except ExpatError as err:
			self.error(path, err.lineno, f"Invalid XML: {err}")
		return elements

	def loadSkin(self):
		# Read the files like enigma2 does. For the resolution screens all three files are read.
		elements = self.parse(SKINFILES / "skin_base.xml")
		for include in [x for x in elements if x.tag == "include"]:
			path = SKINFILES / include.attributes["filename"].rsplit("/", 1)[-1]
			paths = [SKINFILES / f"skin_resolution_{x}.xml" for x in RESOLUTIONS] if path.name == "skin_resolution_HD.xml" else [path]
			for path in paths:
				if path.is_file():
					elements += self.parse(path)
				else:
					self.error(include.path, include.line, f"Included file '{path.name}' is missing")
		return elements

	def checkScreens(self, elements):
		screens = {}
		resolutions = {x: {} for x in RESOLUTIONS}
		for element in elements:
			if element.tag == "screen" and "name" in element.attributes:
				name = element.attributes["name"]
				stem = element.path.stem
				if stem.startswith("skin_resolution_"):
					resolutions[stem.rsplit("_", 1)[-1]][name] = element
					if stem != "skin_resolution_HD":
						continue
				if name in screens:
					first = screens[name]
					self.error(element.path, element.line, f"Screen '{name}' is already defined in {first.path.name}:{first.line}")
				screens[name] = element
		allNames = set().union(*resolutions.values())
		for resolution, names in resolutions.items():
			for name in sorted(allNames - set(names)):
				self.error(SKINFILES / f"skin_resolution_{resolution}.xml", 1, f"Screen '{name}' is missing, it exists for another resolution")
		return {VARIANT.sub("", x) for x in screens} | allNames

	def checkPanels(self, elements, screens):
		for element in elements:
			name = element.attributes.get("name")
			if element.tag == "panel" and name and name not in screens:
				self.error(element.path, element.line, f"Panel '{name}' is not defined")
		for number, line in enumerate(METRIXLITE.read_text(encoding="utf-8").splitlines(), 1):
			if not line.lstrip().startswith("#"):
				for name in PYTHON_PANEL.findall(line):
					if name not in screens:
						self.error(METRIXLITE, number, f"Panel '{name}' is not defined")

	def checkComponents(self, elements):
		def names(kind):
			return {x.stem for base in (PYTHON, self.enigma2 / "lib/python") for x in (base / "Components" / kind).glob("*.py")}

		converters = names("Converter")
		renderers = names("Renderer")
		for element in elements:
			converter = element.attributes.get("type") if element.tag == "convert" else None
			if converter and converter not in converters and not converter.startswith(PLUGIN_COMPONENTS):
				self.error(element.path, element.line, f"Converter '{converter}' does not exist")
			renderer = element.attributes.get("render") if element.tag == "widget" else None
			if renderer and renderer not in renderers and not renderer.startswith(PLUGIN_COMPONENTS):
				self.error(element.path, element.line, f"Renderer '{renderer}' does not exist")

	def checkColors(self, elements):
		colors = {x.attributes.get("name") for x in elements if x.tag == "color" and x.parent.tag == "colors"}
		for element in elements:
			for attribute, value in element.attributes.items():
				if attribute.lower().endswith("color") and not value.isdigit():  # Some EMC attributes are only switches.
					for color in [x.strip() for x in value.split(",")]:  # Gradients are "color,color,direction,alpha".
						if color in ("horizontal", "vertical"):
							break
						if color and not color.startswith(("#", "+")) and color not in colors:  # "+" is a value of a list template.
							self.error(element.path, element.line, f"Color '{color}' ({attribute}) is not defined")

	def checkFonts(self, elements):
		fonts = {x.attributes.get("name") for x in elements if x.tag in ("font", "alias") and x.parent.tag == "fonts"}
		for element in elements:
			if element.tag not in ("font", "alias"):
				for attribute, value in element.attributes.items():
					if attribute.lower().endswith("font") and ";" in value and value.split(";")[0] not in fonts:
						self.error(element.path, element.line, f"Font '{value.split(';')[0]}' ({attribute}) is not defined")

	def checkImages(self, elements):
		for element in elements:
			for attribute in IMAGE_ATTRIBUTES:
				for image in element.attributes.get(attribute, "").split(","):
					image = image.strip().split(":")[0]
					if image.endswith(IMAGE_TYPES) and not self.imageExists(image):
						self.error(element.path, element.line, f"Image '{image}' ({attribute}) does not exist")

	def imageExists(self, image):
		if image.startswith("/"):
			prefix = "/usr/share/enigma2/MetrixHD/"
			return not image.startswith(prefix) or (SKIN / image[len(prefix):]).is_file()  # Files of other packages are unknown here.
		if image.startswith("~/"):  # Relative to the plugin.
			return True
		return any((x / image).is_file() for x in (SKIN, SHARE, self.enigma2 / "data", self.skinDefault))


def main():
	parser = ArgumentParser(description="Static checks for the MetrixHD skin.")
	parser.add_argument("--enigma2", type=Path, help="path of an enigma2 checkout")
	parser.add_argument("--skindefault", type=Path, help="path of an oe-alliance-e2-skindefault checkout")
	arguments = parser.parse_args()
	for path in (arguments.enigma2, arguments.skindefault):
		if path and not path.is_dir():
			parser.error(f"'{path}' is not a directory")
	checker = Checker(arguments.enigma2, arguments.skindefault)
	elements = checker.loadSkin()
	loaded = {x.path for x in elements}
	for path in sorted(SKIN.rglob("*.xml")):  # Files that are not included must be valid, too.
		if path not in loaded:
			checker.parse(path)
	if not checker.errors:  # Broken files would only cause misleading errors here.
		checker.checkPanels(elements, checker.checkScreens(elements))
		checker.checkColors(elements)
		checker.checkFonts(elements)
		if arguments.enigma2:
			checker.checkComponents(elements)
		else:
			print("Converters and renderers are not checked without --enigma2.")
		if arguments.enigma2 and arguments.skindefault:
			checker.checkImages(elements)
		else:
			print("Images are not checked without --enigma2 and --skindefault.")
	print(f"{len(elements)} elements in {len(loaded)} files checked, {checker.errors} error(s).")
	return 1 if checker.errors else 0


if __name__ == "__main__":
	sys_exit(main())
