---
id: lld/web-frontend/activity-detector
kind: module
component: web-frontend
source: static/js/activity-detector.js
summary: Detects browser activity and notifies active or idle listeners
---

# activity-detector.js

Source file: `static/js/activity-detector.js`

| | |
| --- | --- |
| Component | `web-frontend` |
| Lines | 154 |
| Role | Exposes a browser activity detector with active and idle states (`static/js/activity-detector.js:54-65`, `static/js/activity-detector.js:150-154`). |
| Dependencies | Browser document, window events and timers (`static/js/activity-detector.js:27-39`, `static/js/activity-detector.js:67-74`, `static/js/activity-detector.js:96-107`). |
| State | Each instance owns listener arrays, current state and a timer (`static/js/activity-detector.js:63-65`). |

## Summary

The factory accepts event lists, idle timeout, initial state and automatic initialization. Activity refreshes the idle timer, inactivity or a hidden document switches to idle, and changes notify registered listeners. Consumers can initialize, subscribe and stop the detector (`static/js/activity-detector.js:54-61`, `static/js/activity-detector.js:67-90`, `static/js/activity-detector.js:96-150`).

## Index

| Symbol | Role | Evidence |
| --- | --- | --- |
| `activityDetector` | Create detector and optional initialization | `static/js/activity-detector.js:54-61`, `static/js/activity-detector.js:146-150` |
| `setState` | Set state and refresh timer | `static/js/activity-detector.js:67-76` |
| `handleUserActivityEvent`, `handleUserInactivityEvent`, `handleVisibilityChangeEvent` | Translate browser events into state | `static/js/activity-detector.js:78-90` |
| `init`, `on`, `off`, `stop` | Lifecycle and listener registration | `static/js/activity-detector.js:96-144` |

## Call graph

This graph shows named functions and direct calls; browser and timer APIs are omitted. The indexed `stop` range includes the factory's auto-initialization after `stop` ends, so its dotted edge represents that indexed range rather than a call from `stop()` (`static/js/activity-detector.js:141-150`).

```mermaid
flowchart LR
  factory["activityDetector"]
  setstate["setState"]
  activity["handleUserActivityEvent"]
  inactivity["handleUserInactivityEvent"]
  visibility["handleVisibilityChangeEvent"]
  init["init"]
  on["on"]
  off["off"]
  stop["stop and factory tail<br/>indexed range"]
  factory -->|"auto initialize"| init
  stop -.->|"factory tail auto initialize"| init
  init -->|"initial state"| setstate
  activity -->|"active"| setstate
  inactivity -->|"idle"| setstate
  visibility -->|"visibility state"| setstate
  setstate -->|"idle timer"| setstate
```

## Functions and methods

### `activityDetector(options)`

Source: `static/js/activity-detector.js:54-151`

**Steps**
1. Default activity events to click, mouse movement, keyboard, scrolling, mouse and touch events and focus; inactivity events to blur and visibility change; ignore mousemove while idle. Default timeout is 30000 ms, initial state active, and `autoInit` true (`static/js/activity-detector.js:5-24`, `static/js/activity-detector.js:54-61`).
2. Create per-instance state and callbacks, initialize when requested, and return `on`, `stop` and `init` (`static/js/activity-detector.js:63-65`, `static/js/activity-detector.js:67-150`).

**Pseudo-code**
```text
apply options defaults; create listeners, state and timer
define state, event, registration and lifecycle functions
if autoInit: init(initialState)
return on, stop and init
```

The frontend creates the detector with a five-minute timeout, empty inactivity and ignored-event lists (`static/js/app.js:668-673`).

### `setState(newState)`

Source: `static/js/activity-detector.js:67-77` <!-- code: ad660ce7375f -->

**Steps**
1. Clear the old timeout; for active state schedule `setState(IDLE)` after `timeToIdle` (`static/js/activity-detector.js:68-70`).
2. If the state changes, store it and invoke each listener registered for that state; unchanged states do not notify (`static/js/activity-detector.js:72-75`).

**Pseudo-code**
```text
clear timer
if newState is active: schedule idle after timeToIdle
if state differs: update state and invoke its listeners
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `static/js/activity-detector.js:69` | if | New state is active | Schedule idle; otherwise no timer is scheduled. |
| `static/js/activity-detector.js:72` | if | State differs | Store and notify; otherwise retain state without notification. |

Called by activity, inactivity, visibility, initialization and the timer (`static/js/activity-detector.js:70`, `static/js/activity-detector.js:78-89`, `static/js/activity-detector.js:96-97`).

### `handleUserActivityEvent(event)`

Source: `static/js/activity-detector.js:78-83` <!-- code: 4442b2c23caa -->

**Steps**
1. Set active when already active or the event type is not in the idle ignore list; otherwise leave the idle state unchanged (`static/js/activity-detector.js:79-81`).

**Pseudo-code**
```text
if active or event type is not ignored while idle: set active
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `static/js/activity-detector.js:79` | if | Already active or type is not ignored | Set active; otherwise do nothing. |

