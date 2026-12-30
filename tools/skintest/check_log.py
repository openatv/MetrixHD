#!/usr/bin/env python3
# Checks the Enigma2 log of the skin test.
# Usage: check_log.py <log file> <HD|FHD|WQHD>
from os import environ
from re import compile
from sys import argv, exit

HEIGHTS = {"HD": 720, "FHD": 1080, "WQHD": 1440}
ERRORS = compile(r"^[\d:.]+ pixmap missing|\[Skin\] (Error|RESTORE_SKIN: (Failed|Error))|\[SkinTest\] FAILED|Traceback \(most recent call last\)|^\w*(Error|Exception): ")
TIME = compile(r"^[\d:.]+ ")
IGNORE = compile(r"skin_display\.xml")  # The container has no display skin.


def main():
	name = argv[2]
	with open(argv[1], errors="replace") as fd:
		lines = fd.read().splitlines()
	errors = []
	screen = "Start"
	for line in lines:
		if "[SkinTest] OPEN " in line:
			screen = line.split("[SkinTest] OPEN ", 1)[1]
		if ERRORS.search(line) and not IGNORE.search(line):
			error = f"{screen}: {TIME.sub('', line).strip()}"
			if error not in errors:
				errors.append(error)
	if not any("RESTORE_SKIN: Done!" in x for x in lines):
		errors.append("The skin was not created.")
	if not any(f"x{HEIGHTS[name]} and color depth" in x for x in lines):
		errors.append(f"The skin was not loaded with the height {HEIGHTS[name]}.")
	done = [x for x in lines if "[SkinTest] DONE " in x]
	if not done:
		errors.append(f"Enigma2 stopped before the end of the test, last screen '{screen}'.")
	for error in errors:
		print(f"::error title=Skin {name}::{error}" if environ.get("GITHUB_ACTIONS") else f"ERROR {error}")
	print(f"{name}: {done[0].rsplit(' ', 1)[1] if done else 'Not all'} screens opened, {len(errors)} errors.")
	return 1 if errors else 0


exit(main())
