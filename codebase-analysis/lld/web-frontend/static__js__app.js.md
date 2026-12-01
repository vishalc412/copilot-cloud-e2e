---
id: lld/web-frontend/static__js__app.js
kind: module
component: web-frontend
source: static/js/app.js
summary: AngularJS monitor routing, live host state and update controls
calls: [route:GET api/config, route:GET api/check_update, route:GET api/self_update, route:GET api/self_restart]
---

# app.js

Source file: `static/js/app.js`

| | |
| --- | --- |
| Component | `web-frontend` |
| Lines | 804 |
| Role | Registers the monitor's routes, footer, controllers and presentation helpers (`static/js/app.js:5-30`, `static/js/app.js:81-800`). |
| Dependencies | AngularJS `ngRoute`, Socket.IO, Moment, UAParser, jQuery and an optional activity detector (`static/js/app.js:5-6`, `static/js/app.js:142-143`, `static/js/app.js:472-475`, `static/js/app.js:515-517`, `static/js/app.js:552-557`, `static/js/app.js:668-673`). |
| State | Controller scopes hold configuration, connection state, hosts, clients and operation flags; `init` owns the socket and uptime interval (`static/js/app.js:538-563`, `static/js/app.js:660-667`, `static/js/app.js:688-702`). |

## Summary

The generated JavaScript configures hash-based routing, formats telemetry for templates and initializes a socket after fetching configuration. In app mode socket messages are keyed by host; otherwise they update a synthesized local host. The host route subscribes to full status and permits an update request (`static/js/app.js:1-24`, `static/js/app.js:98-344`, `static/js/app.js:569-657`, `static/js/app.js:734-798`).

## Index

| Symbol | Role | Evidence |
| --- | --- | --- |
| `parse_error_response`, `human_size`, `percent_level` | Error and display formatting | `static/js/app.js:34-79` |
| `process_info_message`, `process_status_message`, `process_full_status_message` | Annotate incoming telemetry | `static/js/app.js:98-297` |
| `process_proccess_info`, `format_cpu_time` | Format process details | `static/js/app.js:299-345` |
| `handle_update_result_message`, `update_uptime` | Update transient result and uptime state | `static/js/app.js:347-388` |
| `server_update`, `server_restart`, `init` | Server controls and socket initialization | `static/js/app.js:390-687` |
| `HomeController`, `HostController` | Home animation and host detail interaction | `static/js/app.js:706-800` |

## Call graph

Named application functions and their direct calls are shown; anonymous event callbacks and library calls are omitted.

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

Source: `static/js/app.js:34-47`

**Steps**
1. Return `response.data` when it is a truthy object; otherwise return `Connection Aborted!` for status -1, or a status/statusText message and the original data as detail (`static/js/app.js:35-46`).

**Pseudo-code**
```text
if data is a truthy object: return data
if status is -1: return connection-aborted message
return status message and data detail
```

Called by configuration failure (`static/js/app.js:694-700`).

### `human_size(size)`

Source: `static/js/app.js:49-66`

**Steps**
1. Return `N/A` for undefined or null; otherwise select B through TB by dividing by 1024 while the value is at least 1000 and a larger unit exists (`static/js/app.js:51-59`).
2. Round values below one to two decimals, others to one, and append the selected unit (`static/js/app.js:60-65`).

**Pseudo-code**
```text
if size is missing: return N/A
while size >= 1000 and unit is not TB: divide by 1024 and advance unit
round to two decimals below one, otherwise one decimal; append unit
```

Called when formatting information, full status and processes (`static/js/app.js:115`, `static/js/app.js:227-229`, `static/js/app.js:313-322`).

### `percent_level(percent)`

Source: `static/js/app.js:68-79`

**Steps**
1. Missing values yield `N/A`; values below 80 yield an empty class, values below 90 yield `warning`, and remaining values yield `danger` (`static/js/app.js:69-78`).

**Pseudo-code**
```text
if missing: N/A; else if below 80: empty; else if below 90: warning; else: danger
```

Called for disk, CPU and memory status and partitions (`static/js/app.js:169-195`, `static/js/app.js:250-254`).

### `process_info_message(info)`

Source: `static/js/app.js:98-164`

**Steps**
1. Return an error-bearing message unchanged; otherwise add human-readable total memory and disk totals, substituting an `N/A` disk object for missing system, boot or other disks (`static/js/app.js:112-134`).
2. Format optional swap and partition totals, derive boot-time display and uptime using Moment, and format totals for optional GPU and NPU devices (`static/js/app.js:135-163`).

