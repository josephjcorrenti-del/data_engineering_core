# Data Engineering Core - TODO

## Phase 0 - Project Establishment

- [x] Define repository name.
- [x] Define repository responsibilities.
- [x] Establish professional development objectives.
- [x] Establish certification objectives.
- [x] Inspect local development environment.
- [x] Verify base development environment.
- [x] Create local repository structure.
- [x] Establish architectural decisions.
- [x] Establish development roadmap.
- [x] Establish architecture documentation.
- [x] Establish certification tracking.
- [x] Establish README.
- [x] Establish Git ignore rules.
- [x] Establish Python virtual environment.
- [x] Establish Python packaging.
- [x] Establish automated testing framework.
- [x] Verify GitHub authentication.
- [x] Create remote Git repository.
- [x] Establish continuous integration.
- [x] Establish Databricks environment.
- [x] Verify local-to-Databricks development workflow.

## Phase 1 - Minimum Viable Core

### Development Standards

- [x] Establish cross-platform continuous integration.
  - Matrix defined in .github/workflows/ci.yml; OS verification below.
  - [x] Standardize source encoding and line endings.
  - [x] Verify Linux compatibility.
  - [x] Verify Windows compatibility.
  - [x] Verify macOS compatibility.
- [x] Establish standard source file header templates.
- [x] Apply commenting standards to existing source files.
- [x] Document cross-platform development setup.

### Configuration and Environment

- [x] Establish environment configuration.
- [x] Define initial JSON pipeline configuration schema.
- [x] Define project configuration schema.
- [x] Extend environment configuration schema.
- [x] Establish configuration precedence.
- [x] Implement configuration loading.
- [x] Implement configuration validation.
- [x] Implement configuration precedence resolution.
- [x] Verify configuration through automated tests.

### Pipeline Identification

- [x] Define execution metadata schema.
- [x] Establish pipeline identification.
- [x] Generate execution identifiers.
- [x] Establish correlation identifiers.
- [x] Establish batch identifiers.
- [x] Generate runtime operation identifiers.
- [x] Establish ordered operation manifests.
- [x] Establish UTC execution timestamps.
- [x] Capture core package version.
- [x] Support optional Git commit identifiers.
- [x] Verify execution metadata through automated tests.

### Application Logging

- [x] Establish application logging.
  - [x] Define logging configuration.
  - [x] Establish named loggers.
  - [x] Support structured JSON log formatting.
  - [x] Establish default INFO level.
  - [x] Establish console logging.
  - [x] Support configurable persistent logging.
  - [x] Establish log filename and location resolution.
  - [x] Include execution and correlation identifiers.
  - [x] Capture operation durations.
  - [x] Support exception logging.
  - [x] Verify logging through automated tests.
- [x] Establish logging initialization and shutdown.
- [x] Support hierarchical logger level configuration.
- [x] Document how developers access and read application logs.
- [x] Establish reusable operation instrumentation.
- [x] Capture durations for successful and failed operations.
- [x] Support optional input parameter capture.
- [x] Support selective parameter capture.
- [x] Restrict parameter capture and redact known sensitive names.
- [x] Preserve native function behavior during instrumentation.

### Error Handling

- [x] Define standard JSON error schema.
- [x] Establish error filename and location resolution.
- [x] Implement reusable error reporting.
- [x] Preserve original exceptions.
- [x] Handle secondary error reporting failures.
- [x] Verify error handling through automated tests.
- [x] Support structured error persistence for failures before
  execution metadata initialization, where storage can be resolved.
  - [x] Implement independent initialization failure incident reporting.
  - [x] Verify initialization failure reporting and regression behavior
    through focused local automated tests (11 passed).
  - [x] Verify initialization failure incident persistence in Databricks.
- [x] Track successful, failed and unexecuted processing operations.

### Operational Auditing

- [x] Define operational audit schema.
- [x] Establish default auditing configuration.
- [x] Support project, pipeline, operation and execution overrides.
- [x] Implement automatic record counts.
- [x] Evaluate native Spark and Delta metric collection.
  - [x] Evaluate Spark Observation.
  - [x] Evaluate Delta operation metrics.
  - [x] Evaluate Spark execution metrics.
