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
| [host.html](host.md) | `static/ui/host.html` | 649 | Host detail template | Telemetry, navigation and update button (`static/ui/host.html:18-77`, `static/ui/host.html:127-136`) |
| [404.html](404.md) | `static/ui/404.html` | 11 | Fallback template | Message and homepage link (`static/ui/404.html:1-11`) |
| [app.less](app.less.md) | `static/css/app.less` | 286 | LESS layout and metric styles | Colors and bars (`static/css/app.less:1-8`, `static/css/app.less:149-190`) |
| [app.css](app.css.md) | `static/css/app.css` | 255 | Loaded browser stylesheet | Metrics and bars (`static/css/app.css:22-46`, `static/css/app.css:126-185`) |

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
| R-01 | Missing percentages get the class name `N/A`; values under 80 have an empty class, 80 to under 90 are `warning`, and 90 or above are `danger`. Display text is separately formed by appending `%` to the percentage. | `percent_level` and `process_status_message` | Status formatting | `static/js/app.js:68-79`, `static/js/app.js:192-195`, `static/ui/home.html:64-65` |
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
| `monitor-app` `/api/check_update`, `/api/self_update` | Compare labels and request server update | Relative GET; scheme and port follow the page (assumed: browser URL resolution) | `api/check_update`, `api/self_update` | No explicit timeout or retry in these two call sites (inferred: neither call supplies timeout options or retries in the shown callbacks); failure clears flag and can redirect or alert | `static/js/app.js:390-429`, `app.py:144-159` |
| `monitor-app` `/api/self_restart` | Request server restart | Relative GET; scheme and port follow the page (assumed: browser URL resolution) | `api/self_restart` | No explicit timeout or retry at this call site (inferred: the call supplies no timeout options and its callbacks do not retry); failure clears flag and can redirect or alert | `static/js/app.js:431-451`, `app.py:177-181` |
| `monitor-app` Socket.IO | Receive telemetry and clients; subscribe to full status and request host update | Socket.IO; transport scheme and port are not specified in the call | Current pathname plus `socket.io` | Ten reconnection attempts; optional idle disconnect and active reconnect | `static/js/app.js:472-475`, `static/js/app.js:582-630`, `static/js/app.js:668-685`, `static/js/app.js:786-796`, `app.py:184-185`, `app.py:261-262` |

## Configuration read

| Key | Purpose | Default | Source | Evidence |
| --- | --- | --- | --- | --- |
| `site_name` | Construct page title | Not set in this function | `api/config` response | `static/js/app.js:469-470`, `static/js/app.js:690-693` |
| `mode`, `host_groups` | Select keyed remote hosts or synthesized local host | Non-`app` mode uses local host | `api/config` response | `static/js/app.js:564-580`, `static/js/app.js:633-640` |

## Errors and resilience

Configuration errors can redirect on 401 or populate `init_error`; socket connection errors and timeouts set explicit messages (`static/js/app.js:483-498`, `static/js/app.js:694-702`). Reconnection attempts show a dimmer and compare fresh configuration; failed reconnection sets a flag shown in the footer (`static/js/app.js:505-536`, `static/ui/footer.html:1-8`).

## Configuration flow

The sequence shows initial configuration and socket startup; reconnect handling is omitted.

```mermaid
sequenceDiagram
  autonumber
  actor Viewer as Monitor viewer
  participant Browser as Browser app
  participant Server as monitor-app
  Viewer->>Server: GET /
  Server-->>Browser: index page
  Browser->>Server: GET api/config
  alt configuration succeeds
    Server-->>Browser: configuration data
    Browser->>Server: connect Socket.IO
    alt socket connects
      Server-->>Browser: connect event
      Browser-->>Viewer: show initialized view
    else connection error or timeout
      Server-->>Browser: connection error or timeout
      Browser-->>Viewer: show initialization error
    end
  else configuration request fails
    Server-->>Browser: error response
    alt 401 with redirect URL
      Browser-->>Viewer: navigate to redirect URL
    else other failure
      Browser-->>Viewer: show formatted error
    end
  end
```

| Step | Evidence |
| --- | --- |
| Entry and config request | `app.py:90-105`, `static/index.html:2`, `static/js/app.js:688-702` |
| Socket startup and connection outcomes | `static/js/app.js:469-504`, `static/ui/home.html:1-20` |
| Configuration failure and redirect | `static/js/app.js:34-47`, `static/js/app.js:694-702` |

## Server update flow

The sequence covers the check-update action, confirmation and its error branches; host updates are separate socket events.

```mermaid
sequenceDiagram
  autonumber
  actor Viewer as Monitor viewer
  participant Browser as Browser app
  participant Server as monitor-app
  Viewer->>Browser: select check update
  Browser->>Server: GET api/check_update
  alt check succeeds and labels match
    Server-->>Browser: matching labels
    Browser-->>Viewer: already up to date alert
  else check succeeds and labels differ
    Server-->>Browser: different labels
    Browser-->>Viewer: request confirmation
    alt viewer confirms
      Viewer->>Browser: confirm update
      Browser->>Server: GET api/self_update
      alt update succeeds
        Server-->>Browser: success
        Browser-->>Viewer: alert then reload
      else update fails
        Server-->>Browser: failure
        Browser-->>Viewer: optionally redirect or alert error
      end
    else viewer declines
      Viewer->>Browser: cancel
      Browser-->>Viewer: clear updating flag
    end
  else check fails
    Server-->>Browser: failure
    Browser-->>Viewer: optionally redirect or alert error
  end
```

| Step | Evidence |
| --- | --- |
| Action and check | `static/ui/footer.html:15`, `static/js/app.js:390-399`, `app.py:144-154` |
| Confirmation and update result | `static/js/app.js:399-417`, `app.py:157-174` |
| Check failure | `static/js/app.js:419-429` |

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
- Assembly follow-up V-010: the shared component catalog lists 1760 lines, but the ten first-party `static/` files in the inventory total 2815 lines. Reconcile the catalog and its planning method during assembly; this component does not edit shared planning files. See [verification report](../../ledger/components/web-frontend/verification-report.md) and [revision log](../../ledger/components/web-frontend/revision-log.md).
- Assembly follow-up N-02: the shared coverage ledger still labels the `static/` entries unread, although component pages now document the relevant files. Update the shared ledger during assembly; this component cannot edit it.

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites static/css/app.css@dc3aefead820d23994cd889ca7842fb98e5b9c28 -->

<!-- cites static/css/app.less@552d41305489585ef4aabfb6d0f77354cdcf7938 -->

<!-- cites static/index.html@9aa2ad762e0f95e4083b9e16da838e5003e0f965 -->

<!-- cites static/js/activity-detector.js@09e16865e46c6a4aae9d447db34746a6f9f9c659 -->

<!-- cites static/js/app.coffee@fb342138d6e7a6a1d9fa00303318437fa1b225c4 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->

<!-- cites static/ui/404.html@8f175f2b243112f4184d622d0f42fce2567a2cd5 -->

<!-- cites static/ui/footer.html@813d9c4d1f9f677b286dca6c8c019564e3083493 -->

<!-- cites static/ui/home.html@9a3f00ce3739e0506a0a1ac3fceabdeeea121a52 -->

<!-- cites static/ui/host.html@85507eba23e1e28ff402f39da05ae995a2d879c8 -->
