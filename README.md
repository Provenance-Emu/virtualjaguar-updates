# virtualjaguar-updates
Direct Sparkle and WinSparkle update assets and feeds for Virtual Jaguar

Only administrators may update main. The direct-updates environment is limited
to main. Keep the four private PEM secrets there and the public KEY variables
in sync with libretro/virtualjaguar-libretro. No personal token is required.

The publisher selects Release pushes for the current nightly-build or latest
stable tag, downloads their native packages only after the direct-ready
artifact appears, and publishes immutable releases. Native verification
precedes the atomic feed commit. A scheduled check handles one channel per
run. Use Publish desktop updates on main to retry with the same artifacts.
Never move or delete an immutable release.

The verification and staging scripts are copied from the source repository
at 1a4c8ea4. Review changes before updating these copies. The signing job
must never execute code downloaded from the source run.

Run python3 -m unittest and bash scripts/release/test-direct-assets.sh
with OpenSSL 3 to exercise selection and disposable-key signing.
