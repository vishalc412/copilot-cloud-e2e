---
id: lld/web-frontend/static__js__app.coffee
kind: module
component: web-frontend
source: static/js/app.coffee
summary: CoffeeScript monitor routing, telemetry processing and host controls
calls: [route:GET api/config, route:GET api/check_update, route:GET api/self_update, route:GET api/self_restart]
---

# app.coffee

Source file: `static/js/app.coffee`

| | |
| --- | --- |
| Component | `web-frontend` |
| Lines | 429 |
| Role | Defines AngularJS routes, telemetry display logic and monitor controllers (`static/js/app.coffee:1-18`, `static/js/app.coffee:51-429`). |
| Dependencies | AngularJS `ngRoute`, Moment, Socket.IO, jQuery, UAParser and optional activity detector (`static/js/app.coffee:1`, `static/js/app.coffee:76-78`, `static/js/app.coffee:259-261`, `static/js/app.coffee:280-285`, `static/js/app.coffee:301-309`, `static/js/app.coffee:359-370`). |
| State | Root scope stores configuration, socket, connection status and clients; host scope selects a host and tracks its updates (`static/js/app.coffee:298-311`, `static/js/app.coffee:352-357`, `static/js/app.coffee:393-428`). |

## Summary

The file registers the home and host routes, fetches configuration, subscribes to live messages and enriches telemetry for display. It also exposes server update and restart actions and manages full-status subscriptions on the host screen (`static/js/app.coffee:3-13`, `static/js/app.coffee:52-157`, `static/js/app.coffee:208-252`, `static/js/app.coffee:254-384`, `static/js/app.coffee:393-429`).

## Index

| Symbol | Role | Evidence |
| --- | --- | --- |
| `parse_error_response`, `human_size`, `percent_level` | Error and display formatting | `static/js/app.coffee:20-49` |
| `process_info_message`, `process_status_message`, `process_full_status_message` | Annotate host telemetry | `static/js/app.coffee:52-157` |
| `process_proccess_info`, `format_cpu_time` | Format process metrics | `static/js/app.coffee:159-189` |
| `handle_update_result_message`, `update_uptime` | Result and uptime state | `static/js/app.coffee:192-204` |
| `server_update`, `server_restart`, `init` | Server controls and socket lifecycle | `static/js/app.coffee:208-370` |
| `HomeController`, `HostController` | Home and host views | `static/js/app.coffee:387-429` |

## Call graph

Named application functions and their direct calls are shown; anonymous callbacks and library calls are omitted.

```mermaid
flowchart LR
  root["RootController"]
  init["init"]
  err["parse_error_response"]
  info["process_info_message"]
  status["process_status_message"]
  full["process_full_status_message"]
  proc["process_proccess_info"]
  cpu["format_cpu_time"]
  size["human_size"]
  level["percent_level"]
  result["handle_update_result_message"]
  uptime["update_uptime"]
  root -->|"configuration response"| init
  root -->|"configuration error"| err
  init -->|"info event"| info
  init -->|"status event"| status
  init -->|"full status event"| full
  init -->|"update result event"| result
  init -->|"interval"| uptime
  info -->|"format sizes"| size
  status -->|"classify percentages"| level
  full -->|"format sizes"| size
  full -->|"classify partitions"| level
  full -->|"format processes"| proc
  proc -->|"format CPU time"| cpu
  proc -->|"format sizes"| size
```

## Functions and methods

### `parse_error_response(response)`

Source: `static/js/app.coffee:20-26`

**Steps**
1. Return truthy object data; otherwise return `Connection Aborted!` for status -1, or a status/statusText message and the data as detail (`static/js/app.coffee:21-26`).

**Pseudo-code**
```text
if data is a truthy object: return it
if status is -1: return connection-aborted message
return status message and data detail
```

Called on configuration failure (`static/js/app.coffee:378-382`).

### `human_size(size)`

Source: `static/js/app.coffee:28-40`

**Steps**
1. Return `N/A` for undefined or null; otherwise divide by 1024 while size is at least 1000 and a larger unit through TB exists (`static/js/app.coffee:29-35`).
2. Round below one to two decimals, otherwise to one, and append the selected unit (`static/js/app.coffee:36-40`).

