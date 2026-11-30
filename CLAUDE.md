# imio.omnia.core

Plone 6 add-on providing the foundational infrastructure for "Omnia" — iMio's AI-assisted features in Plone. This package provides settings management, a shared control panel, action menus, extensibility interfaces, and branding assets. Other `imio.omnia.*` packages extend it.

## Project layout

```
src/imio/omnia/core/
├── browser/
│   ├── controlpanel.py          # @@omnia-ai-settings registry form + tabbed wrapper
│   ├── menu.py                  # "AI assistant" content menu + action providers
│   ├── controlpanel_layout.pt   # Tabbed control panel page template
│   ├── static/                  # Omnia SVG icons + control panel JS
│   ├── overrides/               # z3c.jbot template overrides
│   └── configure.zcml           # Browser layer, views, menu, adapter registrations
├── profiles/
│   ├── default/                 # GenericSetup install profile
│   │   ├── actions.xml          # omnia_controlpanel_tabs + omnia_actions categories
│   │   ├── controlpanel.xml     # @@omnia-ai-settings configlet
│   │   └── registry/main.xml   # Icon registry entries
│   └── uninstall/               # GenericSetup uninstall profile
├── locales/                     # i18n (en, fr)
├── tests/                       # test_setup.py — install/uninstall tests
├── interfaces.py                # IImioOmniaCoreLayer, IImioOmniaControlPanelFieldProvider, IOmniaActionsProvider, IOrganizationIDProvider
├── services.py                  # IOmniaCoreAPIService, IOmniaOpenAIService, OrganizationIDProvider
├── settings.py                  # Env var → registry sync on startup (IDatabaseOpenedWithRoot)
├── oauth.py                     # OAuth 2.0 client (authlib-on-httpx2 port) + process-level shared client
├── upgrades.py                  # GenericSetup upgrade steps
├── testing.py                   # IMIO_OMNIA_CORE_*_TESTING fixtures
├── setuphandlers.py             # HiddenProfiles, post_install, uninstall hooks
├── configure.zcml               # Root ZCML — profiles, permissions, browser include
└── permissions.zcml             # Permission definitions (currently empty)
```

## Development

This package is developed inside the parent `imio.omnia` buildout. From the buildout root (`../../..`):

```bash
bin/buildout                    # Install all develop eggs
bin/instance fg                 # Start Plone on port 8080 (admin:admin)
```

### Running tests

From this package directory:

```bash
tox -e py312-Plone61            # Run tests against Plone 6.1
tox -l                          # List all test environments
```

Or via the parent buildout:

```bash
../../bin/test -s imio.omnia.core
```

### Code quality

```bash
tox -e black-check              # Check formatting
tox -e black-enforce            # Apply formatting
tox -e py312-lint               # isort + flake8
tox -e isort-apply              # Fix import order
```

## Code style

- Formatter: **Black** (line length 120)
- Import sorting: **isort** with `profile = plone`
- Linter: **flake8** (ignores: W503, C812, E501, T001, C813, C101)
- i18n domain: `imio.omnia.core` — use `from imio.omnia.core import _` for message strings

## Key extension points

- **IOrganizationIDProvider**: Adapter on `(context,)` that returns the organization ID string. Default reads from registry. Subpackages register more specific adapters (on narrower content type interfaces) to resolve the org ID from the content hierarchy.
- **IOmniaActionsProvider**: Register a utility implementing this interface to inject custom menu actions into the "AI assistant" content menu. Actions are collected via `getAllUtilitiesRegisteredFor(IOmniaActionsProvider)` in `menu.py`.
- **omnia_controlpanel_tabs**: Add portal_actions in this category to register new tabs in the shared Omnia control panel. Each tab links to a separate `@@view`.
- **omnia_actions**: Add portal_actions in this category to register actions in the "AI assistant" content menu.
- **IImioOmniaControlPanelFieldProvider**: Form field provider interface for extending the control panel schema.

## Registry settings

Stored under `imio.omnia.core.browser.controlpanel.IOmniaCoreSettings`:

