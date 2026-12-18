# FormAssembly API Scripts — API Call Reference

Every method in the scripts that makes an HTTP request to the FormAssembly API.

---

## Authentication (`auth.py`)

### `_do_authorization_flow()`
| | |
|---|---|
| **HTTP Method** | `POST` |
| **Endpoint** | `{BASE_URL}/oauth/access_token` |
| **Access Level** | User |
| **When called** | First-time authentication (interactive, one-time) |
| **POST Data** | `grant_type=authorization_code`, `type=web_server`, `client_id`, `client_secret`, `redirect_uri`, `code` |
| **Returns** | `{ "access_token": "...", "expires_in": ..., "scope": ..., "refresh_token": "..." }` |
| **Notes** | Requires the user to visit the OAuth URL in a browser first and paste back the authorization code. Tokens are saved to `token.json`. |

### `_refresh_access_token(refresh_token)`
| | |
|---|---|
| **HTTP Method** | `POST` |
| **Endpoint** | `{BASE_URL}/oauth/access_token` |
| **Access Level** | User |
| **When called** | Automatically when a cached token exists but needs renewal |
| **POST Data** | `grant_type=refresh_token`, `client_id`, `client_secret`, `refresh_token` |
| **Returns** | Same token JSON as above |
| **Notes** | Falls back to `_do_authorization_flow()` if the refresh fails. |

---

## Shared Client (`api_client.py`)

### `fa_get(path, params=None, admin=False)`
| | |
|---|---|
| **HTTP Method** | `GET` |
| **Endpoint** | `{BASE_URL}{path}.{format}` or `{BASE_URL}/admin{path}.{format}` |
| **Access Level** | Depends on `admin` flag |
| **When called** | Every API data request goes through this method |
| **Query Params** | `access_token` (always), plus any additional `params` passed in |
| **Notes** | This is the single gateway for all GET requests. All methods below call this. |

---

## Forms (`list_forms.py`)

### `fetch_forms(admin=False)`
| | |
|---|---|
| **Calls** | `fa_get("/api_v1/forms/index")` |
| **Full URL** | `GET {BASE_URL}/api_v1/forms/index.json?access_token=TOKEN` |
| **Admin URL** | `GET {BASE_URL}/admin/api_v1/forms/index.json?access_token=TOKEN` |
| **Access Level** | User (standard) or Admin (with `--admin` flag) |
| **API Calls Made** | **1** |
| **Returns** | `{"Forms": [{"Form": {"id", "name", "Aggregate_metadata": {"response_count", ...}}}]}` |
| **Used by** | `list_forms.py`, and internally by `list_connectors.py` and `list_responses.py` to get form IDs |

---

## Connectors (`list_connectors.py`)

### `fetch_forms()`
| | |
|---|---|
| **Calls** | `fa_get("/api_v1/forms/index")` |
| **Full URL** | `GET {BASE_URL}/api_v1/forms/index.json?access_token=TOKEN` |
| **Access Level** | User |
| **API Calls Made** | **1** |
| **Purpose** | Get all form IDs so we can loop through them for connectors |

### `fetch_connector_index(form_id)`
| | |
|---|---|
| **Calls** | `fa_get(f"/api_v1/connectors/index/{form_id}")` |
| **Full URL** | `GET {BASE_URL}/api_v1/connectors/index/{FORMID}.json?access_token=TOKEN` |
| **Access Level** | User |
| **API Calls Made** | **1 per form** |
| **Returns** | `{"Connectors": [{"Connector": {"id", "name", "form_id", "user_title", "status", "event", ...}}]}` |
| **Notes** | Called once for every form in the account. For 200 forms = 200 calls. |

### `fetch_connector_definition(connector_id)`
| | |
|---|---|
| **Calls** | `fa_get(f"/api_v1/connectors/view/{connector_id}", admin=True)` |
| **Full URL** | `GET {BASE_URL}/admin/api_v1/connectors/view/{CONNECTORID}.json?access_token=TOKEN` |
| **Access Level** | Admin |
| **API Calls Made** | **1 per connector** |
| **Returns** | Encoded connector definition (field mappings, credentials, service config) |
| **Notes** | Only called when `FA_CONNECTOR_DETAIL=full` or `--detail full`. Currently returns 404 on the `healthcareerfund.tfaforms.net` instance — may need FormAssembly support to confirm availability. |

#### Connector call summary

| Scenario | Total API Calls |
|---|---|
| `--detail list`, 200 forms | 1 (forms index) + 200 (connector index per form) = **201** |
| `--detail full`, 200 forms, ~50 connectors total | 1 + 200 + 50 (connector view per connector) = **251** |
| `--form 4741385 --detail list` | **1** (connector index for that form) |
| `--form 4741385 --detail full`, 5 connectors | 1 + 5 = **6** |

---

## Responses (`list_responses.py`)

### `fetch_forms_metadata()`
| | |
|---|---|
| **Calls** | `fa_get("/api_v1/forms/index")` |
| **Full URL** | `GET {BASE_URL}/api_v1/forms/index.json?access_token=TOKEN` |
| **Access Level** | User |
| **API Calls Made** | **1** |
| **Purpose** | Get all form IDs and their `Aggregate_metadata` (which includes `response_count`) |
| **Notes** | In `count` mode, this is the **only** call needed — no export endpoint is hit. |

### `fetch_response_export(form_id, extra_params=None)`
| | |
|---|---|
| **Calls** | `fa_get(f"/api_v1/responses/export/{form_id}", params=extra_params)` |
| **Full URL** | `GET {BASE_URL}/api_v1/responses/export/{FORMID}.json?access_token=TOKEN` |
| **Access Level** | User |
| **API Calls Made** | **1 per form** |
| **Optional Params** | `date_from`, `date_to`, `filter` (all), `page`, `page_size`, `response_ids`, `flag`, `unlock` |
| **Returns** | Full response data for the form |
| **Notes** | Called once for every form when exporting all. For 200 forms = 200 calls. |

#### Response call summary

| Scenario | Total API Calls |
|---|---|
| `--mode count` (all forms) | **1** (forms index only) |
| `--mode count --form 4741385` | **1** (forms index, filtered client-side) |
| `--mode export --form 4741385` | **1** (export for that form) |
| `--mode export` (all 200 forms) | 1 (forms index) + 200 (export per form) = **201** |

---

## Full API Endpoint Map

| Endpoint | HTTP | Access | Used By |
|---|---|---|---|
| `{BASE_URL}/oauth/access_token` | POST | User | `auth.py` — token exchange and refresh |
| `{BASE_URL}/api_v1/forms/index.{fmt}` | GET | User | `list_forms.py`, `list_connectors.py`, `list_responses.py` |
| `{BASE_URL}/admin/api_v1/forms/index.{fmt}` | GET | Admin | `list_forms.py --admin` |
| `{BASE_URL}/api_v1/connectors/index/{FORMID}.{fmt}` | GET | User | `list_connectors.py` |
| `{BASE_URL}/admin/api_v1/connectors/view/{CONNECTORID}.{fmt}` | GET | Admin | `list_connectors.py --detail full` |
| `{BASE_URL}/api_v1/responses/export/{FORMID}.{fmt}` | GET | User | `list_responses.py --mode export` |
