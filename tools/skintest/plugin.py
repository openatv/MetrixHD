# Opens the important screens one after the other.  run.sh starts Enigma2 and checks the log.
from os import _exit
from time import time
from traceback import print_exc

from enigma import eServiceReference, eTimer

from Plugins.Plugin import PluginDescriptor

DELAY = 300  # Time in milliseconds that a screen stays open.
LONG_TEXT = "\n".join(f"Line {x} of a long text to get a scrollbar." for x in range(60))


def getScreens(session):
	from RecordTimer import RecordTimerEntry
	from Screens.AudioSelection import AudioSelection
	from Screens.ChannelSelection import SimpleChannelSelection
	from Screens.ChoiceBox import ChoiceBox
	from Screens.EpgSelection import EPGSelection, EPGSelectionGrid, EPGSelectionMulti, EPGSelectionVertical
	from Screens.InfoBar import InfoBar
	from Screens.Information import InformationMemory, InformationNetwork, InformationReceiver
	from Screens.LocaleSelection import LocaleSelection
	from Screens.Menu import Menu, findMenu
	from Screens.MessageBox import MessageBox
	from Screens.MovieSelection import MovieSelection
	from Screens.NetworkSetup import NetworkOverview
	from Screens.PluginBrowser import PluginBrowser
	from Screens.QuickMenu import QuickMenu
	from Screens.Setup import Setup
	from Screens.SkinSelection import SkinSelection
	from Screens.TextBox import TextBox
	from Screens.Timers import RecordTimerEdit, RecordTimerOverview
	from Screens.VirtualKeyBoard import VirtualKeyBoard
	from Plugins.Extensions.MyMetrixLite.MainSettingsView import MainSettingsView
	from ServiceReference import ServiceReference

	service = eServiceReference("1:0:1:1:1:1:C00000:0:0:0:")
	serviceList = InfoBar.instance.servicelist
	bouquets = serviceList.getBouquetList()
	bouquet = serviceList.getRoot()
	begin = int(time()) + 3600
	timer = RecordTimerEntry(ServiceReference(service), begin, begin + 3600, "Test", "Test", None)
	return [
		("Main menu", Menu, (findMenu("mainmenu"),), {}),
		("Setup menu", Menu, (findMenu("setup"),), {}),
		("Setup", Setup, ("Usage",), {}),
		("Channel list", type(serviceList), (), {}),
		("Simple channel list", SimpleChannelSelection, ("Test",), {}),
		("Single EPG", EPGSelection, (service,), {}),
		("Multi EPG", EPGSelectionMulti, (None, bouquet, service, bouquets), {}),
		("Grid EPG", EPGSelectionGrid, (None, bouquet, service, bouquets), {}),
		("Graphic EPG", EPGSelectionGrid, (None, bouquet, service, bouquets, True), {}),
		("Vertical EPG", EPGSelectionVertical, (None, bouquet, service, bouquets), {}),
		("Movie list", MovieSelection, (), {}),
		("Timer list", RecordTimerOverview, (), {}),
		("Timer edit", RecordTimerEdit, (timer,), {}),
		("Plugin browser", PluginBrowser, (), {}),
		("Quick menu", QuickMenu, (), {}),
		("Question", MessageBox, ("Is this a test?", MessageBox.TYPE_YESNO), {}),
		("Error message", MessageBox, ("This is a test.", MessageBox.TYPE_ERROR), {}),
		("Choice box", ChoiceBox, (), {"text": "Test", "choiceList": [(f"Choice {x}", x) for x in range(30)]}),
		("Text box", TextBox, (LONG_TEXT,), {"skinName": "TextBox"}),
		("Virtual keyboard", VirtualKeyBoard, (), {"text": "Test"}),
		("Audio selection", AudioSelection, (InfoBar.instance,), {}),
		("Language", LocaleSelection, (), {}),
		("Skin selection", SkinSelection, (), {}),
		("Network", NetworkOverview, (), {}),
		("Receiver information", InformationReceiver, (), {}),
		("Memory information", InformationMemory, (), {}),
		("Network information", InformationNetwork, (), {}),
		("MyMetrixLite", MainSettingsView, (), {})
	]


class SkinTest:
	def __init__(self, session):
		self.session = session
		self.screens = None
		self.dialog = None
		self.count = 0
		self.timer = eTimer()
		self.timer.callback.append(self.run)
		self.timer.start(1000, True)

	def run(self):
		try:
			self.step()
		except Exception:
			print("[SkinTest] FAILED")
			print_exc()
			self.dialog = None
		self.timer.start(DELAY, True)

	def step(self):
		from Screens.InfoBar import InfoBar
		if self.dialog:
			dialog = self.dialog
			self.dialog = None
			if self.session.in_exec and self.session.current_dialog is not InfoBar.instance:
				if self.session.current_dialog is not dialog:
					self.dialog = dialog  # The screen has opened another screen, close that one first.
				self.session.close(self.session.current_dialog)
		elif InfoBar.instance and self.session.current_dialog is InfoBar.instance and self.session.in_exec:
			if self.screens is None:
				self.screens = getScreens(self.session)
			if self.screens:
				name, screen, args, kwargs = self.screens.pop(0)
				print(f"[SkinTest] OPEN {name}")
				self.dialog = self.session.open(screen, *args, **kwargs)
				self.count += 1
			else:
				print(f"[SkinTest] DONE {self.count}")
				_exit(0)


def sessionStart(session, **kwargs):
	session.skinTest = SkinTest(session)


def Plugins(**kwargs):
	return PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART, fnc=sessionStart)
