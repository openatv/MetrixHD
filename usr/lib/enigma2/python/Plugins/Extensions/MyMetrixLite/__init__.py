# -*- coding: UTF-8 -*-
#######################################################################
#
#    MyMetrixLite by arn354 & svox
#    based on
#    MyMetrix
#    Coded by iMaxxx (c) 2013
#
#
#  This plugin is licensed under the Creative Commons
#  Attribution-NonCommercial-ShareAlike 3.0 Unported License.
#  To view a copy of this license, visit http://creativecommons.org/licenses/by-nc-sa/3.0/
#  or send a letter to Creative Commons, 559 Nathan Abbott Way, Stanford, California 94305, USA.
#
#  This plugin is NOT free software. It is open source, you are allowed to
#  modify it (if you keep the license), but it may not be commercially
#  distributed other than under the conditions noted above.
#
#
#######################################################################

from gettext import bindtextdomain, dgettext, gettext

from Components.Language import language
from Tools.Directories import SCOPE_PLUGINS, resolveFilename
#############################################################

PLUGIN_PATH = resolveFilename(SCOPE_PLUGINS, "Extensions/MyMetrixLite")

#############################################################

# Gettext

PluginLanguageDomain = "MyMetrixLite"


def localeInit():
	bindtextdomain(PluginLanguageDomain, PLUGIN_PATH + "/locale")


def _(txt):
	ret = dgettext(PluginLanguageDomain, txt)
	return ret if ret else gettext(txt)


localeInit()
language.addCallback(localeInit)

#############################################################


def translateSkinString(text):
	return _(text)


#######################################################################


def getTunerPositionList():
	tunerPositionList = [
		("286,666", "286,693", "1", "0,0"),
		("306,666", "306,693", "2", "1,1"),
		("326,666", "326,693", "4", "2,2"),
		("346,666", "346,693", "8", "3,3"),
		("366,666", "366,693", "16", "4,4"),
		("386,666", "386,693", "32", "5,5")
	]

	return tunerPositionList

#######################################################################


def appendSkinFile(appendFileName, skinPartSearchAndReplace):
	"""
	Read a skin file, apply all replacements and return the result as one string.

	appendFileName:
		XML skin part to read.

	skinPartSearchAndReplace:
		List of [search, replace] pairs. They are applied in order.
	"""
	with open(appendFileName) as fd:
		skin = fd.read()
	for search, replace in skinPartSearchAndReplace:
		skin = skin.replace(search, replace)
	return skin