**Pseudo-code**
```text
if error: return info
format memory total
for system, boot and others: format total if present, else replace with N/A
if swap exists: format total
if partitions exist: format each partition total
derive boot-time display and uptime
if GPU exists: format each GPU memory total
if NPU exists: format each NPU memory total
return info
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `static/js/app.js:111-112` | if | `info.error` truthy | Return unchanged; otherwise format fields. |
| `static/js/app.js:115-120` | if/else | System disk present | Format its total; otherwise replace with `total_h: 'N/A'`. |
| `static/js/app.js:122-127` | if/else | Boot disk present | Format its total; otherwise replace with `total_h: 'N/A'`. |
| `static/js/app.js:129-134` | if/else | Other disks present | Format their total; otherwise replace with `total_h: 'N/A'`. |
| `static/js/app.js:136-137` | if | Swap present | Format its total; otherwise skip. |
| `static/js/app.js:139-141` | if/loop | Partitions present | Format each total; otherwise skip. |
| `static/js/app.js:149-151` | if/loop | GPU present | Format each device memory total; otherwise skip. |
| `static/js/app.js:156-158` | if/loop | NPU present | Format each device memory total; otherwise skip. |

**Output and side effects**: Returns the original error-bearing object unchanged or the same object with formatted totals, `boot_time_moment`, `boot_time_h` and `up_time` added (`static/js/app.js:111-163`).

**Errors**: There is no local exception handler; missing required nested fields or errors from formatting calls propagate (`static/js/app.js:111-163`).

Called for app-mode and local `info` events (`static/js/app.js:582-591`, `static/js/app.js:641-645`).

### `process_status_message(status)`

Source: `static/js/app.js:165-198`

**Steps**
1. Return error messages unchanged; for each system, boot and other disk, add percent text and severity or substitute `N/A` if absent (`static/js/app.js:166-191`).
2. Add percent text and severity for CPU and memory and return the mutated status (`static/js/app.js:192-197`).

**Pseudo-code**
```text
if error: return status
format existing disk percentages or fill N/A
format CPU and memory percentages and levels; return status
```

Called for app-mode and local `status` events (`static/js/app.js:594-603`, `static/js/app.js:647-651`).

### `process_full_status_message(status)`

Source: `static/js/app.js:199-297`

**Steps**
1. Return errors unchanged; format memory available, used and free, and optional buffers and cached values with their offsets. If swap exists, set `free_h` using `human_size` and `percent_h` to the percentage plus `%` (`static/js/app.js:224-249`).
2. Format each disk partition and user's session start; format CPU and memory top processes using `process_proccess_info` (`static/js/app.js:250-269`).
3. For each optional GPU format memory and each process. If power exists, set `usage_h` and `limit_h` to `Math.round(value / 100) / 10` plus `W`, and set `percent` to `Math.round(usage / limit * 100)`; if performance is defined, set `performance_percent` to `performance * (-100 / 15) + 100` (`static/js/app.js:270-287`).
4. Format memory for optional NPU devices, then return the modified status (`static/js/app.js:290-296`).

**Pseudo-code**
```text
if error: return status
format memory, optional buffers/cache and swap
format partitions, users and top processes
format optional GPU devices and processes and NPU devices
return status
```

Called for app-mode and local `full_status` events (`static/js/app.js:606-615`, `static/js/app.js:653-657`).

### `process_proccess_info(info)`

Source: `static/js/app.js:299-324`

**Steps**
1. Add formatted CPU times for each key; join a nonempty command line or use the process name in brackets (`static/js/app.js:303-312`).
2. Format RSS and VMS, optional shared memory, GPU memory and NPU memory. The last optional assignment is returned when NPU memory exists (`static/js/app.js:313-323`).

**Pseudo-code**
```text
format each CPU time
choose joined command line or bracketed name
format RSS, VMS and any shared, GPU and NPU memory
```

Called for top processes and GPU process lists (`static/js/app.js:259-269`, `static/js/app.js:283-287`).

### `format_cpu_time(time)`

Source: `static/js/app.js:325-346`

**Steps**
1. Extract whole hours and minutes, conditionally prefix hours and zero-pad minutes and seconds; append seconds to two decimal places (`static/js/app.js:329-345`).

**Pseudo-code**
```text
extract hours and minutes; append optional hours and zero-padded minutes and seconds
return the resulting string
```

Called for each process CPU time (`static/js/app.js:303-306`).

### `handle_update_result_message(host, message)`

Source: `static/js/app.js:347-357`

**Steps**
1. Set the host's result and clear its updating flag. On success schedule clearing the result after 5000 ms; on failure leave it in place (`static/js/app.js:349-356`).

**Pseudo-code**
```text
host.update_result = message; host.updating = false
if success: schedule result clearing after five seconds
```

Called from the app-mode `update_result` handler (`static/js/app.js:618-630`).

### `update_uptime()`

Source: `static/js/app.js:358-388`

**Steps**
1. Iterate configured groups and their hosts; for hosts with a boot-time Moment, replace uptime with `toNow(true)`, otherwise produce an undefined entry in the nested result array (`static/js/app.js:365-387`).

**Pseudo-code**
```text
for each group and host: refresh uptime when boot-time moment exists
return nested results
```

Scheduled every 30 seconds in `init` (`static/js/app.js:660-666`).

### `$scope.server_update()`

Source: `static/js/app.js:390-430`

**Steps**
1. Set the updating flag and GET `api/check_update`. Equal runtime and latest labels clear the flag and alert; otherwise a declined confirmation clears the flag and stops (`static/js/app.js:391-402`).
2. On confirmation GET `api/self_update`; success clears the flag, alerts and reloads. Failure clears it, follows a 401 redirect URL when present, logs that failure and alerts an error value when present (`static/js/app.js:403-417`).
3. A check failure clears the flag, redirects and returns for a 401 with redirect URL, otherwise alerts a supplied error (`static/js/app.js:419-429`).

**Pseudo-code**
```text
set updating; fetch labels
if equal: clear and alert; else if confirmation declined: clear and stop
otherwise request update; clear and alert/reload on success
on failure clear, optionally redirect and alert
```

### `$scope.server_restart()`

Source: `static/js/app.js:431-452`

**Steps**
1. Stop if confirmation is declined; otherwise set the restarting flag and GET `api/self_restart` (`static/js/app.js:432-436`).
2. Success clears the flag, alerts and reloads; failure clears it, redirects on 401 with a redirect URL, otherwise logs and alerts an error when present (`static/js/app.js:437-451`).

**Pseudo-code**
```text
if not confirmed: return
set restarting; request restart
clear flag; alert and reload on success, otherwise redirect or report error
```

### `init(raw_config)`

Source: `static/js/app.js:453-687`

**Steps**
1. Copy the configuration, derive the site title, open Socket.IO at the current pathname plus `socket.io` with ten reconnection attempts (`static/js/app.js:469-475`).
2. On `connect`, clear `loading_websocket` and set `init_success` true. On `connect_error` or `connect_timeout`, clear loading and set `init_error.msg` respectively to `WebSocket: connection error` or `WebSocket: connection timeout`; on `pong`, set `ping` to latency (`static/js/app.js:476-504`).
3. Hide the reconnect dimmer on reconnection; on an attempt show it and refetch `api/config`, reloading if it differs and handling a supplied error or 401 redirect; mark reconnect failure (`static/js/app.js:505-536`).
4. Record clients, parse each available user-agent into browser, device, engine, OS and CPU, and count clients (`static/js/app.js:538-563`).
5. In app mode build a name-to-host map and apply keyed `info`, `status`, `full_status`, and `update_result` messages to their corresponding hosts. An unknown name has no guard: accessing its properties, including in the update-result helper, throws (inferred: `host_map[name]` is undefined for an unconfigured name) (`static/js/app.js:347-350`, `static/js/app.js:564-630`). In the other mode create a local host/group and apply the three telemetry messages directly (`static/js/app.js:633-657`).
6. Publish the configuration and socket on scope, schedule uptime refresh every 30 seconds and cancel it on destruction. If the optional activity detector exists, disconnect when idle and connected, and reconnect when active and disconnected (`static/js/app.js:660-686`).

**Pseudo-code**
```text
copy config, set site title and loading flag; create socket
on connect clear loading and set success; on connection error or timeout set error
on pong save latency; on reconnect hide dimmer; on failure mark reconnect_failed
on reconnect attempt show dimmer and fetch api/config:
  if config differs reload; on failed response with data:
    if 401 and redirect_url, redirect; else if error, alert
