feat(api): add support for plugins and plugin marketplaces outside beta

The beta plugins methods and commands no longer send the
ce-plugins-2026-09-01 beta header, which the API no longer needs.

In the SDK libraries, for beta callers: the errors and details types for
plugin_name_taken, registration_pending, scan_failed, scan_pending,
skill_name_taken and unsupported_charset lose their Beta prefix and move out of
the beta namespace. Plugin types that were nested under each use are now shared
named types. An installation setting's target no longer has an
organization_member variant. Names for the gitlab
marketplace source and the cli component type now follow each language's
spelling of GitLab and CLI.

content_scan.reason is now an enum, and its values change from kebab-case to
snake_case: credential-exposure becomes credential_exposure. Code that
compares the old strings stops matching, with no error.

In the SDK libraries and the CLI, the beta method and command that write a
plugin's installation setting are renamed from set to update, the name they
have outside beta.

Names with the word sha now follow each language's spelling of SHA: commit_sha
and last_sync_read_sha on plugin marketplaces, and sha on the beta Managed
Agents commit checkout.