**Pseudo-code**
```text
if size is missing: return N/A
while size >= 1000 and unit is not TB: divide by 1024 and advance unit
round and append the unit
```

Called by information, full-status and process formatting (`static/js/app.coffee:55`, `static/js/app.coffee:117-119`, `static/js/app.coffee:166-173`).

### `percent_level(percent)`

Source: `static/js/app.coffee:42-49`

**Steps**
1. Missing values yield `N/A`, values below 80 an empty string, values below 90 `warning`, and remaining values `danger` (`static/js/app.coffee:43-49`).

**Pseudo-code**
```text
if missing: N/A; else if below 80: empty; else if below 90: warning; else: danger
```

Called for disk, CPU and memory status and partitions (`static/js/app.coffee:90-111`, `static/js/app.coffee:131-134`).

### `process_info_message(info)`

Source: `static/js/app.coffee:52-85`

**Steps**
1. Return an error-bearing message unchanged; otherwise format total memory and disk totals, replacing missing system, boot and other disk objects with `N/A` totals (`static/js/app.coffee:53-70`).
2. Format optional swap, partition, GPU and NPU totals; derive boot-time display and uptime using Moment, then return the mutated object (`static/js/app.coffee:71-85`).

**Pseudo-code**
```text
if error: return info
format memory and disk totals and fill absent disk categories
format optional swap, partitions and accelerator totals
derive boot-time display and uptime; return info
```

Called by app-mode and local `info` handlers (`static/js/app.coffee:318-321`, `static/js/app.coffee:342-344`).

### `process_status_message(status)`

Source: `static/js/app.coffee:87-112`

**Steps**
1. Return error messages unchanged; for each system, boot and other disk add percentage text and severity, or replace a missing disk with `N/A` (`static/js/app.coffee:88-107`).
2. Add CPU and memory percentage text and severity and return the status (`static/js/app.coffee:108-112`).

**Pseudo-code**
```text
if error: return status
format disk percentages or fill N/A
format CPU and memory percentages and levels; return status
```

Called by app-mode and local `status` handlers (`static/js/app.coffee:322-325`, `static/js/app.coffee:345-347`).

### `process_full_status_message(status)`

Source: `static/js/app.coffee:114-157`

**Steps**
1. Return errors unchanged; format memory available, used and free, optional buffers/cache and their offsets. If swap exists, set `free_h` using `human_size` and `percent_h` to the percentage plus `%` (`static/js/app.coffee:115-130`).
2. Format disk partitions and user start times and process CPU and memory top-process lists (`static/js/app.coffee:131-140`).
3. Format optional GPU memory and processes. If power exists, set `usage_h` and `limit_h` to `Math.round(value / 100) / 10` plus `W`, and `percent` to `Math.round(usage / limit * 100)`; if performance is defined, set `performance_percent` to `performance * (-100 / 15) + 100` (`static/js/app.coffee:141-152`).
4. Format optional NPU memory and return the status (`static/js/app.coffee:153-157`).

**Pseudo-code**
```text
if error: return status
format memory and optional buffers, cache and swap
format partitions, users and top processes
format optional GPU devices and processes and NPU devices
return status
```

Called by app-mode and local `full_status` handlers (`static/js/app.coffee:326-329`, `static/js/app.coffee:348-350`).

### `process_proccess_info(info)`

Source: `static/js/app.coffee:159-173`

**Steps**
1. Format each CPU time; join a nonempty command line or use the name in brackets (`static/js/app.coffee:160-165`).
2. Format RSS and VMS and optional shared, GPU and NPU memory (`static/js/app.coffee:166-173`).

**Pseudo-code**
```text
format CPU times and choose command-line display
format RSS, VMS and optional shared, GPU and NPU memory
```

Called for top processes and GPU processes (`static/js/app.coffee:137-140`, `static/js/app.coffee:151-152`).

### `format_cpu_time(time)`

Source: `static/js/app.coffee:175-189`

