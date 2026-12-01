---
id: lld/node-collector/rt
kind: module
component: node-collector
source: stubs/acl/rt.pyi
summary: Declare generic ACL runtime API names.
---

# rt

Source file: `stubs/acl/rt.pyi`

| | |
| --- | --- |
| Component | `node-collector` |
| Lines | 63 |
| Role | Stub declarations for ACL runtime operations. |

## Summary

The declarations use `*args`, `**kwargs` and ellipsis bodies; they do not specify argument types, returns or implementation behavior (`stubs/acl/rt.pyi:1-63`). The wrapper calls runtime functions for device count, selection, reset, memory and utilization (`pyacl.py:98-128`, `pyacl.py:140-161`).

## Declaration groups

| Names | Evidence |
| --- | --- |
| Context, event and stream creation and destruction | `stubs/acl/rt.pyi:1-10` |
| Device, memory, context, exception and execution status getters | `stubs/acl/rt.pyi:13-26` |
| Memory allocation, transfers and clearing | `stubs/acl/rt.pyi:11-12`, `stubs/acl/rt.pyi:28-38` |
| Reports, event queries, device and event resets, settings and synchronization | `stubs/acl/rt.pyi:39-63` |

## Call graph

The ellipsis bodies supply no implementation-level call edges (`stubs/acl/rt.pyi:1-63`).

## Module-level code

The file consists of function declarations (`stubs/acl/rt.pyi:1-63`).

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites stubs/acl/rt.pyi@e26c52e9a15eea859fcc2fd04eb4c3a87c4f7bfc -->
