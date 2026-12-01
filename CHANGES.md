# Unreleased

# 2026-12-01 v0.14

Compatibility notes: `v0.13` was tagged but never published to PyPI, so this
release follows `0.11` there and also includes the `v0.13` changes and their
incompatible changes listed below.

* Refuse to publish refreshed metadata when an audio file it would retain
  changes between the ownership scan and the episode store replacement.

* Check the encoded episode store before writing refresh backups and intents,
  then publish the same bytes.

* Recognize supported legacy audio MIME types regardless of case, surrounding
  whitespace or parameters when deriving filenames and comparing formats.

* Let Python handle `Feed`, `Podcast` and `Episode` equality with unrelated
  types, preserving the existing identity fields for matching model types.

* Preserve the original unlink or sync error when an intent directory descriptor
  fails to close. After a successful retirement, report a separate close warning
  and keep the completed outcome.

* Refuse replacement when a staged file's identity, mode, size or timestamps
  change between sync and publication, including detectable same-size rewrites
  on the original inode.

* Preserve the directory sync outcome if closing its descriptor fails after
  replacement.

* Keep a completed refresh successful, and keep a failed refresh's original
  error, when a recovery warning filter or handler raises. Recovery locations
  of a failed refresh are attached to its error as notes.

* Keep `PublicationDurabilityError` and other download failures as the reported
  error when a recovery warning raises, with the retained audio paths attached
  to the error as notes.

* Publish refreshed metadata and clear invalid audio references even when the
  retained-audio size warning raises.

* Check the feed XML byte budget and deadline while counting ampersand repairs,
  before building the repaired XML.

* Import `application/mp4` enclosures with .m4a paths as an audio fallback,
  keeping explicitly typed audio preferred.

* Keep the existing download association and filename when a feed refresh
  changes only the enclosure's Ogg suffix between .oga and .ogg.

* Report a saved subscription on stderr when `add` cannot write or flush its
  confirmation.

* After retiring all refresh intents, attempt each backup removal independently
  and sync each directory after its last removal. Report failed or uncertain
  cleanup paths while preserving the refresh or rollback outcome.

* Recheck the audio download deadline after syncing and closing the staging
  file, before publishing it.

* Reject short writes to audio staging files and preserve previous audio and
  metadata.

* Preserve exchanged or unidentifiable staging files during failed audio or
  metadata replacements, keeping the original failure.

* Refuse to publish an exchanged staging file during audio or metadata
  replacement, preserving the previous destination.

* Preserve usable feed episodes during refresh and preview when Python promotes
  the skipped-entry warning to an error.

* Import `application/ogg` enclosures with .ogg or .oga paths as an audio
  fallback, keeping explicitly typed audio preferred.

* Import enclosures declared as generic binary when their URL path has a known
  audio suffix. Prefer enclosures with a supported audio media type.

* Show episode GUIDs with `episodes --show-guid` and select a download by exact
  feed GUID with `download --guid`, including episodes with identical titles.

* Accept an episode's update timestamp when it has no usable publication
  timestamp, including Atom entries with only `updated`.

* Break equal-date ties by GUID in feed previews so their episode indices match
  a first import.

* Recheck the selected enclosure format before transferring or publishing a
  download, including when the enclosure URL stays the same.

* Clear download associations when a feed refresh changes the known enclosure
  format at the same URL. Keep the old audio on disk.

* Keep the episode directory open from selection through download for pinned
  subscriptions. Refuse the transfer if that directory was moved or replaced.

* Sync the containing directory when retrying intent cleanup after unlink,
  even if the marker is already gone. Refresh cleanup retires only markers it
  tried to write, so a sync failure before any marker exists still removes the
  refresh backups without a recovery warning.

* Refuse multiply linked store locks both before waiting and after acquiring
  the lock.

* Preserve successful downloads and completed lock operations when reporting
  cleanup warnings raises an exception.

* Continue audio downloads without progress updates when the display fails.
  Completed transfers can still publish, and incomplete transfers are refused.

* Recheck missing episode directories before returning an empty listing and
  report a retry if the directory appeared during browsing.

* Keep the feed update date at least as recent as the newest admitted episode
  while preserving channel and HTTP timestamp precedence.

* Skip feed entries that fail episode model validation and count each rejection
  in the usual warning. Check for duplicate GUIDs among admitted episodes.

* Refuse locale-dependent index type `n` in filename patterns and report how
  to migrate to decimal formatting with optional explicit grouping.

