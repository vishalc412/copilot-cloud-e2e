---
id: lld/api/README
kind: endpoint-group
---
# API endpoint index

| Method | Path | Handler | Auth | Card |
| --- | --- | --- | --- | --- |
| GET | `/` | `monitor-app.index` (`app.py:90-93`) | `requires_login` in app mode; pass-through otherwise (`app.py:59-75`, `app.py:90-93`) | [monitor-app card](monitor-app/routes.md#get-) |
| GET | `/api/config` | `monitor-app.get_config` (`app.py:96-105`) | `requires_login` in app mode; pass-through otherwise (`app.py:59-75`, `app.py:96-97`) | [monitor-app card](monitor-app/routes.md#get-apiconfig) |
| GET | `/api/info` | `monitor-app.get_static_info` (`app.py:108-117`) | `requires_login` in app mode; pass-through otherwise (`app.py:59-75`, `app.py:108-109`) | [monitor-app card](monitor-app/routes.md#get-apiinfo) |
| GET | `/api/status` | `monitor-app.get_status` (`app.py:120-129`) | `requires_login` in app mode; pass-through otherwise (`app.py:59-75`, `app.py:120-121`) | [monitor-app card](monitor-app/routes.md#get-apistatus) |
| GET | `/api/full_status` | `monitor-app.get_full_status` (`app.py:132-141`) | `requires_login` in app mode; pass-through otherwise (`app.py:59-75`, `app.py:132-133`) | [monitor-app card](monitor-app/routes.md#get-apifull_status) |
| GET | `/api/check_update` | `monitor-app.check_update` (`app.py:144-154`) | `requires_login` in app mode; pass-through otherwise (`app.py:59-75`, `app.py:144-145`) | [monitor-app card](monitor-app/routes.md#get-apicheck_update) |
| GET | `/api/self_update` | `monitor-app.self_update` (`app.py:157-174`) | `requires_login` in app mode; pass-through otherwise (`app.py:59-75`, `app.py:157-158`) | [monitor-app card](monitor-app/routes.md#get-apiself_update) |
| GET | `/api/self_restart` | `monitor-app.self_restart` (`app.py:177-181`) | No decorator (`app.py:177-181`) | [monitor-app card](monitor-app/routes.md#get-apiself_restart) |
| GET | `/` | `manager.get_index` (`manager.py:15-26`) | No check in handler (`manager.py:15-26`) | [manager card](manager/routes.md#get-) |
| GET | `/restart` | `manager.restart` (`manager.py:29-42`) | No check in handler (`manager.py:29-42`) | [manager card](manager/routes.md#get-restart) |

The manager routes are served by a separate Flask application, so the two `GET /` entries belong to separate listeners (`manager.py:15-16`, `manager.py:53-57`; `app.py:90-93`, `app.py:490`).

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->
<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->
