##
## Picon renderer by Gruffy .. some speedups by Ghost
## XPicon mod by iMaxxx
##
from os.path import exists, getmtime, getsize
from tempfile import NamedTemporaryFile
from PIL import Image, ImageEnhance, ImageFile

from enigma import ePixmap, eServiceReference, getDesktop, iServiceInformation

from Components.config import config
from Components.Renderer.Picon import getPiconName
from Components.Renderer.Renderer import Renderer
from Plugins.Extensions.MyMetrixLite.SkinConfig import initOtherConfig
from Tools.Directories import SCOPE_CURRENT_SKIN, SCOPE_SKIN_IMAGE, resolveFilename
from Tools.LoadPixmap import LoadPixmap


class MetrixHDXPicon(Renderer):

	def __init__(self):
		Renderer.__init__(self)
		self.path = "picon"
		self.defaultPicon = ""
		self.pngname = ""
		if not hasattr(config.plugins, "MyMetrixLiteOther"):  # This is for other skins
			initOtherConfig()

	def applySkin(self, desktop, parent):
		attribs = []
		for (attrib, value) in self.skinAttributes:
			if attrib == "path":
				self.path = value
			else:
				attribs.append((attrib, value))
		self.skinAttributes = attribs
		return Renderer.applySkin(self, desktop, parent)

	GUI_WIDGET = ePixmap

	def getDABImage(self, serviceRef):
		from NavigationInstance import instance  # Navigation is initialized after the renderer is imported.
		ref = eServiceReference(serviceRef or "")
		if ref.type != eServiceReference.idServiceDAB or instance is None:
			return ""
		playingRef = instance.getCurrentlyPlayingServiceReference()
		if not playingRef or playingRef.toString().split(":", 10)[:10] != ref.toString().split(":", 10)[:10]:
			return ""
		service = instance.getCurrentService()
		info = service and service.info()
		image = info and info.getInfoString(iServiceInformation.sTagImage) or ""
		return image if image and exists(image) else ""

	def changed(self, what):
		if self.instance:
			pngname = ""
			if what[0] != self.CHANGED_CLEAR:
				self.instance.show()
				sname = self.source.text
				pngname = self.getDABImage(sname) or getPiconName(sname)
				if not pngname:			# no picon for service found
					if not self.defaultPicon:
						tmp = resolveFilename(SCOPE_CURRENT_SKIN, "picon_default.png")
						self.defaultPicon = tmp if exists(tmp) else resolveFilename(SCOPE_SKIN_IMAGE, "skin_default/picon_default.png")
					pngname = self.defaultPicon
				pngkey = (pngname, getmtime(pngname), getsize(pngname)) if pngname and exists(pngname) else pngname
				if self.pngname != pngkey:
					pixmap = None
					if config.plugins.MyMetrixLiteOther.piconresize_experimental.value:
						try:
							ImageFile.LOAD_TRUNCATED_IMAGES = True
							im = Image.open(pngname).convert("RGBA")
						except Exception:
							print(f"[MetrixHDXPicon] cant load image: {pngname}")
							tmp = resolveFilename(SCOPE_CURRENT_SKIN, "picon_default.png")
							pngname = tmp if exists(tmp) else resolveFilename(SCOPE_SKIN_IMAGE, "skin_default/picon_default.png")
							im = Image.open(pngname).convert("RGBA")
						imw, imh = im.size
						inh = self.instance.size().height()
						if imh != inh:
							sf = float(inh) / imh
							im = im.resize((int(imw * sf), int(imh * sf)), Image.Resampling.LANCZOS)
							ims = ImageEnhance.Sharpness(im)
							im = ims.enhance(float(config.plugins.MyMetrixLiteOther.piconsharpness_experimental.value))
							try:
								with NamedTemporaryFile(dir="/tmp", suffix=".png") as piconFile:
									im.save(piconFile, "PNG")
									piconFile.flush()
									pixmap = LoadPixmap(piconFile.name, desktop=getDesktop(0), cached=False)
							except OSError as err:
								print(f"[MetrixHDXPicon] Cannot create scaled picon, using original ({err}).")
					if pixmap:
						self.instance.setPixmap(pixmap)
					else:
						self.instance.setPixmapFromFile(pngname)
					self.instance.setScale(1)
					self.pngname = (pngname, getmtime(pngname), getsize(pngname)) if pngname and exists(pngname) else pngname
			else:
				self.pngname = ""
				self.instance.hide()