* Refuse Windows-incompatible rendered audio filenames before publication or
  transfer.

* Recheck subscription directory ownership during episode browsing and report a
  retry when the selected directory changes. Browsing still works on read-only
  stores.

* Match canonically equivalent Unicode podcast and episode titles during
  selection, preserving exact-match precedence and ambiguity checks.

* Limit the `add` confirmation to 160 characters with an escaped title preview.

* Limit shared-directory diagnostics to five escaped title previews and feed
  origins, with a count of any additional conflicting feeds.

* Skip unrelated unresolved legacy directories in refresh and download
  ownership checks. Report a directory error for a selected symlink loop.

* Use the subscription repository’s root throughout import, including path
  validation, ownership checks and episode metadata publication.

* Identify the stored `published` or `feed.updated` field when its offset
  would place the timestamp outside the UTC date range.

* Refuse nonfinite numbers in stored metadata JSON, including in ignored fields,
  and enforce finite numbers when serializing metadata before replacement.

* Sync ancestor directory links before direct audio downloads can publish.
  Existing search-only ancestors remain usable; missing directories are
  created only below a readable parent.

* Sync new episode directory links before publication and retry parent syncs
  for directories left behind by a failed attempt.

* Cap `PDCST_LOCK_WAIT_SECONDS` at 86,400 seconds (24 hours), retaining
  support for positive fractional waits.

* Refuse a lock with a busy/retry diagnostic if acquisition or the lock identity
  check finishes at or after the admission deadline.

* Keep subscriptions visible when a legacy directory lookup encounters a
  symlink loop, without saving a directory to the catalog.

* Preserve admission and publication errors if closing an advisory lock also
  fails. Warn about uncertain lock release after a completed operation.

* Parse the filename pattern once per subscription destination scan while
  checking the byte limit and path of every generated name.

* Report shared episode directories even when all affected subscriptions have
  explicitly saved paths, and refuse downloads for those subscriptions.

* Refuse a legacy directory pin if the episode directory changed after audio
  publication, retaining the saved audio and metadata in the original directory.

* Allow other subscriptions to publish while a legacy download transfers audio,
  and recheck directory ownership against the latest catalog before pinning.

* Continue accepted redirects and associate completed audio even when a logging
  handler fails while reporting an HTTP cleanup warning.

* Shorten long podcast titles to fit the listing's display budget, keeping
  control-character escapes intact and matching against the full stored titles.

* Identify subscriptions sharing an episode directory by title and feed origin,
  omitting private URL components from CLI diagnostics.

* Report an unavailable or unsafe episode directory as a CLI error when listing
  episodes.

* Continue audio redirects with a prepared next request when closing the
  redirect response fails, and log a warning without URL details.

* Return the completed audio path when closing the HTTP client fails after
  publication, and preserve any earlier transfer error during client cleanup.

* Preserve transfer and replacement errors when closing an audio response also
  fails. Report a close failure as a warning after successful audio output.

* Skip filesystem lookups for stored audio associations with unrelated filenames
  during download ownership checks.

* Prepare only the episode fields used in an audio filename pattern, once per
  field.

* Accept complete audio destination scans at the exact entry cap, including
  the publication recheck. Admission now processes at most 4,999 entries so
  the recheck always has room for the transfer stage.

* Report uncertain durability after direct audio replacement and keep stage-sync
  failures classified as download errors for repository-owned transfers.

* Clear retained download references to empty or oversized audio on refresh,
  warning with a count and leaving the files untouched.

* Refuse legacy subscriptions whose derived directory collides with another
  feed's directory after normalization: `podcasts` names the affected feeds,
  `episodes` and `download` refuse only those feeds, and the API raises
  `SharedDirectoryError`.

* Retry incomplete or changed-generation metadata reads once under the owner
  lock when a publication marker is observed.

* Preserve the original staging error when closing the staging descriptor also
  fails. A standalone close failure stops publication before replacement.

* Abort refresh on permission or I/O errors checking retained audio, preserving
  both catalogs and their existing download associations. Stored names that
  cannot exist on the filesystem still count as missing.

* Clear unusable audio references for episodes outside the refreshed feed window.

* Use a single no-follow lookup per file during download ownership checks.

* Reuse one validated subscription catalog for refresh preflight and publication.

* Validate stored download filename patterns before reading episodes.

* Use the same case-insensitive podcast selection for `pdcst episodes` and
  `pdcst download`, preferring an exact title and refusing ambiguous matches.