**Steps**
1. Extract whole hours and minutes, conditionally prefix hours and zero-pad minutes and seconds; append seconds with two decimals (`static/js/app.coffee:176-189`).

**Pseudo-code**
```text
extract hours and minutes; append optional hours and zero-padded minutes and seconds
return formatted time
```

Called for each process CPU time (`static/js/app.coffee:160-161`).

### `handle_update_result_message(host, message)`

Source: `static/js/app.coffee:192-198`

**Steps**
1. Store the result and clear the updating flag. On success schedule clearing the result after 5000 ms; on failure leave it in place (`static/js/app.coffee:193-198`).

**Pseudo-code**
```text
store result and clear updating
if success: schedule result clearing after five seconds
```

Called by the app-mode `update_result` handler (`static/js/app.coffee:330-333`).

### `update_uptime()`

Source: `static/js/app.coffee:200-204`

**Steps**
1. Iterate configured groups and hosts and refresh uptime from the boot-time Moment when present (`static/js/app.coffee:201-204`).

**Pseudo-code**
```text
for each group and host: refresh uptime when boot-time moment exists
```

Scheduled every 30 seconds in `init` (`static/js/app.coffee:355-357`).

### `$scope.server_update()`

Source: `static/js/app.coffee:208-236`

**Steps**
1. Set updating and GET `api/check_update`; matching labels clear the flag and alert, while declining the update confirmation clears the flag and stops (`static/js/app.coffee:209-218`).
2. Confirming triggers GET `api/self_update`; success clears the flag, alerts and reloads. Failure clears it, follows a 401 redirect URL when present, logs and alerts an error value if present (`static/js/app.coffee:219-229`).
3. Check failure clears the flag, redirects and returns for a 401 with redirect URL, otherwise alerts a supplied error (`static/js/app.coffee:230-236`).

**Pseudo-code**
```text
set updating and fetch labels
if equal: clear and alert; else if confirmation declined: clear and stop
otherwise request update; clear and alert/reload on success
on failure clear, optionally redirect and alert
```

### `$scope.server_restart()`

Source: `static/js/app.coffee:238-252`

**Steps**
1. Stop if confirmation is declined; otherwise set restarting and GET `api/self_restart` (`static/js/app.coffee:239-241`).
2. Success clears the flag, alerts and reloads; failure clears it, redirects on 401 with a redirect URL, otherwise logs and alerts a supplied error (`static/js/app.coffee:242-252`).

**Pseudo-code**
```text
if not confirmed: return
set restarting and request restart
clear flag; alert and reload on success, otherwise redirect or report error
```

### `init(raw_config)`

Source: `static/js/app.coffee:254-370`

**Steps**
1. Copy the configuration, derive the site title and open Socket.IO at the current pathname plus `socket.io` with ten reconnection attempts (`static/js/app.coffee:255-262`).
2. On `connect`, clear `loading_websocket` and set `init_success` true. On `connect_error` or `connect_timeout`, clear loading and set `init_error.msg` respectively to `WebSocket: connection error` or `WebSocket: connection timeout`; on `pong`, set `ping` to latency (`static/js/app.coffee:263-279`).
3. Hide the reconnect dimmer on reconnection; on an attempt show it and refetch `api/config`, reloading if different and handling a supplied error or 401 redirect. Mark reconnect failure (`static/js/app.coffee:280-297`).
4. Store clients, parse each available user-agent into browser, device, engine, OS and CPU and count clients (`static/js/app.coffee:298-311`).
5. In app mode map host names and dispatch keyed `info`, `status`, `full_status` and `update_result` messages. An unknown name has no guard: accessing its properties, including in the update-result helper, throws (inferred: `host_map[name]` is undefined for an unconfigured name) (`static/js/app.coffee:192-194`, `static/js/app.coffee:313-333`). Otherwise create a local host/group and dispatch the three telemetry messages directly (`static/js/app.coffee:334-350`).
6. Publish config and socket on scope, schedule uptime every 30 seconds and cancel the interval on destruction. If the optional activity detector exists, disconnect when idle and connected, and reconnect when active and disconnected (`static/js/app.coffee:352-370`).

