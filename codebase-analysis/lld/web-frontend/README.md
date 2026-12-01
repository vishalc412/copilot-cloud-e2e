---
id: lld/web-frontend/README
kind: component
component: web-frontend
summary: Browser interface for live host monitoring and update controls
calls: [route:GET api/config, route:GET api/check_update, route:GET api/self_update, route:GET api/self_restart]
---

# web-frontend

| | |
| --- | --- |
| Kind | Browser web application |
| Folders and files | `static/index.html`, `static/js/`, `static/ui/` and CSS assets (`static/index.html:12-25`). |
| Technology | AngularJS with `ngRoute`, CoffeeScript source and generated JavaScript; Socket.IO, Moment, jQuery and UAParser are loaded by the entry page (`static/js/app.coffee:1`, `static/js/app.js:1`, `static/index.html:15-23`). |
| Starts by | Server route `/` returns `index.html`, which starts `RootController` and loads the scripts (`app.py:90-93`, `static/index.html:2`, `static/index.html:15-23`). |
| Depth | deep |

## Responsibility

The component displays host information and status, subscribes to detailed status for a selected host, and provides update and restart controls (`static/ui/home.html:46-83`, `static/js/app.js:750-798`, `static/ui/footer.html:14-16`). The browser obtains configuration and live telemetry from the server rather than collecting host metrics itself (`static/js/app.js:582-615`, `static/js/app.js:690-693`). The component catalog records no static function-call relationships with other components; browser requests and socket interactions with `monitor-app` are evidenced separately below (`static/js/app.js:390-403`, `app.py:144-159`).

## Structure

The diagram shows the browser's entry, route controllers, templates, activity detector and server interaction; library internals are omitted.

```mermaid
flowchart TB
  index["static/index.html<br/>browser entry"]
  app["static/js/app.js<br/>routes and controllers"]
  detector["activity-detector.js<br/>idle detection"]
  home["static/ui/home.html<br/>host overview"]
  host["static/ui/host.html<br/>host detail"]
  footer["static/ui/footer.html<br/>server controls"]
  server["monitor-app<br/>configuration and socket handlers"]
  index -->|"loads scripts"| app
  index -->|"loads detector"| detector
  app -->|"initializes detector"| detector
  app -->|"route template"| home
  app -->|"route template"| host
  app -->|"footer directive"| footer
  app -->|"relative GET and Socket.IO"| server
```

| Element | Evidence |
| --- | --- |
| `index` -> `app`, `detector` | `static/index.html:22-23` |
| `app` -> `detector` | `static/js/app.js:668-685` |
| `app` -> `home`, `host` | `static/js/app.js:13-20` |
| `app` -> `footer` | `static/js/app.js:27-30` |
| `app` -> `server` | `static/js/app.js:472-475`, `static/js/app.js:690-693`, `app.py:96-105`, `app.py:184-185` |

## Modules

| Module page | Source file | Lines | Role | Main functions |
| --- | --- | --- | --- | --- |
| [app.js](static__js__app.js.md) | `static/js/app.js` | 804 | Runtime routes, controllers and telemetry formatting | `init`, `process_full_status_message`, `HostController` (`static/js/app.js:199-297`, `static/js/app.js:453-687`, `static/js/app.js:720-800`) |
| [app.coffee](static__js__app.coffee.md) | `static/js/app.coffee` | 429 | CoffeeScript definitions of frontend logic | `init`, `process_full_status_message`, `HostController` (`static/js/app.coffee:114-157`, `static/js/app.coffee:254-370`, `static/js/app.coffee:393-429`) |
| [activity-detector](activity-detector.md) | `static/js/activity-detector.js` | 154 | Activity/idle transitions | `setState`, `init`, `on`, `stop` (`static/js/activity-detector.js:67-76`, `static/js/activity-detector.js:96-144`) |

The entry also loads bundled libraries and screen templates (`static/index.html:15-23`, `static/js/app.js:13-29`).

## Public interface

| Interface | Kind | Consumer | Evidence |
| --- | --- | --- | --- |
| `/` | Browser route | Home view | `static/js/app.js:13-16` |
| `/hosts/:hid` | Browser route | Host detail view; home links to a host | `static/js/app.js:17-20`, `static/ui/home.html:52-58` |
| `window.activityDetector` | Browser function | `RootController.init` | `static/js/activity-detector.js:153-154`, `static/js/app.js:668-673` |
| `static/index.html` | Browser entry | `monitor-app` serves the file at `/` | `app.py:90-93`, `static/index.html:1-2` |

## Business rules

| # | Rule | Enforced in | Triggered by | Evidence |
| --- | --- | --- | --- | --- |
| R-01 | Missing percentages display `N/A`; values under 80 have no severity class, 80 to under 90 are `warning`, and 90 or above are `danger`. | `percent_level` | Status formatting | `static/js/app.js:68-79`, `static/js/app.js:192-195` |
| R-02 | Sizes advance units at 1000, divide by 1024, and stop at TB. | `human_size` | Telemetry formatting | `static/js/app.js:49-65` |
| R-03 | An unknown host route redirects to `/404`; known hosts enable full-status events and disable them on scope destruction. | `HostController` | Socket availability and leaving host view | `static/js/app.js:738-748`, `static/js/app.js:763-789` |
| R-04 | Server update and restart require a browser confirmation before their corresponding request; a matching update label does not request an update. | `server_update`, `server_restart` | User actions | `static/js/app.js:390-403`, `static/js/app.js:431-436` |
| R-05 | A successful host update result is cleared after five seconds, while an unsuccessful result is retained by this handler. | `handle_update_result_message` | Socket update result | `static/js/app.js:347-356` |
| R-06 | After five minutes of inactivity the configured detector disconnects a connected socket; activity reconnects a disconnected socket. | `init` and detector | Activity/idle transition | `static/js/app.js:668-685`, `static/js/activity-detector.js:67-70` |