* Report a missing podcast as a CLI error from `pdcst episodes`. An existing
  subscription with no episodes still succeeds with empty output.

* Check the audio deadline after opening the stage and setting up progress,
  before reading any response body bytes.

* Coalesce audio progress updates during streaming and display the exact byte
  count at the end of the stream.

* Preserve the original replacement failure if removing the stage also fails,
  and skip stage removal once its name has been consumed by replacement.

* Refuse metadata reads whose byte count differs from the admitted file size,
  even when the bytes form valid JSON.

* Fold each title once when looking for a unique match, and stop at the first
  substring match when uniqueness is not required.

* Release the subscription lock before transfer when a legacy download reloads
  a directory already saved by another command.

* Reject empty or non-string feed URLs, episode GUIDs and enclosure URLs in
  stored metadata before refreshing either store.

* Check retained audio filenames in the held episode directory without following
  symlinks during subscription refresh.

* Refuse nonregular replacement destinations, including symlinks, and preserve
  existing regular-file permissions.

* Save the resolved directory of a legacy subscription on its first successful
  download so future browsing and downloads use the same episode store. A
  reserved directory or one used by another feed is refused before the transfer.

# 2026-11-17 v0.13

Compatibility notes: `v0.12` was tagged but never published to PyPI, so this
release follows `0.11` there. Incompatible changes: Python 3.10 or newer is
required (3.9 is no longer supported); transfer callbacks must use
the new borrowed `directory_fd` keyword for stage access; `pdcst.download`
raises `typer.BadParameter` for download failures that were `ValueError`;
filename patterns with numbers above 255, the `c` integer type or string widths
starting with `0` are refused (edit them in `podcasts.json` or re-add the
podcast); Pydantic is bounded to 1.x; feeds without usable audio episodes and
malformed feed XML are refused.

* Escape control characters (CR/LF/TAB, C1 controls such as RI, DCS and OSC),
  line/paragraph separators and bidi overrides in feed titles printed by `add`,
  `podcasts` and `episodes` as visible `\uXXXX` text, so a feed cannot rewrite or
  hide terminal output. Stored titles and title matching are unchanged; library
  callers can use the new `pdcst.terminal_text()`.

* Admit final audio response Content-Type before staging. Refuse HTML/XML/JSON
  error documents and other unsupported declarations, preserving audio/metadata.
  Retain missing/blank and generic binary types for CDN compatibility; accept the
  supported audio types and MP4/Ogg containers, ignoring case and parameters.

* Follow audio redirects as streamed requests, closing discarded bodies unread.
  Keep the five-hop ceiling and one elapsed deadline across the chain, and bound
  each request timeout by the remaining time. Preserve HTTPX URL/header rules.

* Admit `.feed-locks` relative to the held subscription root without following
  symlinks, acquire hashed locks through that descriptor, and recheck directory
  identities after waiting and before publication. Refuse aliases/replacements
  without redirecting locks or fetching through invalid lock authority.

* Bind subscription metadata reads/writes and paired refresh backups, intents,
  publication, cleanup and rollback to held no-follow directories. Refuse changed
  root/ancestor identities before publication without touching replacement trees;
  browsing a missing root still creates nothing. The CLI resolves `PDCST_HOME`
  before admission so symlinked ancestors keep working, and admission errors name
  the storage root, episode or feed lock directory. Identity changes while a feed
  lock is held are no longer reported as lock acquisition failures. Refresh opens
  the episode directory relative to the held root, so a root replaced during
  admission receives no directories, locks, backups or intents; an episode path
  outside the admitted root (such as a retargeted `PDCST_HOME`) is refused;
  relative library roots are compared as absolute paths.

* Refuse unsolicited partial audio responses (including Content-Range on HTTP
  200) before staging. Preserve existing audio/metadata for a full-response retry.
* Compare feed Content-Length against its byte ceiling as normalized decimal
  text, refusing huge values with a bounded FeedError and accepting leading zeros.

* Bound unowned audio destination scans to a shared 10,000-entry/one-second
  active scan budget across admission and publication. Admission may use at
  most half, so folders that cannot also pass the publication recheck are
  refused before transfer. Refuse incomplete ownership checks explicitly,
  preserving metadata/audio and releasing locks.

* Anchor downloads (claims, stages, metadata, intents, publication and rollback)
  to no-follow directory descriptors. Refuse replaced directory components
  before commit, preserving old JSON/audio without touching replacement trees.
  Ancestors with only search permission are admitted search-only where
  supported; symlinked components and access/creation failures are reported
  separately from identity changes. Transfer callbacks now receive a borrowed
  `directory_fd` keyword and must use it for stage access; the built-in HTTP
  transfer supports this contract.

