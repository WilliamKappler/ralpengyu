import atexit
import inspect
import json
import locale
import sys
import warnings
import weakref

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

RECORD_LOCALE_NAME = "RECORD"
RECORDED_STRINGS_FILENAME = "template"
FALLBACK_LOCALE = "en_us"
LOCALE_NAME_STRING = "LOCALE_FULL_NAME"
LOCALE_FILE_SUFFIX = ".rloc"
LOCALE_SUBDIR_NAME = "ralpengyuLocales"
RECORDED_LOCALE_SUBDIR_NAME = "recordedRalpengyuLocales"
FALLBACK_FILE = "ralpengyu.fallbacks"
CALLER_MODULE_ACTIVE_LOCALE_FXN = "getActiveRalpengyuLocale"
DIFF_FORMAT = "{current} ({system})"

@dataclass
class ModuleData:
	localeSearchPath: str = None # Will be resolved to absolute
	activeLocaleCode: str = None
	translateFxn: Callable[[str], str] = lambda x: x
	systemTranslateFxn: Callable[[str], str] = lambda x: x
	diffTranslateFxn: Callable[[str], str] = lambda x: x

gRecordStrings = False
gRequestedLocaleCode = None
gModuleData = {} # { module directory: module data object }
gLocaleStringsBySearchPath = {} # { search directory: { locale code: { input string: output string } } }
gLocaleFallbacks = None # Will be dict; { requested code: fallback code }
gCallbacks = []

def _replaceString( stringTable, string ):
	if gRecordStrings:
		stringTable[string] = string
		return string

	if stringTable and string in stringTable:
		return stringTable[string]
	else:
		return string

def _replaceStringDiff( strFxn, strFxnSys, string ):
	replacedString = strFxn( string )
	sysReplacedString = strFxnSys( string )

	if replacedString != sysReplacedString:
		return DIFF_FORMAT.format( current = replacedString, system = sysReplacedString )
	else:
		return replacedString

def _getSystemLocaleCode( ):
	# NOTE: locale.getdefaultlocale() is, or at least was, deprecated, but locale.getlocale()
	# is broken on Windows and a fix doesn't seem to be coming. Actual removal of
	# getdefaultlocale() seems to be indefinitely on hold as a result (it's already been
	# bumped multiple versions and the deprecation seems to have been nullified in 3.15).
	#
	# https://github.com/python/cpython/issues/130796
	# https://github.com/python/cpython/issues/82986
	# https://docs.python.org/3/library/locale.html#locale.getdefaultlocale
	systemLocaleCode = locale.getdefaultlocale( )[0]
	if not systemLocaleCode or systemLocaleCode.upper( ) == "C":
		return None
	
	return systemLocaleCode.lower( )

def _initLocaleFallbacks( ):
	global gLocaleFallbacks
	
	if gLocaleFallbacks is not None:
		return
	
	ralpengyuPath = Path( __file__ ).resolve( ).parent
	fallbackFile = ralpengyuPath / FALLBACK_FILE
	
	# NOTE: We assume this file is already all lower-case.
	if fallbackFile.is_file( ):
		with open( fallbackFile, "r", encoding = "utf8" ) as file:
			gLocaleFallbacks = json.load( file )
	else:
		warnings.warn( f"[Ralpengyu]: Failed to find locale fallback file {fallbackFile}", category = RuntimeWarning )

def _getEffectiveLocaleCode( localeSearchPath, localeCode, rejectedLocaleCodes, allowSystem=True ):
	# The locale code is in the format XX[_YY]. Codes are handled case-insensitively.
	#
	# If the code does not exist within the supported languages, language fallbacks are checked,
	# such as en->en_US.
	#
	# If XX_YY is not found, XX is tried. This may itself have a fallback.
	#
	# Finally, there is a fallback code that will be used if all else fails. This may happen
	# due to Python having a bad locale, which will cause it to report a "C" locale.
	#
	# XX/YY need not be two characters, but RFC 1766 ones are, and those are preferred
	# if they exist.
	global gLocaleStringsBySearchPath
	global gLocaleFallbacks
	
	if gRecordStrings:
		return RECORD_LOCALE_NAME
	
	if localeCode and localeCode not in rejectedLocaleCodes:
		# If exact code is supported, return it.
		if localeCode in gLocaleStringsBySearchPath[localeSearchPath].keys( ):
			return localeCode
		rejectedLocaleCodes.append( localeCode )
		
		# If a fallback exists, use it.
		if localeCode in gLocaleFallbacks.keys( ):
			return _getEffectiveLocaleCode( localeSearchPath, gLocaleFallbacks[localeCode], rejectedLocaleCodes, allowSystem )
		
		# Shave off the region and see if that has support.
		if "_" in localeCode:
			return _getEffectiveLocaleCode( localeSearchPath, localeCode.split("_")[0], rejectedLocaleCodes, allowSystem )
	
	if allowSystem:
		return _getEffectiveLocaleCode( localeSearchPath, _getSystemLocaleCode( ), rejectedLocaleCodes, False )
	
	# Attempt to use the fallback locale.
	if FALLBACK_LOCALE in gLocaleStringsBySearchPath[localeSearchPath].keys( ):
		return FALLBACK_LOCALE
	
	# No locales match at all - likely meaning no locales exist.
	# Fall back to string passthrough behavior.
	return None