on clients: for each client parse user agent if present, then count it
if mode is app:
  for each group and host map host by name
  for each info, status, full_status or update_result message entry:
    dispatch to mapped host (unknown name is unguarded)
else:
  create local host and group; dispatch three telemetry events to local host
publish config/socket; schedule uptime every 30 seconds; cancel on destroy
if activity detector exists:
  on idle disconnect if connected; on active connect if disconnected
  return registration of active handler
otherwise return undefined
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `static/js/app.js:476-490` | callback | Connect / connect error | Clear loading; set success / connection-error message. |
| `static/js/app.js:492-499` | callback | Connect timeout | Clear loading and set timeout message. |
| `static/js/app.js:507-520` | callback/if | Reconnect attempt, fetched configuration differs | Show dimmer, fetch config and reload if different; otherwise do not reload. Reconnect hides the dimmer. |
| `static/js/app.js:523-530` | error/if | Config fetch fails with response data | If status is 401 and `redirect_url` exists, redirect and return; otherwise alert `error` if present; without data or error do nothing. |
| `static/js/app.js:535-537` | callback | Reconnect failed | Set `reconnect_failed`. |
| `static/js/app.js:548-559` | loop/if | Each client / user agent present | Parse five user-agent fields when present and count each client. |
| `static/js/app.js:563` | if/else | Mode is `app` | Map configured hosts and register keyed callbacks; otherwise construct a local host/group and register local callbacks (`static/js/app.js:564-658`). |
| `static/js/app.js:566-571` | loops | Each host group and host | Map each host by name. |
| `static/js/app.js:581-583` | loop | Each keyed info entry | Process and assign host info. |
| `static/js/app.js:595-597` | loop | Each keyed status entry | Process and assign host status. |
| `static/js/app.js:609-611` | loop | Each keyed full-status entry | Process and assign host full status. |
| `static/js/app.js:623-626` | loop | Each keyed update-result entry | Pass mapped host and result to the helper. |
| `static/js/app.js:581-583` | error | Unknown host name | Unguarded property access throws; the other keyed callbacks also lack a host guard (`static/js/app.js:595-597`, `static/js/app.js:609-611`, `static/js/app.js:623-626`, `static/js/app.js:347-350`). |
| `static/js/app.js:668-669` | if | Activity detector exists | Install idle and active handlers; otherwise skip them. |
| `static/js/app.js:676-677` | if | Socket connected on idle | Disconnect; otherwise do nothing. |
| `static/js/app.js:682-683` | if | Socket disconnected on activity | Connect; otherwise do nothing. |

