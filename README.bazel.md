# Bazel build

This component targets SONiC's Python 3.13 environment with Bazel 8.5.1.
The Python distribution remains `swsssdk` version `2.0.1`.

```sh
bazel build //:swsssdk //:swsssdk.wheel //:swsssdk.runtime //:swsssdk.runtime_metadata
bazel test //:upstream_tests
```

Public targets:

- `:swsssdk`: Python source library and package configuration resource.
- `:swsssdk.wheel`: pure Python `swsssdk-2.0.1-py3-none-any.whl`.
- `:swsssdk.runtime`: this distribution's installation TAR and PythonRuntimeInfo.
  Files install under `/usr/local/lib/python3.13/dist-packages`. The runtime
  provider also associates the separate `redis-dump-load` installation and its
  metadata; its payload is not duplicated in this TAR.
- `:swsssdk.runtime_metadata`: transitive source distribution metadata JSON.

Wheel and installation targets share package contents and distribution metadata.
The installation target consumes source files directly. Image/rootfs consumers
resolve third-party runtime packages from the declared Requires-Dist constraints
and consume source distribution installation TARs separately.

The deprecated package intentionally raises ImportError during ordinary import.
The upstream suite checks that behavior. Its existing test-mode import exceptions
remain unchanged. `setup.py` passes empty entry_points, so this distribution
exports no console scripts. The historical Python 2 Make branch is disabled in
bookworm/trixie and is outside this Python 3 target environment.

## Tests and dependency lock

`:upstream_tests` runs all upstream pytest modules, with the existing coverage,
verbosity and JUnit options. Reports go to Bazel's test outputs. The subprocess
used by the deprecation test runs the managed Python interpreter.

`requirements-test.in` fixes the Redis dependency used by the source library and
the upstream test environment. `requirements-test.lock` fixes their transitive
versions and hashes. Update it with uv 0.12.18:

```sh
uv pip compile requirements-test.in --python-version 3.13 --generate-hashes --no-emit-index-url --output-file requirements-test.lock
```

Repeat that command and check that the lock stays unchanged. Production wheel
metadata preserves upstream dependency ranges, markers and the high_perf extra;
the test lock does not replace an image's runtime dependency resolution.

`tests/bazel_consumer` is an independent consumer module. It checks wheel and
installation contents against the effective upstream setup.py declaration, RECORD
hashes, resource bytes, metadata queries, the deprecated import, and transitive
source package metadata. Run the consumer against the source checkout with Bazel 8.5.1:

```sh
(cd tests/bazel_consumer && bazel test --override_module=sonic-py-swsssdk=../.. //:distribution_test)
```

Omit the override to test the published module from the SONiC registry.

Local cache and registry settings can be placed in the ignored `.bazelrc.user`.

The native AMD64 and ARM64 GitHub jobs build the public targets, run the upstream suite,
and verify the same checkout through the independent consumer module.

## Bazel-only merge queue

`Merge readiness` preserves the existing required PR checks, including their
configured app bindings, but requires only `Bazel queue validation` on
`gh-readonly-queue/master/*` commits. The queue check succeeds only after every
job in the existing Bazel workflow succeeds; skipped, cancelled, missing, or
failed jobs do not pass. Bazel remains optional on ordinary PRs.

The trusted reporter runs from the default branch, never from PR or queue
code. It checks both PR-head and test-merge results, preferring matching
test-merge results per producer when present, and reconciles on
check/status and relevant workflow events. Head results from producers
absent on the test-merge commit remain required. Only the event's affected PRs or queue SHA are
reconciled; there are no scheduled or full-repository scans. Manual runs
require a `pull_request` number; rerun the relevant CI workflow to retry
queue reconciliation. A read-only job resolves the publication SHAs first. Report jobs serialize
fresh evaluation and publication by destination SHA across PR-head,
test-merge, and manual events, with independent jobs for unrelated SHAs. Existing PR pipelines,
tests, coverage reporting, Semgrep, and CodeQL remain unchanged. Queue refs
do not run those legacy pipelines or scans; no coverage-app changes are needed.

### Administrator activation after merging

**Activation blocked:** GitHub Actions does not uniquely identify this reporter.
Another workflow can emit a check named `Merge readiness`. Do not replace
existing required checks or activate aggregate enforcement until a separately
trusted reporter identity is configured. This decision is deferred; the steps
below describe the intended rollout, not permission to activate it now.

PRs associated with the same event combine test-merge results conservatively.
Actions checks are bound to their workflow, and independent producers
cannot mask failures. PR reconciliation failures revoke known PR-head statuses without invalidating
independently evaluated queue commits; queue errors are isolated per SHA.
Event PR metadata and an independent associated-PR lookup identify affected
heads without repository-wide discovery, including test-merge-to-head mapping.
Queue readiness requires the latest Bazel merge-group run/attempt to complete
successfully and all configured gates to pass; unfinished or missing gates
cannot reuse an earlier run's success. Run metadata is rechecked after reading
the latest jobs. Delayed events from older executions cannot override
verified completion of the current run. A queue SHA also identified as a PR head in the event payload is blocked
because one status cannot represent both policies independently.
Revocation remains best effort if all target discovery or status writes fail.

1. Run the `Merge readiness` workflow on `master` with a `pull_request`
   number and verify its status on that PR. The new trusted workflow cannot be exercised from this fork PR.
2. In **every** branch protection and ruleset applying to `master`, replace
   the individual required-status entries with only `Merge readiness`, using
   GitHub Actions as the expected source. Keeping the old individual entries
   would make the queue wait for checks that intentionally do not run there.
3. Preserve required reviews and other non-CI protections, then enable
   **Require merge queue**. Use a status-check timeout that accommodates the
   longest existing Bazel job plus runner waiting and reporter reconciliation.
4. Exclude `refs/heads/gh-readonly-queue/master/*` from unrelated broad
   branch-lifecycle rulesets, or provide a suitable queue bypass, so GitHub can
   create, update, and delete its temporary refs.

Azure CI must honor the YAML branch filters, not an override that includes
queue refs.

Keep `PR_CHECKS` in `.github/scripts/merge_readiness.py` synchronized with
future changes to the mandatory PR policy. This is aggregate enforcement:
the original individual required-status settings must be replaced, not retained.

When adding Bazel jobs, also update `queue-validation.needs` in
`.github/workflows/bazel.yml` so the queue gate still requires all of them.

Recommended queue status-check timeout: **360 minutes**.
Only queue Bazel jobs are capped at 300 minutes, leaving time for runner
startup, the result gate, and reporter reconciliation. Ordinary PR and
branch jobs retain their existing 360-minute default.
