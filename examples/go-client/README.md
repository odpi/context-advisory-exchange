<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Go Client Interface Example (`examples/go-client`)

A self-contained Go command-line example demonstrating how to implement `cax.ContextClient`, validate a CAX v0.2.0 envelope, apply `BusinessConsumer` perspective filtering, surface `unverifiedException` lineage alerts, and inspect `ProxyContinuationMarker` URIs.

## Running the Example
```bash
cd examples/go-client
go run main.go
```

You can also pass a custom CAX JSON file path as the first argument:
```bash
go run main.go ../metric_trust_arr_audit.json
```

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
