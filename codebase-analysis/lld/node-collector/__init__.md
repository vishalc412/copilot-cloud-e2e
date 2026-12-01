---
id: lld/node-collector/__init__
kind: module
component: node-collector
source: stubs/acl/__init__.pyi
summary: Declare ACL package exports and generic top-level API names.
---

# acl package stub

Source file: `stubs/acl/__init__.pyi`

| | |
| --- | --- |
| Component | `node-collector` |
| Lines | 43 |
| Role | Re-export ACL stub modules and declare top-level API names. |

## Summary

The package stub re-exports `blas`, `fv`, `himpi`, `mdl`, `media`, `op`, `prof`, `rt` and `util` (`stubs/acl/__init__.pyi:1`). Its function signatures use `*args`, `**kwargs` and ellipsis bodies, without specifying argument types, returns or implementation behavior (`stubs/acl/__init__.pyi:3-43`).

## Declaration groups

| Names | Evidence |
| --- | --- |
| Logging, buffers, tensor descriptors, lifecycle and conversions | `stubs/acl/__init__.pyi:3-11` |
| Buffer, device, error, tensor and version getters | `stubs/acl/__init__.pyi:12-28` |
| Initialization, tensor setters and buffer update | `stubs/acl/__init__.pyi:29-43` |

`pyacl` imports `acl`, calls `init` and `finalize`, and requests version and SoC name (`pyacl.py:44-52`, `pyacl.py:63-68`, `pyacl.py:87-90`, `pyacl.py:131-134`).

## Call graph

The ellipsis bodies supply no implementation-level call edges (`stubs/acl/__init__.pyi:3-43`).

## Module-level code

The stub imports its submodules before declaring the functions (`stubs/acl/__init__.pyi:1-3`).

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites stubs/acl/__init__.pyi@e43b2bb31d4e7a037a7ae5e127e8fe2a49bd67f2 -->