- [x] Implement explicit aggregation fallback.
- [x] Establish configurable audit persistence.
- [x] Establish audit failure behavior.
- [x] Verify audit functionality through automated tests.
- [x] Support configurable aggregation metrics.
  - [x] Sum.
  - [x] Minimum.
  - [x] Maximum.
  - [x] Average.
- [x] Distinguish unavailable metrics from zero values.
- [x] Support optional destination verification.

### Source Provenance

- [x] Define standard JSON provenance schema.
- [x] Implement reusable checksum functionality.
- [x] Support UTC acquisition timestamps.
- [x] Establish provenance location resolution.
- [x] Verify provenance functionality through automated tests.
- [x] Support independent source provenance recording.
- [x] Support association with pipeline execution identifiers.
- [x] Support configurable provenance persistence.

### Data Access

- [x] Define initial data access interface.
- [x] Implement basic read functionality.
  - [x] Support reading files.
  - [x] Support reading catalog tables.
  - [x] Support named input datasets.
  - [x] Support native Spark parameters and options.
  - [x] Integrate application logging.
  - [x] Integrate operational auditing.
  - [x] Integrate error handling.
  - [x] Verify read functionality through automated tests.

### Data Persistence

- [x] Define initial write interface.
- [x] Implement basic write functionality.
  - [x] Support writing named datasets to files.
  - [x] Support writing named datasets to managed Delta tables.
  - [x] Support native Spark parameters and options.
  - [x] Establish default overwrite behavior.
  - [x] Protect existing destination schemas.
  - [x] Separate persistence from manipulation logic.
  - [x] Integrate application logging.
  - [x] Integrate operational auditing.
  - [x] Integrate error handling.
  - [x] Verify write functionality through automated tests.

### Data Manipulation

- [x] Resolve repository-relative SQL file locations.
- [x] Define initial manipulation interface.
- [x] Implement basic SQL manipulation functionality.
  - [x] Load standalone SQL files.
  - [x] Execute SQL transformations.
  - [x] Expose named intermediate datasets.
  - [x] Support ordered manipulation steps.
  - [x] Avoid unnecessary intermediate persistence.
  - [x] Integrate application logging.
  - [x] Integrate operational auditing.
  - [x] Integrate error handling.
  - [x] Verify manipulation functionality through automated tests.

### Pipeline Execution

- [x] Define initial pipeline execution interface.
- [x] Coordinate reading, manipulation and writing.
- [x] Support independent processing stages.
- [x] Establish execution logging.
- [x] Establish execution status tracking.
- [x] Establish execution metadata reporting.
- [x] Verify persistent execution metadata in Databricks.
- [x] Verify preparation failure execution metadata.
- [x] Verify SQL joins between execution operations and audit records.
- [x] Establish failure propagation.
- [x] Establish and verify temporary dataset lifecycle.
  - [x] Implement explicit managed view scope and collision protection.
  - [x] Verify managed view lifecycle through isolated unit tests (14 passed).
  - [x] Verify successful and failed scoped pipeline execution in local Spark.
  - [x] Verify scope behavior and dependent DataFrame usage in Databricks.
- [x] Verify JSON-driven pipeline execution.
- [x] Verify pipeline execution through automated tests.

### Integration and Distribution

- [x] Verify execution in Databricks.
- [x] Verify native Spark parameter and option handling.
- [x] Verify independent read execution.
- [x] Verify read-to-write execution.
- [x] Verify operational logging.
- [x] Verify audit metric accuracy.
- [x] Verify audit failure behavior.
- [x] Verify error reporting.
- [x] Verify source provenance functionality.
- [x] Package core for consumption by a domain project.
- [x] Verify consumption by pigeon_research.
- [x] Verify Bronze ingestion using pigeon_research integration fixtures.
- [x] Transfer real-source Bronze ingestion acceptance to
  pigeon_research Phase 1. Real-source verification remains pending
  in the consuming project's roadmap.

