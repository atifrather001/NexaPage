# NexaPage language data notices

NexaPage application source remains MIT-licensed. These separately distributed
data files retain their respective licenses. All corrections and input processing
run on the user's device.

## Urdu spellchecking dictionary

- Original: Urdu Dictionary 0.64 by Kashif Aqeel and contributors (CRULP and
  Urdu Mehfil). Source archive: https://github.com/gooselinux/hunspell-ur/blob/master/UrduDictionary.xpi
  (Git blob SHA 6abbb871cb0fc8fef59fa57c5cbc8c31ceca61d5).
- License: GNU LGPL 2.1 or later, as documented by the OpenOffice port
  (https://extensions.openoffice.org/en/project/urdu-spellchecker-dictionary.html)
  and the Fedora package (https://packages.fedoraproject.org/pkgs/hunspell-ur/hunspell-ur/).
- The complete original dictionary data, unchanged except lossless gzip
  compression, is `ur.dic.gz`; the original affix file is `ur.aff`.
  LGPL 2.1 full text is provided in LGPL-2.1.txt. No Hunspell binary or
  browser add-on code is included or executed.

## Urdu word occurrence frequencies

- `urdu_frequency.txt` is the unmodified FrequencyWords 2018 Urdu full list by
  Hermit Dave, derived from OpenSubtitles 2018:
  https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/ur/ur_full.txt
  (Git blob SHA 2778dab5b47bdadd8c56df1d484d3c5a0946c9d0).
- Content license: Creative Commons Attribution-ShareAlike 4.0 International
  https://creativecommons.org/licenses/by-sa/4.0/
- Used for ranking candidate words; not treated as a validated spelling dictionary.

## Nexanasikh curated entries

- `nasikh_urdu.json` is a format conversion/subset of the Urdu overrides,
  alternate spellings and phrases in NexaSecure Cloud and AI's MIT-licensed
  Nexanasikh: https://github.com/atifrather001/nexanasikh/blob/main/src/lib/transliterateData.ts
- Copyright (c) 2026 NexaSecure Cloud and AI.
- MIT license (see nexapage/assets/LICENSE.txt). No JavaScript runtime or
  urdu-text-utils dependency is included.
