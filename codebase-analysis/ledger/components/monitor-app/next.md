```text
NEXT PACKET 1 of 4 (0 done, 0%; 0 in this chat, budget 6)
Component: monitor-app
Read:      app.py lines 1-432 (of 492), in full
Large packet: read and take notes in roughly 400-line slices. Keep one complete card and stamp per declaration. Rerun after all slices are covered.
Model tier: high (large or dense source; read in slices)
Write:     codebase-analysis/lld/monitor-app/app.md (create; right under its title: Source file: `app.py`)
Templates: references/templates-common.md (Front matter); references/templates-component.md (module and function cards); references/templates-interfaces-data.md (lld/api/monitor-app/<group>.md)

To do in this packet (30):
  - no page declares this file
  - card `_dummy_requires_login` (function, lines 59-64) - branch lines to cite: none; calls: `wraps`, `f`; stamp `<!-- code: d72797517e2a -->`: not named on the page
  - card `_encrypt` (function, lines 78-81) - branch lines to cite: none; calls: `().encode`, `json.dumps`, `gzip.compress`, `base64.urlsafe_b64decode`, `_crypt.encrypt`; stamp `<!-- code: 5fce9844e2fe -->`: not named on the page
  - card `_decrypt` (function, lines 84-87) - branch lines to cite: none; calls: `_crypt.decrypt`, `base64.urlsafe_b64encode`, `gzip.decompress`, `json.loads`, `raw.decode`; stamp `<!-- code: 456e70ae59e2 -->`: not named on the page
  - card `index` (function, lines 90-93) - branch lines to cite: none; calls: `app.send_static_file`; stamp `<!-- code: d3b5e31dfd1a -->`: not named on the page
  - card `get_config` (function, lines 96-105) - branch lines to cite: 102, 103; calls: `dict`, `collector.get_static_info`, `oauth.get_user`, `user.to_dict`, `jsonify`; stamp `<!-- code: c28f4fa818aa -->`: not named on the page
  - card `get_static_info` (function, lines 108-117) - branch lines to cite: 113, 115; calls: `collector.get_static_info`, `request.args.get`, `Response`, `_encrypt`, `jsonify`; stamp `<!-- code: dcdab8e49b91 -->`: not named on the page
  - card `get_status` (function, lines 120-129) - branch lines to cite: 125, 127; calls: `collector.get_status`, `request.args.get`, `Response`, `_encrypt`, `jsonify`; stamp `<!-- code: 6c8f4b17aee6 -->`: not named on the page
  - card `get_full_status` (function, lines 132-141) - branch lines to cite: 137, 139; calls: `collector.get_full_status`, `request.args.get`, `Response`, `_encrypt`, `jsonify`; stamp `<!-- code: 09316e472a15 -->`: not named on the page
  - card `check_update` (function, lines 144-154) - branch lines to cite: 151; calls: `logger.info`, `_check_update`, `jsonify`, `str`, `logger.error`; stamp `<!-- code: 14279f4a4033 -->`: not named on the page
  - card `self_update` (function, lines 157-174) - branch lines to cite: 163, 166, 169; calls: `logger.info`, `_check_update`, `socket_io.start_background_task`, `jsonify`, `repository.pull`, `str`, `logger.error`; stamp `<!-- code: 48f963a3fb3d -->`: not named on the page
  - card `self_restart` (function, lines 177-181) - branch lines to cite: none; calls: `logger.info`, `socket_io.start_background_task`, `jsonify`; stamp `<!-- code: e16cd523db27 -->`: not named on the page
  - card `socket_connect` (function, lines 184-221) - branch lines to cite: 187, 188, 195, 197, 204, 211, 213, 219; calls: `oauth.get_user`, `get`, `request.headers.get`, `logger.info`, `request.environ.get`, `user.to_dict`, `socket_io.start_background_task`, `len`, `emit`, `collector.get_static_info`, `socket.gethostbyaddr`, `socket_io.emit`; stamp `<!-- code: 84ee7322ec2f -->`: not named on the page
  - card `socket_disconnect` (function, lines 224-232) - branch lines to cite: 228, 230; calls: `logger.info`, `socket_io.emit`, `len`; stamp `<!-- code: b4bd3f12cd7e -->`: not named on the page
  - card `socket_enable_full_status` (function, lines 235-244) - branch lines to cite: 237; calls: `join_room`, `len`, `logger.info`, `get`; stamp `<!-- code: a78305114ed5 -->`: not named on the page
  - card `socket_disable_full_status` (function, lines 247-258) - branch lines to cite: 249; calls: `leave_room`, `len`, `logger.info`, `get`; stamp `<!-- code: 3866018a34eb -->`: not named on the page
  - card `socket_update` (function, lines 261-308) - branch lines to cite: 263, 267, 268, 269, 272, 274, 276, 277, 281, 283, 286, 288, 291, 296; calls: `logger.error`, `_get_remote_data`, `result.get`, `emit`, `range`, `time.sleep`, `host_info.get`; stamp `<!-- code: 50664929d2db -->`: not named on the page
  - card `gen_sec_secret` (function, lines 311-317) - branch lines to cite: none; calls: `secrets.token_bytes`, `base64.urlsafe_b64encode`, `print`, `encoded.decode`; stamp `<!-- code: 76e8011408a9 -->`: not named on the page
  - card `_check_update` (function, lines 320-325) - branch lines to cite: none; calls: `repository.fetch`, `collector.get_static_info`; stamp `<!-- code: 88b00536a459 -->`: not named on the page
  - card `_restart` (function, lines 328-331) - branch lines to cite: none; calls: `time.sleep`, `logger.info`, `requests.get`; stamp `<!-- code: 6268a8cb6189 -->`: not named on the page
  - card `_status_worker` (function, lines 334-362) - branch lines to cite: 343, 345, 349, 356; calls: `logger.info`, `min`, `time.time`, `_collect_remote_status`, `socket_io.server.manager.rooms.get`, `socket_io.sleep`, `logger.warning`, `rooms.get`, `collector.get_full_status`, `socket_io.emit`, `collector.get_status`; stamp `<!-- code: 3f49189cd61f -->`: not named on the page
  - card `_collect_remote_status` (function, lines 365-430) - branch lines to cite: 372, 373, 376, 378, 380, 382, 393, 397, 398, 407, 410, 412, 413, 415, 417, 425, 427, 429; calls: `socket_io.server.manager.rooms.get`, `time.time`, `host_retry.get`, `host_info.get`, `full_status_map.items`, `info_map.clear`, `status_map.clear`, `full_status_map.clear`, `rooms.get`, `_get_remote_data`, `socket_io.emit`, `min`; stamp `<!-- code: 724f4022ebd4 -->`: not named on the page
  - endpoint GET / -> `index` (line 90): no endpoint card in lld/api/ (heading with method and path, Request, Response, sequence diagram); stamp `<!-- code: d3b5e31dfd1a -->`
  - endpoint GET /api/config -> `get_config` (line 96): no endpoint card in lld/api/ (heading with method and path, Request, Response, sequence diagram); stamp `<!-- code: c28f4fa818aa -->`
  - endpoint GET /api/info -> `get_static_info` (line 108): no endpoint card in lld/api/ (heading with method and path, Request, Response, sequence diagram); stamp `<!-- code: dcdab8e49b91 -->`
  - endpoint GET /api/status -> `get_status` (line 120): no endpoint card in lld/api/ (heading with method and path, Request, Response, sequence diagram); stamp `<!-- code: 6c8f4b17aee6 -->`
  - endpoint GET /api/full_status -> `get_full_status` (line 132): no endpoint card in lld/api/ (heading with method and path, Request, Response, sequence diagram); stamp `<!-- code: 09316e472a15 -->`
  - endpoint GET /api/check_update -> `check_update` (line 144): no endpoint card in lld/api/ (heading with method and path, Request, Response, sequence diagram); stamp `<!-- code: 14279f4a4033 -->`
  - endpoint GET /api/self_update -> `self_update` (line 157): no endpoint card in lld/api/ (heading with method and path, Request, Response, sequence diagram); stamp `<!-- code: 48f963a3fb3d -->`
  - endpoint GET /api/self_restart -> `self_restart` (line 177): no endpoint card in lld/api/ (heading with method and path, Request, Response, sequence diagram); stamp `<!-- code: e16cd523db27 -->`

When every item is written, write one line to the user, and run next.py again.
Write only under lld/monitor-app/, lld/api/monitor-app/ and ledger/components/monitor-app/: other components run in parallel.
Keep going: run next.py after every packet until it prints NEW CHAT or COMPONENT DONE. Do not end your turn in between.
Command: python3 -I .github/skills/analyzing-a-codebase/scripts/next.py --repo . --analysis codebase-analysis --depth deep --component monitor-app
NOT COMPLETE: 0 of 4 components done, 0 of 20 source files have a page, 36 inventoried source files including 16 unreadable, markup/style or deliberately skipped, assembly not run (13 whole-system pages missing), gate not passed yet. Continue with next.py (in a new session when this one ends); do not report the analysis as complete.
```