- `core_api_url` — Omnia Core API URL
- `openai_api_url` — OpenAI API URL
- `application_id` — Application ID
- `organization_id` — Organization ID
- `core_auth_type` — Omnia Core API authentication (none/oauth2)
- `openai_auth_type` — OpenAI gateway authentication (none/api_key/oauth2)
- `oauth_grant_type` — OAuth 2.0 grant type (password / client_credentials)
- `oauth_client_id` — OAuth 2.0 client ID
- `oauth_client_secret` — OAuth 2.0 client secret
- `oauth_token_url` — OAuth 2.0 token endpoint URL
- `oauth_scope` — OAuth 2.0 scope
- `oauth_client_auth_method` — OAuth 2.0 client authentication method (client_secret_basic / client_secret_post)
- `oauth_username` — OAuth 2.0 username (service account, ROPC grant)
- `oauth_password` — OAuth 2.0 password (service account, ROPC grant)

## Services

Two HTTP client adapters wrapping the iMio Omnia APIs. Both are multi-adapters on `(context, request)`.

**OmniaCoreAPIService** (`IOmniaCoreAPIService`): wraps `/imio/omnia/core/v1/agents/` — text expansion, improvement, reduction, correction, translation, accessibility, title suggestion, meeting notes conversion, content categorization, metadata extraction. API spec: `/imio/omnia/core/openapi.json` on the iMio API gateway.

**OmniaOpenAIService** (`IOmniaOpenAIService`): OpenAI-compatible LLM gateway with `list_models()` and `chat_completions()` (supports streaming). The base URL comes from the `openai_api_url` registry setting.

Usage:
```python
from zope.component import getMultiAdapter
from imio.omnia.core.services import IOmniaCoreAPIService

service = getMultiAdapter((context, request), IOmniaCoreAPIService)
result = service.improve_text("Le projet va bien.")
```

Both services send `x-imio-application` (from registry) and `x-imio-municipality` (from `IOrganizationIDProvider` adapter) headers on every request.

Each service authenticates independently via its own registry field (`core_auth_type` for the Omnia Core API, `openai_auth_type` for the OpenAI gateway). When a service's scheme is `oauth2`, it authenticates with a Keycloak SSO-Apps Bearer token obtained by a process-level shared client (`oauth.py`, an authlib-on-httpx2 port, with eager token refresh under a lock); credentials are shared across services (one Keycloak client per application). The OpenAI service additionally enforces a leak guard: `openai_auth_type=oauth2` against a non-iMio-hosted `openai_api_url` raises `ValueError` rather than silently sending the SSO-Apps JWT to a third party. `openai_auth_type=api_key` sends the static `openai_api_key` instead; `none` sends no authentication for either service.

## Environment variables

Set via buildout `environment-vars` or shell. Written to the registry when the profile is installed (`post_install`) and on every startup via the `IDatabaseOpenedWithRoot` subscriber (requires `SITE_ID`). Both use `apply_env_to_registry`.

| Env var | Registry field |
|---------|---------------|
| `SITE_ID` | Target Plone site ID in ZODB |
| `OMNIA_CORE_API_URL` | `core_api_url` |
| `OMNIA_OPENAI_API_URL` | `openai_api_url` |
| `OMNIA_OPENAI_API_KEY` | `openai_api_key` |
| `OMNIA_APPLICATION_ID` | `application_id` |
| `OMNIA_ORGANIZATION_ID` | `organization_id` |
| `SSO_APPS_CLIENT_ID` | `oauth_client_id` |
| `SSO_APPS_CLIENT_SECRET` | `oauth_client_secret` |
| `SSO_APPS_URL` | `oauth_token_url` |
| `SSO_APPS_USER_USERNAME` | `oauth_username` |
| `SSO_APPS_USER_PASSWORD` | `oauth_password` |
| `OMNIA_MCP_URL` | `imio.omnia.assistant.browser.controlpanel.IOmniaAssistantSettings.mcp_url` |

An `ENV_MAPPING` key without a dot is an `IOmniaCoreSettings` field; a dotted
key is the full name of another package's record, skipped by
`apply_env_to_registry` when that record doesn't exist (package not installed).

The vocabulary-backed fields (`core_auth_type`, `openai_auth_type`,
`oauth_grant_type`, `oauth_client_auth_method`) are deliberately *not* in
`ENV_MAPPING`: they keep their schema defaults (`oauth2`, `password`,
`client_secret_basic`) and are changed in the control panel, so a deployment
typo cannot persist a value the `schema.Choice` field would reject.

## Architecture notes

- Auto-included in Plone via `z3c.autoinclude.plugin` entry point (target: `plone`).
- Browser layer `IImioOmniaCoreLayer` gates all views and overrides — only active when the add-on is installed.
- Namespace packages: `imio`, `imio.omnia` — shared across sibling packages (`imio.omnia.tinymce`, etc.).