# This is run once per module any time the requested locale is changed.
def _updateModuleLocales( moduleData, requestedLocaleCode ):
	global gLocaleStringsBySearchPath
	
	localeSearchPath = moduleData.localeSearchPath
	
	effectiveLocaleCode = _getEffectiveLocaleCode( localeSearchPath, requestedLocaleCode, [] )
	effectiveSystemLocaleCode = _getEffectiveLocaleCode( localeSearchPath, _getSystemLocaleCode( ), [] )
	
	moduleData.activeLocaleCode = effectiveLocaleCode
	
	if effectiveLocaleCode:
		if effectiveLocaleCode not in gLocaleStringsBySearchPath[localeSearchPath]:
			gLocaleStringsBySearchPath[localeSearchPath][effectiveLocaleCode] = {}
		
		moduleData.translateFxn = partial(
			_replaceString,
			gLocaleStringsBySearchPath[localeSearchPath][effectiveLocaleCode] )
	else:
		moduleData.translateFxn = lambda x: x
	
	if effectiveSystemLocaleCode:
		if effectiveSystemLocaleCode not in gLocaleStringsBySearchPath[localeSearchPath]:
			gLocaleStringsBySearchPath[localeSearchPath][effectiveSystemLocaleCode] = {}
		
		moduleData.systemTranslateFxn = partial(
			_replaceString,
			gLocaleStringsBySearchPath[localeSearchPath][effectiveSystemLocaleCode] )
	else:
		moduleData.systemTranslateFxn = moduleData.translateFxn
	
	if effectiveLocaleCode and effectiveSystemLocaleCode and ( effectiveLocaleCode != effectiveSystemLocaleCode ):
		moduleData.diffTranslateFxn = partial(
			_replaceStringDiff,
			moduleData.translateFxn,
			moduleData.systemTranslateFxn )
	else:
		moduleData.diffTranslateFxn = moduleData.translateFxn
	
	if effectiveLocaleCode:
		moduleData.translationExistsFxn = lambda string: (
			moduleData.translateFxn( string ) != string )
	else:
		moduleData.translationExistsFxn = lambda x: False

def _saveRecordedStrings( saveDir ):
	for directory, locales in gLocaleStringsBySearchPath.items( ):
		if RECORD_LOCALE_NAME in locales:
			stringTable = locales[RECORD_LOCALE_NAME]
			
			# Since we can't directly save the full path as the file name,
			# but need to preserve it (module names are not necessarily unique),
			# so we encode the path in a way that can be saved.
			filenameSanitizationMapping = str.maketrans({
				'/': "__",
				'\\': "__",
				':': "__"
			})
			encodedDirectory = str( directory ).translate( filenameSanitizationMapping )
			
			outputPath = saveDir / ( encodedDirectory + LOCALE_FILE_SUFFIX )
			outputJson = json.dumps( stringTable, sort_keys = True, indent = "\t" )
			
			saveDir.mkdir( parents = True, exist_ok = True )
			with open( outputPath, 'w', encoding = "utf8" ) as file:
				file.write( outputJson )
				file.close( )

