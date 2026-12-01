# Coverage ledger

Depth: deep. Snapshot: 73 files, 2026-12-01. Inventory: `ledger/inventory.json` of 2026-12-01.

| Folder or file group | Files | Opened | What it holds | Status | Pages |
| --- | --- | --- | --- | --- | --- |
| `.`, runtime modules | 7 | 7 | First-party Python application, collection, manager and generator modules | read in full | `lld/monitor-app/app.md`, `lld/monitor-app/loggers.md`, `lld/monitor-app/repository.md`, `lld/node-collector/collector.md`, `lld/node-collector/pyacl.md`, `lld/manager/manager.md`, `lld/manager/supervisor-conf-gen.md` |
| `.`, configuration examples | 3 | 3 | App, node and OAuth example JSON; runtime keys are indexed in source | read in full | `lld/data-dictionary.md`, `reference/configuration.md` |
| `.`, dependency list | 1 | 1 | Python requirements | read in full | `hld/02-architecture.md`, `hld/06-cross-cutting.md` |
| `.`, vendored NVIDIA bindings | 1 | 0 | Third-party `pynvml.py` | excluded | `ledger/not-documented.md`; use documented in `lld/node-collector/README.md` |
| `.`, project documents | 3 | 0 | License and upstream/product READMEs | excluded | `ledger/not-documented.md` |
| `.`, repository metadata | 2 | 0 | Ignore rules and external submodule pointer | excluded | `ledger/not-documented.md` |
| `screenshots` | 3 | 0 | Binary README screenshots | excluded | `ledger/not-documented.md` |
| `static` | 1 | 1 | Browser entry page | read in full | `lld/web-frontend/README.md` |
| `static/css`, first-party | 2 | 2 | App stylesheet and LESS source | read in full | `lld/web-frontend/app.css.md`, `lld/web-frontend/app.less.md` |
| `static/css`, generated/vendor | 2 | 0 | CSS source map and Semantic UI stylesheet | excluded | `ledger/not-documented.md` |
| `static/css/themes/default/assets/fonts` | 16 | 0 | Vendored Semantic UI fonts | excluded | `ledger/not-documented.md` |
| `static/css/themes/default/assets/images` | 1 | 0 | Vendored Semantic UI flags image | excluded | `ledger/not-documented.md` |
| `static/image` | 4 | 0 | Logo assets | excluded | `ledger/not-documented.md` |
| `static/js`, first-party | 3 | 3 | Activity detector, CoffeeScript source and generated app JavaScript | read in full | `lld/web-frontend/activity-detector.md`, `lld/web-frontend/static__js__app.coffee.md`, `lld/web-frontend/static__js__app.js.md` |
| `static/js`, vendored/generated | 10 | 0 | Third-party minified libraries and source maps | excluded | `ledger/not-documented.md` |
| `static/ui` | 4 | 4 | Browser HTML templates | read in full | `lld/web-frontend/404.md`, `lld/web-frontend/host.md`, `lld/web-frontend/README.md` |
| `stubs/acl` | 10 | 10 | ACL package declaration stubs | read in full | `lld/node-collector/README.md`, `lld/node-collector/__init__.md`, `lld/node-collector/blas.md`, `lld/node-collector/fv.md`, `lld/node-collector/himpi.md`, `lld/node-collector/mdl.md`, `lld/node-collector/media.md`, `lld/node-collector/op.md`, `lld/node-collector/prof.md`, `lld/node-collector/rt.md`, `lld/node-collector/util.md` |

## Totals

| Status | Groups | Files |
| --- | --- | --- |
| read in full | 8 | 31 |
| sampled | 0 | 0 |
| not read | 0 | 0 |
| excluded | 9 | 42 |

## Coverage from coverage.py

| Measure | Done | Total | Share | Needed |
| --- | --- | --- | --- | --- |
| Source files with a page | 28 | 28 | 100.0% | 100% |
| Symbols accounted for | 243 | 243 | 100.0% | 100% |
| Functions with a full card (>= 1 lines) | 70 | 70 | 100.0% | 100% |
| HTTP routes with an endpoint card | 10 | 10 | 100.0% | 100% |
| Citations that resolve | 2360 | 2360 | 100.0% | 100% |
| Branch lines cited in their card | 177 | 177 | 100.0% | 95% |
| Same-file calls drawn in call graphs | 30 | 30 | 100.0% | 95% |
| LLD pages with knowledge-graph front matter | 32 | 32 | 100.0% | 100% |
| Calls into other components cited on the calling card | 9 | 9 | 100.0% | 100% |

The coverage gate detects 13 route matches; 3 are false UI-route matches in excluded minified vendor files (`static/js/semantic.min.js:11` twice and `static/js/socket.io.min.js:6`). The source defines 10 HTTP routes, all with endpoint cards.

<!-- cites static/js/semantic.min.js@7efd12e18de2f755462cf80d71dd902f9c0a996b -->

<!-- cites static/js/socket.io.min.js@7738dec17d5c0c701fb6c94b59f02706c3fab511 -->
