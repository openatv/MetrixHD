# by nikolasi for MetrixHD
#    <widget source="session.CurrentService" render="MetrixHDWeatherPixmap" position="156,50" size="50,50" alphatest="blend" zPosition="9">
#        <convert type="MetrixHDWeather">currentWeatherCode</convert>
#    </widget>
from os import listdir
from os.path import exists, join as pathjoin, isfile
from enigma import ePixmap, eTimer
from Components.config import config
from Components.Renderer.Renderer import Renderer
from Tools.LoadPixmap import LoadPixmap


class MetrixHDWeatherPixmap(Renderer):
	__module__ = __name__
	searchPaths = ('/usr/share/enigma2/MetrixHD/%s/', '/usr/share/enigma2/%s/', '/media/hdd/%s/', '/media/usb/%s/')

	def __init__(self):
		Renderer.__init__(self)
		self.path = 'animated_weather_icons'
		self.pixdelay = 100
		self.pixdelay_overwrite = False
		self.slideicon = None
		self.picsicon = []
		self.winddiricon = None
		self.iconpath = config.plugins.MetrixWeather.iconpath.value
		if not exists(self.iconpath) or config.plugins.MetrixWeather.icontype.value != "2":
			self.iconpath = None

	def applySkin(self, desktop, parent):
		attribs = []
		for (attrib, value,) in self.skinAttributes:
			if attrib == "path":
				self.path = value
			elif attrib == "pixdelay":
				self.pixdelay = int(value)
				self.pixdelay_overwrite = True
			else:
				attribs.append((attrib, value))

		self.skinAttributes = attribs
		return Renderer.applySkin(self, desktop, parent)

	GUI_WIDGET = ePixmap

	def postWidgetCreate(self, instance):
		self.timericon = eTimer()
		self.timericon.callback.append(self.timerEvent)

	def preWidgetRemove(self, instance):
		self.timericon.stop()
		self.timericon.callback.remove(self.timerEvent)

	def onShow(self):
		Renderer.onShow(self)
		if self.picsicon:
			self.timerEvent()

	def onHide(self):
		Renderer.onHide(self)
		self.timericon.stop()

	def changed(self, what):
		if self.instance:
			sname = ''
			if (what[0] != self.CHANGED_CLEAR):
				if config.plugins.MetrixWeather.icontype.value == "0":
					return
				sname = self.source.text
				if self.iconpath:
					imgpath = pathjoin(self.iconpath, f'{sname}.png')
					if not isfile(imgpath) and sname.endswith("n"):
						imgpath = pathjoin(self.iconpath, f'{sname[:-1]}.png')
					if isfile(imgpath):
						self.instance.setPixmap(LoadPixmap(imgpath))
					return
				for path in self.searchPaths:
					if exists((path % self.path)):
						self.runAnim(sname)
						break

	def runAnim(self, id):
		animokicon = False
		sname = id
		for path in self.searchPaths:

			if not exists(f'{path % self.path}{sname}') and sname.endswith("n"):
				sname = sname[:-1]

			if not exists(f'{path % self.path}{sname}') and exists(f'{path % self.path}NA'):
				sname = "NA"

			if exists(f'{path % self.path}{sname}'):
				pathanimicon = f'{path % self.path}{sname}/a'
				path2 = f'{path % self.path}{sname}'
				dir_work = listdir(path2)
				self.slideicon = len(dir_work)
				animokicon = True
				break
		if animokicon is True:
			self.picsicon = []
			for x in range(self.slideicon):
				self.picsicon.append(LoadPixmap(f"{pathanimicon}{str(x)}.png"))

			if not self.pixdelay_overwrite:
				self.pixdelay = int(config.plugins.MetrixWeather.animationspeed.value)
			self.timerEvent()

	def timerEvent(self):
		if self.slideicon == 0:
			self.slideicon = len(self.picsicon)
		self.timericon.stop()
		try:
			self.instance.setScale(1)
		except Exception:
			pass
		try:
			self.instance.setPixmap(self.picsicon[self.slideicon - 1])
		except Exception:
			pass
		self.slideicon = self.slideicon - 1
		if self.pixdelay and not self.suspended:  # Nobody sees the animation while the screen is hidden.
			self.timericon.start(self.pixdelay, True)