def init(
	translateFxnName = "_",
	diffFxnName = "_diff",
	existsFxnName = "_translationExists",
	sysFxnName = None,
	recordStrings = False,
	localeSearchPath = None ):
	
	global gLocaleStringsBySearchPath
	global gModuleData
	global gRecordStrings
	
	# Do this the first time Ralpengyu is init'd anywhere.
	# Nothing is done if it is not necessary.
	_initLocaleFallbacks( )
	
	# Get info about the calling module.
	callingModule = inspect.getmodule( sys._getframe( 1 ) )
	callingModuleName = callingModule.__name__
	
	assert callingModuleName != "Ralpengyu", "Ralpengyu.init( ) cannot be called from Ralpengyu"
	
	callingModuleDir = Path( callingModule.__file__ ).resolve( ).parent
	
	if not localeSearchPath:
		localeSearchPath = callingModuleDir / LOCALE_SUBDIR_NAME
	else:
		localeSearchPath = Path( localeSearchPath ).resolve( )
	
	# Get the locales supported by the module.
	# This may already be loaded if multiple modules (script files)
	# from the same package (directory of script files) are
	# init'd, which is common. They will all share the same
	# callingModuleDir and thus localeSearchPath, unless it
	# has been overridden.
	#
	# TODO: If I allow modules to supply translations for
	# their imported modules, it will modify this, by merging
	# the JSON instead of simply overwriting it.
	if localeSearchPath not in gLocaleStringsBySearchPath:
		gLocaleStringsBySearchPath[ localeSearchPath ] = {}
		
		# The directory may not even exist.
		if localeSearchPath.is_dir( ):
			for localeFile in localeSearchPath.iterdir( ):
				if localeFile.suffix.lower( ) == LOCALE_FILE_SUFFIX:
					localeCode = localeFile.stem.lower( )
					path = localeSearchPath / localeFile
					with open( path, "r", encoding = "utf8" ) as file:
						gLocaleStringsBySearchPath[ localeSearchPath ][ localeCode ] = json.load( file )
	
	moduleData = ModuleData( )
	gModuleData[callingModuleDir] = moduleData
	moduleData.localeSearchPath = localeSearchPath
	
	_updateModuleLocales( moduleData, gRequestedLocaleCode )
	
	# Register the functions into the module. This is only done once, here.
	# If the functions are changed due to a locale change, they are changed
	# in the ModuleData these point to.
	# TODO: Verify that setting these directly (rather than via a caller lambda)
	# works as intended with locale changes.
	if translateFxnName:
		if hasattr( callingModule, translateFxnName ):
			raise Exception( f"[Ralpengyu.init()]: Function {translateFxnName} already defined in calling module." )
		
		setattr( callingModule, translateFxnName, lambda string: moduleData.translateFxn( string ) )
	
	if sysFxnName:
		if hasattr( callingModule, sysFxnName ):
			raise Exception( f"[Ralpengyu.init()]: Function {sysFxnName} already defined in calling module." )
		
		setattr( callingModule, sysFxnName, lambda string: moduleData.systemTranslateFxn( string ) )
	
	if diffFxnName:
		if hasattr( callingModule, diffFxnName ):
			raise Exception( f"[Ralpengyu.init()]: Function {diffFxnName} already defined in calling module." )
		
		setattr( callingModule, diffFxnName, lambda string: moduleData.diffTranslateFxn( string ) )
	
	if existsFxnName:
		if hasattr( callingModule, existsFxnName ):
			raise Exception( f"[Ralpengyu.init()]: Function {existsFxnName} already defined in calling module." )
		
		setattr( callingModule, existsFxnName, lambda string: moduleData.translationExistsFxn( string ) )
	
	if hasattr( callingModule, CALLER_MODULE_ACTIVE_LOCALE_FXN ):
		raise Exception( f"[Ralpengyu.init()]: Function {CALLER_MODULE_ACTIVE_LOCALE_FXN} already defined in calling module." )
	
	setattr( callingModule, CALLER_MODULE_ACTIVE_LOCALE_FXN, lambda: moduleData.activeLocaleCode )
	
	if recordStrings:
		gRecordStrings = True
		
		def onExit( ):
			savePath = Path( callingModuleDir ) / RECORDED_LOCALE_SUBDIR_NAME
			_saveRecordedStrings( savePath )
		
		atexit.register( onExit )

def listLocales( localeSearchPath = None ):
	if gRecordStrings:
		return {}
	
	if not localeSearchPath:
		callingModule = inspect.getmodule( sys._getframe( 1 ) )
		localeSearchPath = Path( callingModule.__file__ ).resolve( ).parent / LOCALE_SUBDIR_NAME
	
	localesCodesAndNames = {}
	if localeSearchPath in gLocaleStringsBySearchPath:
		locales = gLocaleStringsBySearchPath[localeSearchPath]
		for code in locales.keys( ):
			if code:
				name = code
				if LOCALE_NAME_STRING in locales[code]:
					name = locales[code][LOCALE_NAME_STRING]
				
				localesCodesAndNames[code] = name
	
	return dict( sorted( localesCodesAndNames.items( ) ) )

def getSystemLocale( ):
	return _getSystemLocaleCode( )

def getRequestedLocale( ):
	return gRequestedLocaleCode

def getActiveLocale( directory ):
	if directory in gModuleData:
		return gModuleData[directory].activeLocaleCode
	
	return None

def setLocale( localeCode ):
	global gRequestedLocaleCode
	gRequestedLocaleCode = localeCode.lower( )
	
	# Don't do anything else if string recording is on.
	if gRecordStrings:
		return
	
	for moduleData in gModuleData.values( ):
		_updateModuleLocales( moduleData, localeCode )
	
	# Clean the callbacks.
	global gCallbacks
	gCallbacks[:] = [x for x in gCallbacks if x( ) is not None]
	
	for weakCallback in gCallbacks:
		if callback := weakCallback( ):
			callback( )

def addLocaleChangeCallback( callback ):
	global gCallbacks
	gCallbacks.append( weakref.ref( callback ) )