## Data

| Store or file | Reads | Writes | Evidence |
| --- | --- | --- | --- |
| Angular scopes | Configuration, host telemetry and client records for rendering | Formatted telemetry, connection flags and update state in memory | `static/js/app.js:582-615`, `static/js/app.js:660-661`, `static/js/app.js:791-798` |
| `static/ui/*.html` | Route and footer templates | No file writes in the cited registration | `static/js/app.js:13-29` |

## Outbound calls

The component catalog lists no cross-component static function calls. The browser does make these requests to the `monitor-app` server:

| Target | Purpose | Protocol and scheme | Address from | Timeout, retry, fallback | Evidence |
| --- | --- | --- | --- | --- | --- |
| `monitor-app` `/api/config` | Fetch initial configuration and compare it on reconnect | Relative GET; scheme and port follow the page (assumed: browser URL resolution) | `api/config` | On reconnect, reload when config differs; on failure handle redirect or error | `static/js/app.js:515-535`, `static/js/app.js:690-702`, `app.py:96-105` |
| `monitor-app` `/api/check_update`, `/api/self_update` | Compare labels and request server update | Relative GET; scheme and port follow the page (assumed: browser URL resolution) | `api/check_update`, `api/self_update` | No explicit timeout or retry in these calls; failure clears flag and can redirect or alert | `static/js/app.js:390-429`, `app.py:144-159` |
| `monitor-app` `/api/self_restart` | Request server restart | Relative GET; scheme and port follow the page (assumed: browser URL resolution) | `api/self_restart` | No explicit timeout or retry in this call; failure clears flag and can redirect or alert | `static/js/app.js:431-451`, `app.py:177-181` |
| `monitor-app` Socket.IO | Receive telemetry and clients; subscribe to full status and request host update | Socket.IO; transport scheme and port are not specified in the call | Current pathname plus `socket.io` | Ten reconnection attempts; optional idle disconnect and active reconnect | `static/js/app.js:472-475`, `static/js/app.js:582-630`, `static/js/app.js:668-685`, `static/js/app.js:786-796`, `app.py:184-185`, `app.py:261-262` |

## Configuration read

| Key | Purpose | Default | Source | Evidence |
| --- | --- | --- | --- | --- |
| `site_name` | Construct page title | Not set in this function | `api/config` response | `static/js/app.js:469-470`, `static/js/app.js:690-693` |
| `mode`, `host_groups` | Select keyed remote hosts or synthesized local host | Non-`app` mode uses local host | `api/config` response | `static/js/app.js:564-580`, `static/js/app.js:633-640` |

## Errors and resilience

Configuration errors can redirect on 401 or populate `init_error`; socket connection errors and timeouts set explicit messages (`static/js/app.js:483-498`, `static/js/app.js:694-702`). Reconnection attempts show a dimmer and compare fresh configuration; failed reconnection sets a flag shown in the footer (`static/js/app.js:505-536`, `static/ui/footer.html:1-8`).

## Logging and monitoring

Update and restart failure callbacks log selected responses using `console.error`; the footer renders socket ping and client details (`static/js/app.js:408-415`, `static/js/app.js:441-449`, `static/ui/footer.html:14-16`, `static/ui/footer.html:19-38`).

## Tests

The component behavior described here is grounded in the browser code and templates; this page does not assert runtime verification.

## Surprises

The server restart route has no login decorator in the displayed handler, unlike the neighboring update routes (`app.py:144-145`, `app.py:157-158`, `app.py:177-181`). The client invokes it after a confirmation, which is not a server-side authorization check (`static/js/app.js:431-436`).

## For the whole-system pages

- Risk: the server restart handler shown at `/api/self_restart` is not decorated with `requires_login`, while the client exposes a restart control (`app.py:177-181`, `static/ui/footer.html:14`).
- Surprise: size formatting uses a 1000 threshold and a 1024 divisor (`static/js/app.js:55-59`).
- Glossary: `full_status` is the detailed socket status requested for the selected host and cleared when its view is destroyed (`static/js/app.js:738-748`, `static/js/app.js:786-789`).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites static/index.html@9aa2ad762e0f95e4083b9e16da838e5003e0f965 -->

<!-- cites static/js/activity-detector.js@09e16865e46c6a4aae9d447db34746a6f9f9c659 -->

<!-- cites static/js/app.coffee@fb342138d6e7a6a1d9fa00303318437fa1b225c4 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->

<!-- cites static/ui/footer.html@813d9c4d1f9f677b286dca6c8c019564e3083493 -->

<!-- cites static/ui/home.html@9a3f00ce3739e0506a0a1ac3fceabdeeea121a52 -->
