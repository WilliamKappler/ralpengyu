============
Requirements
============

:Date: 2026-12-15

Ralpengyu (`Na’vi for
"Translator" <https://reykunyu.lu/?q=ralpengyu>`__) is a string
replacement/translation tool for Python that supports automatic
recording of strings.

.. _`_requirements`:

Requirements
============

Ralpengyu uses `sys._getframe(
) <https://docs.python.org/3/library/sys.html#sys._getframe)>`__ as well
as the `inspect <https://docs.python.org/3/library/inspect.html>`__
package to write the translation functions to calling modules. The
standard Python distribution has these, but not all unofficial Python
interpreters support them.

.. _`_install`:

Install
=======

For users with unmanaged Python installs (such as typically on Windows)
or who are using virtual environments, Ralpengyu can be installed via
pip:

.. code:: bash

   pip install ralpengyu

.. _`_use`:

Use
===

For every module (individual script file) that contains strings to
translate, import ralpengyu and initialize it:

.. code:: python

   import ralpengyu
   ralpengyu.init( )

This will create 3 functions in your module’s namespace (no further
import needed):

\_( originalString )
   Format a string for the currently selected language.

\_diff( originalString )
   Format a string for the currently selected language, but additionally
   append the string belonging to the system locale (if it differs).
   Intended for options menus (especially language dialogs) and error
   messages.

\_translationExists( originalString )
   Returns true if there is a translation provided for the string that
   differs from the input string, false if no translation exists or it
   is identical to the untranslated string. Logically the same as: **\_(
   string ) != string**.

These names may be changed via the arguments to ``init`` in event they
conflict with something else; see the API below.

**Every** module/file using Ralpengyu **must** call ``init`` on their
own. You must call ``init`` even if you are importing other files that
themselves call ``init``. The effects of ``init`` do not transfer
through imports.

You may set your locale via a call to
``ralpengyu.setLocale( localeCode )``, where localeCode is the code
representing a locale, likely an `RFC
1766 <https://www.rfc-editor.org/info/rfc1766/>`__ code such as
``en_us``. `See here for a list of common RFC 1766
codes. <https://learn.microsoft.com/en-us/windows/win32/wmformat/language-strings>`__

Every string you wish to translate should then be wrapped in \_( ) or
\_diff( ):

.. code:: python

   ralpengyu.setLocale( "jp" )
   print( _( "test" ) )
   [possible output:] テスト

Translations must be provided by your script; Ralpengyu does not
automatically translate your program. However, it does have several
features to help make this process easier. See the sections on Supplying
Locales and String Recording.

.. _`_ralpengyu_api`:

Ralpengyu API
=============

ralpengyu.init( translateFxnName = "\_", diffFxnName = "\_diff", existsFxnName = "\_translationExists", sysFxnName = None, recordStrings = False, localeSearchPath = None )
   Initialize Ralpengyu in the current module (script file).

   ``translateFxnName`` (default: ``"_"``)
      The name of the function that performs basic translation.

   ``diffFxnName`` (default: ``"_diff"``)
      The name of the function that returns a string containing both the
      current locale and system locale version of the string. If both
      are the same, it returns the same thing as the
      ``translateFxnName`` function will. This is intended primarily for
      things like "language" menu items.

   ``existsFxnName`` (default: ``"_translationExists"``)
      The name of the function that returns a boolean for if a
      translation exists for the given string.

   ``sysFxnName`` (default: ``None``)
      The name of the function that returns the system translation of
      the string; that is, the translation based on the system locale
      alone. Disabled by default.

   ``recordStrings`` (default: ``False``)
      Enables string recording if True. This should be done in the
      top-level, executing script, or at least in the first script that
      uses Ralpengyu. *Do not distribute scripts with this on.*

   ``localeSearchPath`` (default: ``None``)
      An alternate location to look for translations. If not specified,
      translations will be searched for in
      ``PACKAGE_DIRECTORY``/ralpengyuLocales/ where PACKAGE_DIRECTORY is
      the directory where the calling module/script resides.

ralpengyu.listLocales( localeSearchPath = None )
   Return a dict of all supported locales, with the language code as the
   key and the full language name as the value.

   ``localeSearchPath`` (default: ``None``)
      If specified, the locales present in that path (if any) will be
      listed. Otherwise, ``PACKAGE_DIRECTORY``/ralpengyuLocales/ will be
      used as the search path; that is to say, the ralpengyuLocales
      directory in the same directory as the module/script.

ralpengyu.getSystemLocale( )
   Returns the locale code from the environment/OS. Returns ``None`` if
   the system locale is invalid (such as "C" or an empty string).

ralpengyu.getRequestedLocale( )
   Returns the requested locale code. Returns ``None`` if no locale was
   requested.

