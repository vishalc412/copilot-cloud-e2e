# Mind map

The map connects users, runtime components, capabilities, external integrations and state. Each leaf points to its detailed page.

```mermaid
mindmap
  root((smonitor))
    Users
      Monitor operator, hld/01-system-context.md
    Components
      monitor-app
        app.py API and worker, lld/monitor-app/app.md
        repository.py Git operations, lld/monitor-app/repository.md
        loggers.py logging setup, lld/monitor-app/loggers.md
        HTTP routes, lld/api/monitor-app/routes.md
      node-collector
        collector.py host metrics, lld/node-collector/collector.md
        pyacl.py accelerator wrapper, lld/node-collector/pyacl.md
        ACL declarations, lld/node-collector/README.md
      manager
        manager.py restart service, lld/manager/manager.md
        Supervisor config generator, lld/manager/supervisor-conf-gen.md
        HTTP routes, lld/api/manager/routes.md
      web-frontend
        Browser entry and overview templates, lld/web-frontend/README.md
        app.js, lld/web-frontend/static__js__app.js.md
        app.coffee, lld/web-frontend/static__js__app.coffee.md
        activity detector, lld/web-frontend/activity-detector.md
        host and not-found templates, lld/web-frontend/host.md
        LESS and CSS, lld/web-frontend/app.less.md
    Capabilities
      Local and remote telemetry, hld/04-data-architecture.md
      Browser polling and host updates, hld/05-key-flows.md
      Server update and restart, hld/05-key-flows.md
    Outside systems
      Remote monitor nodes, hld/03-integrations.md
      auth_connect and OAuth provider, hld/03-integrations.md
      Git remote, hld/03-integrations.md
      supervisorctl, hld/03-integrations.md
      Host metrics and accelerator APIs, lld/node-collector/README.md
    State and files
      Runtime and example settings, lld/data-dictionary.md
      Process memory caches, hld/04-data-architecture.md
      Git working tree, hld/04-data-architecture.md
      Supervisor program files, hld/04-data-architecture.md
```

## monitor-app

```mermaid
mindmap
  root((monitor-app))
    Modules
      app.py API and worker, lld/monitor-app/app.md
      repository.py Git operations, lld/monitor-app/repository.md
      loggers.py logging setup, lld/monitor-app/loggers.md
    Interfaces
      HTTP routes, lld/api/monitor-app/routes.md
      Socket.IO events, lld/monitor-app/app.md
    Integrations
      node-collector, lld/node-collector/README.md
      manager, lld/manager/README.md
      auth_connect, hld/03-integrations.md
      remote nodes, hld/03-integrations.md
```

## node-collector

```mermaid
mindmap
  root((node-collector))
    Modules
      collector.py, lld/node-collector/collector.md
      pyacl.py, lld/node-collector/pyacl.md
      ACL stubs, lld/node-collector/README.md
    Capabilities
      Host inventory and status, lld/node-collector/collector.md
      GPU and NPU status, lld/node-collector/collector.md
      ACL operations, lld/node-collector/pyacl.md
    Integrations
      psutil and NVML, hld/03-integrations.md
      ACL runtime, hld/03-integrations.md
      monitor-app, lld/monitor-app/README.md
```

## manager

```mermaid
mindmap
  root((manager))
    Modules
      manager.py, lld/manager/manager.md
      Supervisor config generator, lld/manager/supervisor-conf-gen.md
    Interfaces
      HTTP routes, lld/api/manager/routes.md
    Restart modes
      Self child process, lld/manager/manager.md
      supervisorctl, hld/03-integrations.md
    Generated files
      Supervisor program definitions, lld/manager/supervisor-conf-gen.md
```

## web-frontend

```mermaid
mindmap
  root((web-frontend))
    Modules and templates
      Browser entry and home templates, lld/web-frontend/README.md
      app.js, lld/web-frontend/static__js__app.js.md
      app.coffee, lld/web-frontend/static__js__app.coffee.md
      Activity detector, lld/web-frontend/activity-detector.md
      Host template, lld/web-frontend/host.md
      Not-found template, lld/web-frontend/404.md
      LESS, lld/web-frontend/app.less.md
      CSS, lld/web-frontend/app.css.md
    Capabilities
      Status and host views, lld/web-frontend/README.md
      Update and restart controls, hld/05-key-flows.md
    Server integration
      HTTP and Socket.IO, hld/03-integrations.md
```

## As a list

- smonitor ([system context](hld/01-system-context.md))
  - Users
    - Monitor operator ([system context](hld/01-system-context.md))
  - Components
    - monitor-app ([component page](lld/monitor-app/README.md))
      - app.py API and worker ([module](lld/monitor-app/app.md))
      - repository.py Git operations ([module](lld/monitor-app/repository.md))
      - loggers.py logging setup ([module](lld/monitor-app/loggers.md))
      - HTTP routes ([endpoint cards](lld/api/monitor-app/routes.md))
      - Socket.IO events ([module](lld/monitor-app/app.md))
    - node-collector ([component page](lld/node-collector/README.md))
      - collector.py host metrics ([module](lld/node-collector/collector.md))
      - pyacl.py accelerator wrapper ([module](lld/node-collector/pyacl.md))
      - ACL declarations ([module index](lld/node-collector/README.md))
    - manager ([component page](lld/manager/README.md))
      - manager.py restart service ([module](lld/manager/manager.md))
      - Supervisor config generator ([module](lld/manager/supervisor-conf-gen.md))
      - HTTP routes ([endpoint cards](lld/api/manager/routes.md))
    - web-frontend ([component page](lld/web-frontend/README.md))
      - Entry and overview templates ([component page](lld/web-frontend/README.md))
      - app.js ([module](lld/web-frontend/static__js__app.js.md))
      - app.coffee ([module](lld/web-frontend/static__js__app.coffee.md))
      - Activity detector ([module](lld/web-frontend/activity-detector.md))
      - Host template ([template](lld/web-frontend/host.md))
      - Not-found template ([template](lld/web-frontend/404.md))
      - LESS and CSS ([stylesheets](lld/web-frontend/app.less.md), [compiled CSS](lld/web-frontend/app.css.md))
  - Capabilities
    - Local and remote telemetry ([data architecture](hld/04-data-architecture.md))
    - Browser polling and host updates ([key flows](hld/05-key-flows.md))
    - Server update and restart ([key flows](hld/05-key-flows.md))
  - Outside systems
    - Remote monitor nodes ([integrations](hld/03-integrations.md))
    - auth_connect and OAuth provider ([integrations](hld/03-integrations.md))
    - Git remote ([integrations](hld/03-integrations.md))
    - supervisorctl ([integrations](hld/03-integrations.md))
    - Host metrics and accelerator APIs ([node-collector](lld/node-collector/README.md))
  - State and files
    - Runtime and example settings ([data dictionary](lld/data-dictionary.md))
    - Process memory caches ([data architecture](hld/04-data-architecture.md))
    - Git working tree ([data architecture](hld/04-data-architecture.md))
    - Supervisor program files ([data architecture](hld/04-data-architecture.md))
