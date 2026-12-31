# Source alignment and stable 1.1 continuity — 31 December 2026

Author-approved source-only alignment; the official QGIS repository submission and approval are separate. The exact candidate is **experimental 1.2.5**, not an automatic update. Public personal feed remains stable 1.1. No source/runtime/metadata changes to either tested archive.

## Evidence before cutover

[Passing GitHub Actions run 53014018152](https://github.com/Stratos915/SpeleoMapGenerator/actions/runs/53014018152) at commit `02d7b8e7b73b1260c2ba710c1c26721638e66cb3`. The two independent development histories are included without discarding the 28 December desktop evidence tooling.

- Anonymous HTTPS legacy pinned ZIP and version-specific Release ZIP match byte-for-byte, 281,520 bytes, SHA-256 `7441cb46038d7a7b9ac3a76b182d667f9e391aa304e7a8528e5f7d6bc8b262ee`. Verified feed is byte-identical to legacy XML except its download URL; retains version 1.1, non-experimental, timestamps and QGIS range.
- Exact 1.2.5 ZIP rebuilt SHA-256 `f28275c40d7635ca148ab386b6fcc57c982f256ee89bc3506d92655cbd01ae8f`. No tracked ZIP in the source tree. 11 distribution, 3 desktop evidence and 4 dependency regression tests passed.
- Native Linux QGIS Desktop 3.40.11 Xvfb on official QGIS container: **51/51** on exact 1.2.5 (isolated profile, native ZIP installer, both languages, LAS synthetic maps, PDF, DXF, QGZ, 3D HTML generation, 10 section-isolation regression cases and integration tests). NumPy 1.26.4, SciPy 1.11.4. [JSON evidence](DESKTOP_RESULT_LINUX_125_2026-12-31.json).
- Actual native QGIS repository manager fetched the staged immutable HTTPS feed, offered stable 1.1 only, downloaded and installed the exact stable Release asset, compared all installed bytes, enabled and unloaded it in another fresh profile: **14/14**. [JSON evidence](STABLE_FEED_DESKTOP_RESULT_2026-12-31.json). This verifies installation continuity, not a new cartographic regression suite on 1.1.
- Earlier failed 1.2.5 formal workflow `53012283108` was an outdated SciPy assertion expecting zero eager imports. The corrected test checks precisely three eager imports from the new section module; no runtime changes/suppression. [Successful replacement run 53012476566](https://github.com/Stratos915/SpeleoMapGenerator/actions/runs/53012476566) passed both scanning and offline browser checks.

## Cutover and rollback

Default feed URL stays `https://raw.githubusercontent.com/Stratos915/SpeleoMapGenerator/main/plugins.xml`. Stable ZIP now comes from [v1.1 Release](https://github.com/Stratos915/SpeleoMapGenerator/releases/download/v1.1/SpeleoMapGenerator.zip). Old direct main/dist ZIP bookmarks no longer work after source alignment; reload cached feeds. Historic [source and archive](https://github.com/Stratos915/SpeleoMapGenerator/tree/4450abbb295e62e8357e41a71f645ca1c7428fb7) retained. If download continuity fails, verify stable checksum and forward-fix the XML to the pinned original ZIP URL; never force-rewrite branch history. Post-cutover CI verifies live main feed matches the staged bytes.

## Remaining official gate

Upload exact experimental ZIP only after author authorizes official submission, signs into OSGeo ID, and independently checks the official portal scanner and review. Flake8 quality findings, older three.js dependency, QGIS 4/Qt6, minimum-version Windows and real-survey/manual/browser-specific validation remain. See [pre-publication report](PREPUBLICATION_125_2026-12-31.md).

## Live public verification

Source moved to main as a non-forced fast-forward at `7d70b1af0c60892c818f133bb68da6abeb4a4f7a`. The [first post-cutover run 53014493383](https://github.com/Stratos915/SpeleoMapGenerator/actions/runs/53014493383) passed the live main feed byte comparison, anonymous stable Release ZIP check, exact candidate rebuild and all 18 unit checks; only the final report-collection step failed because it expected the desktop JSON intentionally not generated on main. The workflow now collects desktop reports only on the staging branch. No source package or feed changed as a result.