**Pseudo-code**
```text
copy config; create socket and register connection and client callbacks
on reconnect attempt fetch configuration and reload if changed
if app mode: map hosts and dispatch keyed telemetry and results
else: create local host and dispatch telemetry
publish config/socket; schedule uptime; cancel interval on destroy
if activity detector exists: disconnect on idle and reconnect on activity
```

Called by the successful configuration request (`static/js/app.coffee:375-377`).

### `RootController`

Source: `static/js/app.coffee:51-385`

**Steps**
1. Define telemetry formatters and server controls, then initialize the loading state and GET `api/config` (`static/js/app.coffee:52-252`, `static/js/app.coffee:373-376`).
2. Initialize on success; on failure follow a 401 redirect URL or set a formatted error. Clear `loading_config` in the final callback (`static/js/app.coffee:376-384`).

**Pseudo-code**
```text
define helpers and actions; fetch configuration
on success initialize socket; on failure redirect or report error
finally clear loading flag
```

### `HomeController`

Source: `static/js/app.coffee:387-391`

**Steps**
1. Schedule adding the `active` class to `.init-box` after 100 ms (`static/js/app.coffee:388-390`).

**Pseudo-code**
```text
after 100 ms add active class to init box
```

The `/` route selects this controller (`static/js/app.coffee:6-8`).

### `HostController`

Source: `static/js/app.coffee:393-429`

**Steps**
1. Read `hid`, define a reconnect handler, and on destruction remove it, disable full status when socket and host exist, and clear host full status (`static/js/app.coffee:394-404`).
2. Once a socket appears, search host groups by name; redirect to `/404` if no host matches. Otherwise initialize the dropdown, enable full status and register the reconnect handler (`static/js/app.coffee:406-422`).
3. Its update action clears the selected host's result, marks it updating and emits `update` with its name if a host exists (`static/js/app.coffee:424-428`).

**Pseudo-code**
```text
read host id; install destroy and socket-watch handlers
when socket exists find host or redirect to 404
initialize dropdown; subscribe to full status and reconnect
on update action, if host exists, mark updating and emit update
on destroy disable full status and clear host status
```

The `/hosts/:hid` route selects this controller (`static/js/app.coffee:9-11`).

### `re_enable_full_status()`

Source: `static/js/app.coffee:396-397`

**Steps**
1. Emit `enable_full_status` with the selected host ID (`static/js/app.coffee:396-397`).

**Pseudo-code**
```text
emit enable_full_status with host_id
```

Registered as reconnect callback and removed on destruction (`static/js/app.coffee:399-402`, `static/js/app.coffee:421-422`).

### `$scope.update()`

Source: `static/js/app.coffee:424-428`

**Steps**
1. If a host is selected, clear its previous result, mark it updating, and emit `update` with its name; otherwise do nothing (`static/js/app.coffee:425-428`).

**Pseudo-code**
```text
if host exists: clear result, mark updating, emit update with host name
```

## Module-level code

The module registers `app` with `ngRoute`, disables HTML5 location mode, maps `/` and `/hosts/:hid` to templates and controllers, uses the 404 template as fallback, and registers an attribute footer directive (`static/js/app.coffee:1-18`).

## Screens

### Home screen `/`

The route loads `static/ui/home.html` and `HomeController`; the controller activates the initialization box after 100 ms (`static/js/app.coffee:6-8`, `static/js/app.coffee:387-390`).

### Host screen `/hosts/:hid`

The route loads `static/ui/host.html`; its controller selects the named host, requests full status over the socket, restores the subscription after reconnect, and exposes the host update action (`static/js/app.coffee:9-11`, `static/js/app.coffee:393-428`).

## Surprises

The size threshold is 1000 even though the divisor is 1024 (`static/js/app.coffee:33-35`). In the self-update failure callback a 401 redirect does not return before logging and checking the error value (`static/js/app.coffee:223-229`).

<!-- cites static/js/app.coffee@fb342138d6e7a6a1d9fa00303318437fa1b225c4 -->
