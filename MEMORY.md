# MEMORY

Fork of iluvdata/tplink_cloud for Home Assistant 2026.12 (python-kasa 0.13.0).
Library fork: eemitev/PyKasaCloud (see its MEMORY.md for the fake-cloud test).

- 2026-12-15: manifest requirement points at the library fork with a git URL in HA's
  fragment form, `git+https://github.com/eemitev/PyKasaCloud@<tag>#pykasacloud==<version>`.
  HA parses the fragment, so it can check the installed version and does not reinstall on
  every start (a PEP 508 `name @ url` requirement would be reinstalled every start).
  Installing it from HA was dry-run in the HA 2026.12.2 container: python-kasa stays at
  0.13.0; HA's `--upgrade` also bumps multidict, as it does for any custom integration.
- When bumping the library: tag the fork, then update both the tag and the version in
  `manifest.json`, and bump this integration's `version`.
- Checked in the HA 2026.12.2 container: every module imports with the forked library, and
  every HA helper it calls exists (device registry lookups, reauth/reload flows,
  OptionsFlowWithReload, DiscoveryKey). HA's tplink platforms only read
  `runtime_data.parent_coordinator` and call `async_on_unload`, which
  `TPLinkConfigEntrySkelaton` provides (its `async_on_unload` is a no-op upstream).
- Fixed upstream bugs: `config_flow.py` passed the config entry instead of its `entry_id`
  to `async_is_active_cloud_device`, and `coordinator.py` passed the config entry instead of
  `DOMAIN` to `async_entry_for_domain_unique_id`; both lookups could never match.
- Not yet tested against the real TP-Link cloud.
- Upstream pull requests: not opened.