Registered for activity events by `init` (`static/js/activity-detector.js:98-99`).

### `handleUserInactivityEvent()`

Source: `static/js/activity-detector.js:84-87` <!-- code: 0f40dc5f8c38 -->

**Steps**
1. Set the detector state to idle (`static/js/activity-detector.js:84-85`).

**Pseudo-code**
```text
set idle
```

Registered for non-visibility inactivity events by `init` (`static/js/activity-detector.js:101-103`).

### `handleVisibilityChangeEvent()`

Source: `static/js/activity-detector.js:88-95` <!-- code: 35c3b0c26102 -->

**Steps**
1. Set idle if the detected hidden property is truthy, active otherwise (`static/js/activity-detector.js:88-90`).

**Pseudo-code**
```text
if document is hidden: set idle; otherwise set active
```

Registered for the supported visibility event by `init` (`static/js/activity-detector.js:105-106`).

### `init(firstState)`

Source: `static/js/activity-detector.js:96-114` <!-- code: c0717811537c -->

**Steps**
1. Default to active and normalize any value other than active to idle; register each configured activity event on `window` (`static/js/activity-detector.js:96-99`).
2. Register configured inactivity events other than `visibilitychange` on `window`; register the detected visibility event on `document` only when requested and available (`static/js/activity-detector.js:101-107`).

**Pseudo-code**
```text
set active if firstState is active, otherwise idle
register activity and non-visibility inactivity handlers
if visibilitychange requested and supported: register visibility handler
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `static/js/activity-detector.js:105` | if | Visibility change requested and event detected | Register document handler; otherwise skip. |

Called on construction when `autoInit` is true; also returned to the consumer (`static/js/activity-detector.js:146-150`).

### `on(eventName, listener)`

Source: `static/js/activity-detector.js:115-116` <!-- code: 8ae80dc311d3 -->

**Steps**
1. Append the callback to the requested state's listener array and return the closure that removes it (`static/js/activity-detector.js:115-124`).

**Pseudo-code**
```text
append listener; return off closure for that listener
```

The frontend registers idle and active callbacks (`static/js/app.js:674-685`).

### `off()`

Source: `static/js/activity-detector.js:117-128` <!-- code: ccca6dae8c56 -->

**Steps**
1. Look up the registered listener in the event's array; if present remove one entry, otherwise do nothing (`static/js/activity-detector.js:117-122`).

**Pseudo-code**
```text
find listener index
if index is nonnegative:
    remove the matching entry
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `static/js/activity-detector.js:119` | if | Listener is present | Splice one entry; otherwise leave array unchanged. |

Returned by `on` for the consumer to invoke (`static/js/activity-detector.js:123-124`).

### `stop()`

Source: `static/js/activity-detector.js:129-154` <!-- code: 4f3220a013c6 -->

**Steps**
1. Clear both listener arrays and the timer, remove configured activity and inactivity handlers from `window`, and remove the visibility handler from `document` when its event name exists (`static/js/activity-detector.js:129-144`).
2. The indexed range also includes the factory's subsequent `autoInit` branch: it calls `init(initialState)` when enabled and then returns the public API (`static/js/activity-detector.js:146-150`).

**Pseudo-code**
```text
clear listener arrays and timer
remove window handlers
if visibility event exists: remove document handler
factory: if autoInit, initialize; return public API
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `static/js/activity-detector.js:141` | if | Visibility event name exists | Remove document handler; otherwise skip. |
| `static/js/activity-detector.js:146` | if | Factory option `autoInit` is true | Initialize; otherwise return without initializing. |

Returned to consumers by the factory (`static/js/activity-detector.js:150`).

## Module-level code

The module tests standard and prefixed document visibility properties, records the first supported event name, and exposes the factory as `activityDetector` on `window` or the fallback `this` (`static/js/activity-detector.js:26-40`, `static/js/activity-detector.js:153-154`).

## Surprises

`init` registers handlers on each invocation; its body contains no guard against repeated initialization (`static/js/activity-detector.js:96-108`). The application's detector configuration sets the inactivity event list to empty, so this instance does not install blur or visibility handlers (`static/js/app.js:668-673`, `static/js/activity-detector.js:101-107`).

<!-- cites static/js/activity-detector.js@09e16865e46c6a4aae9d447db34746a6f9f9c659 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->