### User Documentation

- [x] Establish a user-oriented documentation index.
- [x] Establish Getting Started documentation.
- [x] Document a configuration-driven pipeline example.
- [x] Document configuration scopes, properties, defaults and precedence.
- [x] Document public Python interfaces and independent processing.
- [x] Document application logging and execution metadata.
- [x] Document operational auditing and control totals.
- [x] Document error reporting and source provenance.
- [x] Document Databricks installation, execution and observed limitations.
- [x] Document troubleshooting guidance.
- [x] Verify the documented tutorial end to end in Databricks on the
  intended distributed core revision.

### Developer Onboarding

- [x] Reconcile outstanding architectural decisions and implementation gaps.
  - [x] Review Phase 1 decisions, implementation and remaining roadmap.
  - [x] Enforce configured local path boundaries under Decision 014 and
    verify with focused automated tests (15 passed on Linux).
  - [x] Verify full regression tests and Databricks configuration path
    containment on the updated revision.
- [x] Review user documentation against implemented functionality.
- [x] Document contributor setup, testing, packaging and distribution.
- [x] Update README and documentation navigation.

## Phase 2 - Core Expansion

### Pipeline Expansion

Initial support is already implemented in Phase 1. Checked items below
record implementation, not complete Databricks verification of expanded
scenarios. The remaining verification items are retained.

- [x] Support multiple input datasets.
- [x] Support multiple output datasets.
- [x] Coordinate reading, manipulation and writing.
- [x] Support manipulation without persistence.
- [x] Support SQL-generated datasets without input reads.
- [x] Support writing caller-provided datasets.
- [x] Support configurable native write modes.
- [ ] Verify partial failure behavior.
- [ ] Verify expanded pipeline execution through automated tests.

### Audit Expansion

Initial configured aggregation, submitted/committed counts and optional
destination verification are implemented. Native/runtime limitations and
expanded verification remain open.

- [x] Support configurable SQL audit expressions.
- [x] Support multiple metrics within a single aggregation.
- [x] Distinguish submitted and actual written record counts.
- [x] Support configurable destination verification.
- [ ] Verify audit metric precision.
- [ ] Verify audit behavior across supported write modes.
- [ ] Verify audit collection performance.
- [ ] Investigate and prevent Observation metric retrieval blocking for native no-op writes.
- [ ] Support explicit reader schemas and options for CSV destination verification.

### Data Quality

- [ ] Define standard JSON data quality configuration schema.
- [ ] Establish reusable data quality reporting.
- [ ] Integrate data quality with standard error reporting.
- [ ] Verify data quality functionality through automated tests.

### Integration

- [ ] Verify multiple-input pipeline execution.
- [ ] Verify sequential SQL manipulation.
- [ ] Verify independent output persistence.
- [ ] Verify multiple-output pipeline execution.
- [ ] Verify partial pipeline execution.
- [ ] Verify partial failure reporting.
- [ ] Verify expanded auditing functionality.
- [ ] Verify expanded core consumption by pigeon_research.

## Backlog

- [ ] Data modification operations.
- [ ] Incremental ingestion.
- [ ] Delta merge operations.
- [ ] Expanded schema validation.
- [ ] Explicit schema evolution.
- [ ] Additional input and output types.
- [ ] Platform monitoring integration.
- [ ] Deployment automation.
- [ ] Performance optimization.

- [ ] Support explicit cross-environment data access.
  - [ ] Allow reads from explicitly selected catalogs and storage locations.
  - [ ] Allow writes to explicitly selected catalogs and storage locations.
  - [ ] Retain the selected environment as the default.
  - [ ] Respect native platform permissions.
  - [ ] Record actual source and destination locations in operational records.
  - [ ] Update configuration validation and precedence rules.
  - [ ] Update architectural decisions and automated tests.

- [ ] Expand native Spark method support.
  - [ ] Support configurable DataFrame repartition and coalesce operations.
  - [ ] Evaluate dynamic invocation of native reader and writer methods.
  - [ ] Preserve native Spark behavior and developer flexibility.