getActiveRalpengyuLocale( )
   Not a member of Ralpengyu’s module; appended to the init’ing module.
   Returns a the locale code for the *active locale* of the *current
   module*. This may differ from ``getRequestedLocale( )``, which
   returns the locale the user *asked for*, and may differ across
   modules for the same program. May return ``None``.

ralpengyu.setLocale( localeCode )
   Set the current locale to that described by ``localeCode``. This is
   common among all modules in the current execution, not just the
   module making the call. The effective locale may ultimately differ
   across loaded modules/packages if the requested locale is not
   supported by all of them. See the section on Language Codes for
   additional information about locale codes. Case-insensitive.

ralpengyu.addLocaleChangeCallback( callback )
   Adds a callback object that will be called any time the locale is
   changed.

   ``callback``
      A callable which will be called when the locale is changed. The
      callable will receive no arguments.

.. _`_locales`:

Locales
=======

"Locale" is effectively another word for "language" here, however it can
also encode things such as regional variations within a language.
Ralpengyu allows you to support any locales/languages you choose.

.. _`_locale_codes_names`:

Locale Codes / Names
--------------------

Locales are given as RFC 1766 codes. You can find multiple lists of
these on the internet, such as
https://learn.microsoft.com/en-us/windows/win32/wmformat/language-strings.
However, there is no fixed list of these codes, and effectively any
2-letter language + 2-letter country code could be valid.

If you need a language that is not reasonably supported by RFC 1766, use
the language’s name as the locale. For interoperability, try to select
the simplist, most common native form of the name. If the language has
few or no native speakers, choose the most common academically-accepted
name (in English, if reasonable), like ``linearb.rloc`` or
``egyptianhieroglyphs.rloc``. For constructed languages, use the most
common name among that conlang community.

If you decide to use Ralpengyu for an uncommon language, please let me
know. I am considering making a list of official language names for
where the RFC 1766 codes fail.

.. _`_supplying_locales`:

Supplying Locales
-----------------

Ralpengyu will search for a ``ralpengyuLocales`` directory next to the
module/Python script importing and initializing it. Only the locales
provided in this directory will be available to the importing module,
but other modules using Ralpengyu will be able to independently supply
locales for their own use.

Within ``ralpengyuLocales`` should be any number of ``.rloc`` files.
These are simple JSON key:value pair files, mapping an input string to
an output string.

``piglatin.rloc:``

.. code:: json

   {
       "LANGUAGE_FULL_NAME": "Igpay Atinlay",
       "example string": "exampleyay ingstray",
       "some other text": "omesay otheryay exttay",
       "this is Pig Latin": "isthay isyay Igpay Atinlay",
       "blah blah blah": "ahblay ahblay ahblay"
   }

Every locale file must have a string of ``LOCALE_FULL_NAME``, defining
the full name of the language **in its native script and spelling**.
This name is returned by ``listLocales``. This should be located at the
top of the language file for visibility.

Translation strings may contain any formatting desired. Examples are the
use of & to mark control-selectable UI elements or embedded HTML tags
for rich text. Ralpengyu only replaces/records strings; it has no
knowledge of the strings themselves and does no processing of them.

These files can be automatically recorded by using the string recording
function. See the section on that for more information.

.. _`_setting_locales`:

Setting Locales
---------------

By default, Ralpengyu will select the closest locale matching the system
locale.

This default can be changed via calls to
``ralpengyu.setLocale( localeCode )`` to reflect user input, such as
settings menus. This applies execution-wide, not just to the current
module. All active modules will then choose a locale based on this
requested locale and begin translating strings using it.

When a locale is set, **all** modules will be given new translation
functions based on that locale. If a module/package lacks the requested
locale, it will resolve the closest matching locale to the one requested
and use that. This means you may see inconsistent languages if your
script uses packages that do not support the locales/languages it is
using.

.. _`_language_codes_and_fallbacks`:

Language Codes and Fallbacks
----------------------------

Ideally, all modules will end up with the same locale code. However, in
reality, some modules may not support the same locales, or may call them
different things.

Ralpengyu will attempt to select the most fitting locale possible for
the code requested (or the system code, if none was requested). Since
not every locale necessarily has (complete) translation files for every
module, the locale is selected per-module as follows, in order of
decreasing preference:

1. The exact, full locale code, such as en_us.

2. A predefined locale fallback, such as en_za → en_gb.

3. The locale code, excluding the country code, such as en_us → en.
   (Note that this can also be mapped to a fallback.)

4. The system’s locale code, if available, run through the steps above.

5. "en_us"

6. Return back the string passed into the translate function unmodified.

Fallbacks are packaged with Ralpengyu to help resolve missing languages.
These do not necessarily mean the language is (exactly) the same, but
that the fallback language is considered a better match than allowing
the locale to default to US English. For instance, most African English
codes are mapped to British English rather than American English.