* Reserve subscription directory components for metadata, intents, recovery files
  and feed/download locks, including case variants and resolved aliases; reject
  explicit control paths before creating locks or fetching the feed.

* Preflight decoded/repaired XML before feedparser entry materialization, bounding
  depth, elements, entries, links and attributes/namespace declarations; reject
  DOCTYPE declarations before entity expansion and extend elapsed checks through parsing/traversal.

* Report committed audio/paired-metadata publications with intent-retirement
  failures as successful with recovery cleanup pending; preserve matching data
  and remaining backups, name recovery actions, and avoid repeat transfers.

* Fence metadata reads with a post-read publication-intent check; wait/recheck
  and reread under the owner lock rather than accepting overlapping bytes.

* Preflight generated filenames across incoming and retained episodes, refusing
  Unicode/case-equivalent collisions before publishing either metadata store.

* Keep GUID indices stable across rolling/reordered feeds, allocate new indices
  after the retained maximum, and count the full retained episode inventory.
  Repair duplicate indices left by earlier releases on refresh.

* Require regular, non-symlink owned audio destinations before transfer and
  publication; refuse changed generations without moving special entries.
* Independently admit completed transfer stages through a bounded, nonempty
  regular descriptor and matching named generation before audio publication.
  Recheck at publication, copy permissions through the descriptor, and preserve
  previous audio/metadata on callback contract violations. Never traverse or
  remove a directory substituted for a stage.

* Reject metadata changed in place during reads while preserving coherent atomic
  replacement reads.
* Require strict positive stored episode indices and nonnegative integer counts.
* Persist refresh/audio publication intents before replacing generations; refuse
  unresolved publications after interruption and document manual pair recovery.
  Readers and other feeds that see a marker wait for its owning store lock and
  re-check, so an in-progress publication delays them instead of failing them.
  A busy or unusable lock during that wait raises `StoreReadError` naming the
  marker (the `StoreWriteError` is its `__cause__`).
* Retain both metadata backups when a refresh has uncertain publication durability.
* Retain selected enclosure media types across storage and use supported MIME
  extensions for extensionless/unrecognized URLs, preserving recognized suffixes
  and legacy records.
* Cover killed download owners and successor metadata/target revalidation with
  real CLI subprocesses and synthetic transfers.

* Report feed transport failures with private HTTP/timeout categories and no raw
  exception cause/context, including for library callers and formatted tracebacks.
* Refuse malformed/truncated feed XML before admitting partial episodes; retain
  tolerance for wrong MIME types, successfully repaired encoding declarations and
  recoverable entity errors (bare `&`, HTML entities) in documents that are
  otherwise well-formed under a strict re-parse.

* Bound advisory lock contention to 30 seconds per acquisition, configurable with
  `PDCST_LOCK_WAIT_SECONDS`; report busy/retry errors and close interrupted waits.
* Compare audio Content-Length against the byte budget before integer conversion,
  accepting leading zeros and refusing huge lengths with a private DownloadError.

* Refuse duplicate JSON object members at every nesting level before validating
  metadata, using private store-read errors and retaining the original bytes.
* Restrict replacement staging files to 0600 before writing payload, restoring
  existing or umask-filtered new-file permissions only for publication.

* Bound filename formatting width/precision before expansion and reject basenames
  over 255 UTF-8 bytes, retaining decimal index zero padding and standard
  fill/alignment, sign and grouping syntax. Newly refused: numbers above 255,
  the `c` integer type and string widths starting with `0` (which zero-fill on
  the right); edit such stored patterns in `podcasts.json` or re-add the podcast.
* Index normalized subscription directory ownership once under the writer lock
  so colliding-title suffix selection uses linear path-resolution work.

* Repair the pre-commit configuration: Flake8 now comes from its GitHub
  repository (the GitLab URL is gone), isort moves to the PyCQA repository, and
  all hooks are bumped to releases that install on current Python. Black's
  current style is applied to the sources and tests.

* Sync parent directories after replacement and before retiring previous audio;
  report post-replacement sync failures as uncertain durability while keeping
  visible audio/metadata coherent and retaining previous audio for inspection.
* Reject empty successful audio responses before publication, preserving prior
  files and download links.

