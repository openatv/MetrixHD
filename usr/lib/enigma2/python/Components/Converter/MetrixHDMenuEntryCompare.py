from Components.Converter.Converter import Converter
from Components.Element import cached
from Components.config import config

from Plugins.Extensions.MyMetrixLite.SkinConfig import initOtherConfig


class MetrixHDMenuEntryCompare(Converter, object):
	def __init__(self, type):
		Converter.__init__(self, type)
		self.entry_id = type
		if not hasattr(config.plugins, "MyMetrixLiteOther"):  # This is for other skins
			initOtherConfig()
		self.enabled = config.plugins.MyMetrixLiteOther.SkinDesignMenuScrollInfo.value

	def selChanged(self):
		self.downstream_elements.changed((self.CHANGED_ALL, 0))

	@cached
	def getBool(self):
		id = self.entry_id
		cur = self.source.current
		if cur and len(cur) > 2:
			EntryID = cur[2]
			return EntryID and id and id == EntryID
		return False

	boolean = property(getBool)

	def changed(self, what):
		if what[0] == self.CHANGED_DEFAULT:
			self.source.onSelectionChanged.append(self.selChanged)
		Converter.changed(self, what)

	@cached
	def getValue(self):
		if self.source and self.enabled:
			return self.source.count()
		return 0

	value = property(getValue)
