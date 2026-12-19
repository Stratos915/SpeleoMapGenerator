# Distribution migration — source-only preparation

**19 December 2026 · not merged, not released, not submitted to QGIS.**

The project has two distinct versions: the existing 1.1 external-feed version (stable) and the separate experimental 1.2.3 preparation candidate. This migration must not promote the latter as a stable update. It serves the official QGIS guideline that public source repositories should not contain ZIP packages ([publication requirements](https://plugins.qgis.org/docs/publish)). GitHub provides version-specific [Release assets](https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases) separately from tracked source files.

## Original distribution, verified

| Item | Exact value |
|---|---|
| Default branch before migration | `4450abbb295e62e8357e41a71f645ca1c7428fb7` |
| Stable version / flag | 1.1 / experimental=False |
| Plugin ID / module | 1 / SpeleoMapGenerator |
| Filename | SpeleoMapGenerator.zip |
| Stable bytes | 281,520 |
| Stable SHA-256 | `7441cb46038d7a7b9ac3a76b182d667f9e391aa304e7a8528e5f7d6bc8b262ee` |
| Stable Git blob SHA | `3b133a8bc76b26a1de5aa9e9d9f244bf84fdbbe4` |
| Original feed SHA-256 | `1468935938b689f8bf86c7c6962f2820a6b5f89ec2d14b56a5b8635e7014a3e0` |

The exact 1.1 ZIP was retrieved from the original Git commit: its ZIP CRCs are valid and all 27 regular files are byte-identical to the corresponding Git source blobs at that commit. It is an unchanged historical artifact, **not** a newly reviewed or hardened build. In particular its original icon inside the ZIP is empty; it is not repaired here because that would change the historical release. The security and icon improvements are in the separate 1.2.3 candidate.

## Prepared transition — current source tree only

- The development tree removes `dist/SpeleoMapGenerator.zip`; the original commit and Git history are retained. No force-push, history rewrite, deletion of existing release assets or change to main.
- `.gitignore` now prevents accidental addition of distribution archives.
- The development branch's `plugins.xml` changes **only** the download URL to the original immutable commit:
  `https://raw.githubusercontent.com/Stratos915/SpeleoMapGenerator/4450abbb295e62e8357e41a71f645ca1c7428fb7/dist/SpeleoMapGenerator.zip`.
- Stable version, plugin ID, filename, QGIS compatibility, dates, description and experimental flag remain identical. The existing public feed address stays `https://raw.githubusercontent.com/Stratos915/SpeleoMapGenerator/main/plugins.xml`.
- The candidate plug-in source and the 38-file ZIP are unchanged, SHA-256 `0d755a9171f80b4d12f50613ebff92b3091857e963c2791c46cb2df28d07264e`.
- The historical pinned URL is a **temporary fallback**, verified through GitHub's exact-revision file API. Browser/QGIS anonymous remote download was not exercised. Do not treat Git history as the long-term release distribution mechanism; a Release asset remains required by this migration plan.

## Tested

- Eleven distribution unit tests passed (identities, version and stable flag unchanged, unknown URLs, malformed/duplicate XML, tampered archive/asset, HTTPS and failure on unavailable release).
- Real QGIS 3.40.6-Bratislava Python repository parser read three local XML responses (original, pinned commit, intended Release) successfully. For the two migrated feeds, only the parsed download URL fields differ; the stable entry remains 1.1. This is a local parser test, **not** a live public release download nor a full desktop installer test.
- The check script does not use tokens, create commits, publish releases or modify the feed in place. It will refuse to write the intended release feed unless the public version-specific HTTPS download matches the exact stable SHA-256 and length.
- No GitHub releases were found at preparation time and the proposed tag `v1.1` was not found. The connected tools do not support creating/uploading release assets, and the local GitHub CLI is not authenticated. No release has been created.

## Next steps — explicit author approval required before publication

1. Preserve the backed-up exact stable ZIP. For upload, name it `SpeleoMapGenerator.zip`. Recheck its SHA-256 against the table.
2. On GitHub, create a **draft** release tagged `v1.1`, target the original stable commit above, title `SpeleoMap Generator 1.1 — archive of original stable release`. Attach the exact ZIP (not GitHub's automatic source archive; not version 1.2.3). Draft notes: *This release mirrors the unchanged 1.1 plugin previously distributed with the external feed. It contains no new code. The experimental 1.2.3 remains under review.* Confirm the tag target before publication. Publish only after approval; then test as an anonymous client.
3. Run this in the checked-out preparation branch, with a copy of the exact 1.1 ZIP outside the source tree:

   ```bash
   python3 scripts/verify_distribution.py \
     --feed plugins.xml --stable-zip /path/to/SpeleoMapGenerator.zip \
     --prepare release --output /path/to/plugins-release.xml
   ```

   It verifies the public asset at `https://github.com/Stratos915/SpeleoMapGenerator/releases/download/v1.1/SpeleoMapGenerator.zip`. It refuses missing, redirected-to-HTTP, or incorrect content; a failed check leaves the output absent. Review the XML diff and update the staged feed and stable download links in README to the Release asset only after success. No version bump: no plugin-code change.
4. Test the future feed from a clean QGIS desktop profile: reload repositories, check 1.1 remains stable and install it. Verify the 1.2.3 candidate separately on the author's Mac, and complete pending security/desktop/browser checks. Keep the feed URL on main unchanged. Do **not** merge the draft PR until the author approves.
5. After approved merge, check the live feed from a clean external client, refresh QGIS repositories and verify release downloads. Users with an older cached XML must reload before downloading after the old main-relative ZIP is removed; users already running 1.1 are not forced to upgrade. If the live Release asset fails, restore the pinned historical URL in one small new commit (or restore the original feed and ZIP together); do not change the plugin version or rewrite history. Old bookmarks to the removed main-relative ZIP will no longer work; the original pinned URL and permanent release asset are the replacement links.
6. Only after source alignment and readiness checks, obtain separate approval for official QGIS submission of the experimental candidate. No automatic release of 1.2.3.

## Repeat the offline checks

```bash
python3 scripts/verify_distribution.py --feed plugins.xml --stable-zip /path/to/SpeleoMapGenerator.zip
python3 -m unittest discover -s tests -p test_distribution.py
QT_QPA_PLATFORM=offscreen QGIS_PREFIX_PATH=/usr /usr/bin/python3 tests/run_qgis_feed_smoke.py
```