* Refuse metadata symlinks without touching their targets. Admit only regular,
  stable no-follow descriptors for metadata, download and feed advisory locks;
  cover FIFO/link refusal and actual two-process serialization.

* Restore the previous episode generation if subscription publication fails;
  retain recovery generations when compensation also fails. A refresh whose
  episode directory sync fails but is fully rolled back reports a rolled-back
  write failure instead of a publication; the restored file keeps its original
  permissions, and a failed rollback-copy write leaves no recovery file.
* Report a directory-sync failure of the internal download stage as an ordinary
  download failure; nothing is published or reported as published.
* Refuse NFC/case-equivalent cross-feed directory ownership on every host.

* Keep successful downloads successful when previous-backup retirement fails;
  report the retained backup with a bounded cleanup warning.
* Preserve the initiating publication error when audio rollback also fails;
  retain both audio versions, report their recovery paths, and avoid overwriting
  completed bytes during incomplete restoration.

* Close the temporary descriptor when stream creation fails; cover atomic storage
  publication and cleanup with binary/text fault and interruption tests.
* Drop unusable refresh audio associations, including symlinks, loops, reserved
  names and conflicting filename/file ownership, while retaining all audio bytes.

* Require unique download title selections, prefer unique exact titles, and reject
  empty or ambiguous identifiers before any transfer or metadata write.
* Enforce the 16 MiB read ceiling on encoded metadata writes; preflight
  subscription size before episode import to preserve associations on refusal.

* Allow help and empty browsing before the data root exists; create it only for
  writing operations and report a configured file root as a concise CLI error.
  Report add's storage-creation/update filesystem failures without raw exceptions.
* Handle private categorized store-read errors in all commands, refusing writes
  against unreadable existing metadata. Handle filename-pattern errors in download.

* Bound regular metadata reads to 16 MiB and report private, categorized read errors.
* Restore prior audio on metadata publication failure and retain completed staging
  bytes for recovery; allow retry without manually moving the final destination.
* Validate filename template fields and format syntax before publication.

* Reload browse reads and create default repositories per call so subscriptions
  and updates from cooperating writers are visible without restarting.
* Report expected audio HTTP, transport and budget failures as private, bounded
  CLI errors, preserving old audio, metadata and completed-audio recovery behavior.
  The transfer helper raises DownloadError (a ValueError); the command function
  pdcst.download now converts these to typer.BadParameter, including budget errors
  previously exposed as ValueError.

* Refuse duplicate feed, incoming and stored identities before publication,
  including identical duplicates; preserve old JSON and audio on refusal.
* Serialize same-feed acquisition through publication with stable per-feed locks,
  allowing different feeds to acquire independently.

* Claim download destinations by episode GUID, refusing cross-episode collisions,
  unowned files, symlinks and repository filenames before transfer/publication.
  Ignore unsafe sibling associations, including symlink loops, when checking ownership.
* Commit only download associations against the current enclosure URL, preserving
  refreshed feed metadata and retaining completed conflicting audio for recovery.
  Drop old download associations when a feed changes the enclosure URL.

* Cover the registered subscription and episode browsing commands with isolated,
  offline CLI tests for output, show selection, podcast association and unchanged
  stored metadata; document their silent empty/no-match behavior.
* Preserve valid local download associations when refreshing subscriptions.
* Assign separate directories to distinct feeds with colliding titles and reject
  explicit cross-feed directory reuse.
* Report unmatched download selections as CLI errors; match titles case insensitively.
* Fetch feed bytes with status, size, elapsed-time and redirect bounds while
  preserving relative enclosures and HTTP date metadata.

* Accept feeds without HTTP Last-Modified timestamps. Prefer channel update/publication
  dates, then HTTP Last-Modified, then the newest usable episode date.
* Store feed and episode dates in UTC; interpret legacy naive stored dates as UTC.
* Bound the Pydantic dependency to the compatible 1.x API.
* Select supported audio enclosures, with a URL-extension fallback for untyped audio.
  Warn when unusable entries are skipped and reject feeds without usable episodes.
* Preserve existing subscription directories when sanitizing new feed names.
* Preserve file modes on atomic replacement and honor umask for new files.
* Contain feed-derived paths and validate directory and filename options.
* Publish successful complete HTTP downloads atomically; bound redirects.
* Lock JSON read-modify-write operations and atomically replace metadata.

# 2022-02-10 v0.12

* No pop of feed in Podcast.from_dict
* Some documentation updates

# 2022-02-09 v.011

* Improved name pattern for podcast episode audio files
* Some more tests
