---
id: lld/web-frontend/host
kind: module
component: web-frontend
source: static/ui/host.html
summary: Host detail screen for telemetry and daemon update actions
---

# host.html

Source file: `static/ui/host.html`

## Host detail screen

The `/hosts/:hid` route loads this template and `HostController`, which selects the host and subscribes to full status (`static/js/app.js:17-20`, `static/js/app.js:750-789`).

| Area | Bindings and behavior | Evidence |
| --- | --- | --- |
| Navigation and identity | Displays configured user and site name; group and host dropdowns link to other host routes with CPU utilization bars. | `static/ui/host.html:1-58` |
| Errors and update | Shows info, status or full-status error messages and update success or failure; displays an update button when host package exists and differs from the server package. The button calls `update()`. | `static/ui/host.html:61-77`, `static/ui/host.html:127-136` |
| Host information | Displays host name, group, address, OS distribution, boot time, uptime and daemon version. | `static/ui/host.html:79-136` |
| CPU | Shows brand, cores, threads and overall utilization; with full status, displays per-CPU percentages and a top-process table with PID, parent, user, memory, status, CPU, time and command. Shared memory is hidden on Windows. | `static/ui/host.html:139-201` |
| Memory and swap | Shows total, available and utilization; swap total, free and percent; the full-status bar and legend show used, free and optional buffers and cache, followed by memory top processes. | `static/ui/host.html:204-305` |
| Disk | Iterates partition name, filesystem, mount points and total; when detailed partition data exists, displays its percentage, used and free. | `static/ui/host.html:308-369` |
| GPU | When GPU info exists, shows driver, NVML and device name/index, utilization and memory; shows an idle view when both utilization values are zero and used memory is below or equal to the threshold. Optional fan, temperature, power and performance data and GPU process rows use full status. | `static/ui/host.html:371-445`, `static/ui/host.html:455-526` |
| NPU | When NPU info exists, shows driver, ACL, device name/index, cube, vector and AI CPU utilization and memory totals, used and free. | `static/ui/host.html:535-628` |
| Active users and footer | Lists user name, terminal, host, formatted start time and PID, hiding PID on Windows; includes the footer directive. | `static/ui/host.html:630-648` |

`HostController` handles selection, enables and disables full-status events, and emits the host update request (`static/js/app.js:734-798`).

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->

<!-- cites static/ui/host.html@85507eba23e1e28ff402f39da05ae995a2d879c8 -->