**Output and side effects**: Publishes copied config and socket on scope, registers callbacks and a 30-second interval, and returns the active-handler registration if the detector exists; otherwise it returns `undefined` (`static/js/app.js:660-687`).

**Errors**: Connection failure and timeout set scope errors; the reconnect config request handles a 401 redirect or an error message when supplied. Unknown mapped hosts can throw inside the event callbacks; no local catch is present (`static/js/app.js:483-499`, `static/js/app.js:517-533`, `static/js/app.js:581-626`).

Called by the successful configuration request (`static/js/app.js:690-693`).

### `HomeController`

Source: `static/js/app.js:706-718`

**Steps**
1. Schedule adding the `active` class to `.init-box` after 100 ms (`static/js/app.js:710-716`).

**Pseudo-code**
```text
after 100 ms add active class to init box
```

The `/` route selects this controller (`static/js/app.js:13-16`).

### `HostController`

Source: `static/js/app.js:720-800`

**Steps**
1. Read `hid`; define a reconnect handler that emits `enable_full_status`. On destruction remove that handler, emit `disable_full_status` when socket and host exist, and clear the host's full status (`static/js/app.js:731-749`).
2. When a socket appears, search configured host groups by name; redirect to `/404` when not found. Otherwise initialize the host switch, enable full status and register the reconnect handler (`static/js/app.js:750-789`).
3. Its `update` action clears the selected host's result, sets updating and emits `update` with the host name if a host exists (`static/js/app.js:791-798`).

**Pseudo-code**
```text
read host id; install destroy and socket-watch handlers
when socket exists find host or redirect to 404
initialize dropdown; subscribe to full status and reconnect
on update action, if host exists, mark updating and emit update
on destroy disable full status and clear host status
```

The `/hosts/:hid` route selects this controller (`static/js/app.js:17-20`).

### `re_enable_full_status()`

Source: `static/js/app.js:734-737`

**Steps**
1. Emit `enable_full_status` with the selected host ID (`static/js/app.js:734-736`).

**Pseudo-code**
```text
emit enable_full_status with host_id
```

Registered as the socket reconnect callback and removed on destruction (`static/js/app.js:740-742`, `static/js/app.js:786-789`).

### `$scope.update()`

Source: `static/js/app.js:791-798`

**Steps**
1. If a host is selected, clear its previous result, mark it updating, and emit `update` with its name; otherwise do nothing (`static/js/app.js:792-797`).

**Pseudo-code**
```text
if host exists: clear result, mark updating, emit update with host name
```

## Module-level code

The module registers `app` with `ngRoute`, disables HTML5 location mode, maps `/` and `/hosts/:hid` to templates and controllers, uses the 404 template as fallback, and registers an attribute footer directive (`static/js/app.js:5-30`).

## Screens

### Home screen `/`

The route loads `static/ui/home.html` and `HomeController`; the controller activates the initialization box after 100 ms (`static/js/app.js:13-16`, `static/js/app.js:706-718`).

### Host screen `/hosts/:hid`

The route loads `static/ui/host.html`; its controller selects the named host, requests full status over the socket, restores the subscription after reconnect, and exposes the host update action (`static/js/app.js:17-20`, `static/js/app.js:734-798`).

## Surprises

The size unit threshold is 1000 even though the divisor is 1024 (`static/js/app.js:55-59`). In the self-update failure callback a 401 redirect does not return before logging and checking the error value (`static/js/app.js:408-416`).

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->
