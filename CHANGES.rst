Changelog
=========


2.1 (unreleased)
----------------

- Fix deduce_metadata. API uses the file and file_url fields instead of 
  image_file and image_url.
  [boulch]


2.0 (2026-12-01)
----------------

- Support Python 3.14: add its classifier and test Plone 6.2 on it.
  [boulch]

- Drop Plone 6.1: the package supports Plone 6.2 and later. Remove the 6.1
  classifier, the 6.1 test environments and ``test_plone61.cfg``.
  ``buildout.cfg`` now extends ``test_plone62.cfg`` and ``requirements.txt``
  takes the content of ``requirements-6.2.txt``. The 6.1 GitHub jobs also
  failed: the Plone 6.1 constraints pin robotframework-browser 19.10.1, whose
  Playwright does not support Ubuntu 26.04 (``ubuntu-latest``).
  [boulch]

- Run the plone.meta ``circular`` and ``coverage`` GitHub jobs on Python 3.12.
  The shared workflows run tox on Python 3.11, and the tox environments
  without a ``pyXY`` factor took that Python, which ``python_requires``
  (>=3.12) refuses.
  [boulch]

- Document the plone.meta tox environments in ``DEVELOP.rst``.
  [boulch]

- Declare the packages the code imports in ``setup.py``.
  [boulch]

- Apply the plone.meta pre-commit hooks (pyupgrade, isort, black, zpretty).
  Remove an unused import and fix a typo in the uninstall profile
  description.
  [boulch]

- Configure the package with plone.meta: generated ``tox.ini``, pre-commit
  hooks, ``pyproject.toml`` and GitHub Actions workflows. The generated
  ``test-matrix.yml`` (Plone 6.1 and 6.2, Python 3.12 and 3.13) replaces the
  buildout-based ``plone-package-test-gha.yml`` workflow. Add the Python 3.13
  and Development Status classifiers, declare the license as
  ``GPL-2.0-only``.
  [boulch]

- Fill the settings from the environment variables (``OMNIA_OPENAI_API_URL``,
  ...) when the profile is installed, not only on Zope startup, so a new site
  gets them without a restart.
  [thomlamb]

- Fill imio.omnia.assistant's MCP servers URL (``mcp_url``) from
  ``OMNIA_MCP_URL``. ``ENV_MAPPING`` also takes the full name of a record of
  another package, skipped when that package isn't installed.
  [thomlamb]

- Format the code with black.
  [boulch]

- Fix ``test_sync_env_to_registry_ignores_vocabulary_fields``: the database is
  not opened when no env var is synced, so the connection is not closed.
  [boulch]

- Add a GitHub Actions workflow that runs the tests on Plone 6.2.
  [boulch]

- Use native namespace packages (PEP 420). Remove the ``pkg_resources``
  namespace declarations. Use ``importlib.resources`` in ``update_locale``.
  Add the Plone 6.2 classifier.
  [boulch]

- Add the missing imio.helpers dependency.
  [boulch]

- Add ``test_plone62.cfg`` and ``requirements-6.2.txt`` to test on Plone 6.2.
  [boulch]

- DELIBE-321: Add ``ocr_markdown`` and ``ocr_extractions`` to
  ``IOmniaCoreAPIService`` (Omnia Core OCR endpoints), with a default timeout
  of 330 seconds, and an optional per-call ``timeout`` to ``send``. The audit
  log ``input_len`` now includes the size of uploaded files.
  [aduchene]


1.3 (2026-10-09)
----------------

- Breaking: replace the custom HMAC Bearer token of ``@@omnia-openai-api`` by
  plone.protect's CSRF token (``X-CSRF-TOKEN`` header) and remove
  ``imio.omnia.core.tokens``.
  [chris-adam]


1.2 (2026-08-11)
----------------

- Set `Plone` as the default `SITE_ID` when not defined.
  [boulch]


1.1 (2026-08-03)
----------------

- Fix an instance startup crash loop: when every mapped environment variable
  already matched the registry, ``sync_env_to_registry`` left the connection
  joined to a transaction (silencing the fingerpointing audit log writes to
  the registry unconditionally) and ``ConnectionStateError`` aborted Zope
  startup.
  [duchenean]


1.0 (2026-08-03)
----------------

- DELIBE-289: Add configurable API timeout.
  [duchenean]
- OIA-241: Authenticate outbound Omnia API calls with Keycloak SSO-Apps
  OAuth 2.0 (ROPC / client credentials via authlib), configurable in the
  control panel, with credentials supplied by the cross-application
  ``SSO_APPS_*`` environment variables. OAuth 2.0 is the default scheme for
  both the Omnia Core API and the OpenAI gateway.
  [duchenean]
- DELIBE-322: Replace ``httpx`` with ``httpx2`` (maintained pydantic fork).
  [duchenean]
- Removed the unused Vite/React scaffold from ``browser/resources``.
  [duchenean]


1.0a2 (2026-04-03)
------------------

- Updated package description to better reflect its role as shared infrastructure.
  [duchenean]


1.0a1 (2026-04-03)
------------------

- Initial release.
  [duchenean]
- Added ``OmniaCoreAPIService`` multi-adapter wrapping the Omnia Core API
  (``/imio/omnia/core/v1/agents/``): expand, improve, reduce, correct,
  translate, make accessible, suggest titles, convert meeting notes,
  categorize content, and extract metadata.
  [duchenean]
- Added ``OmniaOpenAIService`` multi-adapter wrapping the OpenAI-compatible
  Omnia gateway (``/imio/omnia/openai/v1/``): model listing and chat
  completions with streaming SSE support.
  [duchenean]
- Added shared Omnia control panel (``@@omnia-ai-settings``) with tabbed
  navigation extensible via ``omnia_controlpanel_tabs`` portal actions.
  [duchenean]
- Added "AI assistant" content menu with dynamic action collection via
  ``IOmniaActionsProvider`` utilities.
  [duchenean]
- Added ``IOrganizationIDProvider`` adapter interface for context-aware
  organization ID resolution.
  [duchenean]
- Added environment variable to registry sync on Zope startup
  (``OMNIA_CORE_API_URL``, ``OMNIA_OPENAI_API_URL``, ``OMNIA_APPLICATION_ID``,
  ``OMNIA_ORGANIZATION_ID``).
  [duchenean]
- Added HMAC-signed token generation for securing browser-to-proxy
  communication.
  [duchenean]
- Added ``IImioOmniaControlPanelFieldProvider`` interface for extending the
  control panel schema from downstream packages.
  [duchenean]
- Added Omnia SVG branding icons.
  [duchenean]
- Added i18n support (en, fr).
  [duchenean]