I have mapped en to en_us because, for better or worse, most software
seems to default to US English unless told otherwise. If you have a
properly set British locale on your system, you *should* see British
English if those translations are provided.

Please let me know if you have feedback on the fallbacks provided. I do
not consider myself an expert on world languages and I’m sure there are
plenty that could be added or adjusted. Fallbacks that map to completely
different languages, like Basque to Spanish (Spain) were done not on the
grounds of linguistic similarity, but on probability of bilingualism and
geographic distribution. If these were not provided, then selecting
something like Basque without a Basque locale file would fall back to US
English, which is almost certainly less helpful than Spanish would be.

You should attempt to always provide ``en_us.rloc``, as this is used as
a fallback if all other codes fail to match a requested locale code.

.. _`_string_recording`:

String Recording
================

Ralpengyu can (attempt) to record the strings used in your program
automatically and generate a locale template. Once your strings have
been wrapped in the translation function(s), pass ``True`` to the
``recordStrings`` parameter of ``init`` to activate recording.

Once record mode is activated, Ralpengyu will store strings passed to
the translation functions instead of translating them. When the program
exits, it will automatically write these to a
``recordedRalpengyuLocales`` directory beside the executed script. This
will contain a template file for every *package* (directory containing
scripts) that used Ralpengyu while recording was activated.

As such, if you are recording strings, you should import Ralpengyu as
soon as possible to avoid missing strings. Additionally, only strings
that are actually processed can be recorded, so you must ensure you use
all parts of the program you intend to record. Use caution with things
like translated warnings and error messages, as these are unlikely to be
recorded. You may need to add these manually to the locale template.

Note that activating recording in ANY Ralpengyu initialization, in any
module, activates it across all modules used by the current Python
interpreter. You should never leave ``recordStrings`` as ``True`` in
distributed software.

.. _`_language_change_callbacks`:

Language Change Callbacks
=========================

Because a locale change may result in changes to strings already
processed, objects that store strings can register callbacks to be
informed should the locale change. See ``addLocaleChangeCallback`` in
the API section.

.. _`_example_programs`:

Example Programs
================

TODO

.. _`_linguistic_issues`:

Linguistic Issues
=================

Ralpengyu is only a string replacer; it (currently) has no systems to
automatically detect contextual changes to strings, such as
pluralization. Additionally, there is no support for situations where
pluralization differs between languages, such as languages with more
than just singular/plural forms, or languages where their use differs
(such as a language that, unlike English, considers 0 singular; "0
apples").

I may add systems to better address these situations in the future, but
for now I suggest considering other translation packages if this sort of
thing is extremely important for you. Ralpengyu was primarily designed
to be a lighter-weight option for programs with mostly-static UIs.

.. _`_tips_and_tricks`:

Tips and Tricks
===============

Don’t feed dynamic, joined strings into the translator if possible. For
instance, don’t do \_( str( num ) + " apples" ), instead do \_( num ) +
" " + \_( "apple" if num==1 else "apples" ). Feeding dynamic strings is
likely to result in untranslated strings and noisy string record
outputs.

In more complex situations, you translate the string with placeholders,
then translate the components separately as needed. For example:

.. code:: json

   message = _( "Thank you, {username}! You have submitted your payment of {amount} {currency}!" )
   message = message.format(username=username, amount=amount, currency=currency )

.. _`_troubleshooting`:

Troubleshooting
===============

.. _`_my_systemdefault_locale_wrong_my_locale_is_is_c`:

My system/default locale wrong / my locale is is "C"
----------------------------------------------------

This is an extremely common issue with Python caused by not having a
locale set. The problem is (likely) not with your script, but with the
configuration of the system it is running on. In particular, this can be
caused by failing to set a (valid) system locale on Linux. See:
https://wiki.archlinux.org/title/Locale (generally valid even if you use
another distro).

Ralpengyu will fall back to "en_us" as the system locale if it gets
**C**, so you should never actually see that listed.

.. _`_design_justifications`:

Design Justifications
=====================

.. _`_why_rfc_1766`:

Why RFC 1766?
-------------

Despite being quite ancient as internet standards go (1995) and having
issues (only allowing 2 letter codes misses some languages and
countries), it is still largely the standard in software, including
(especially) Python’s locale module. It’s also significantly easier to
read and parse than the more modern standards.

.. _`_future_plans`:

Future Plans
============

I would like to add some basic features to deal with pluralization and
substitution. Additionally, I would like to allow upper-level modules to
provide translations for imported modules without modifying the imported
package.

Additionally, support for different text directions can be improved.
String replacement is fine with that as long as you use the correct
direction characters (and the system you are using supports text
direction based on that), but that is not always good enough, such as
for text edit boxes.
