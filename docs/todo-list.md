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
- [ ] Verify local-to-Databricks development workflow.

## Phase 1 - Minimum Viable Core

### Configuration and Environment

- [ ] Establish environment configuration.
- [ ] Define initial JSON pipeline configuration schema.
- [ ] Implement configuration loading.
- [ ] Implement configuration validation.
- [ ] Resolve repository-relative SQL file locations.

### Application Logging

- [ ] Establish application logging.
  - [ ] Define logging configuration.
  - [ ] Support human-readable log formatting.
  - [ ] Support structured JSON log formatting.
  - [ ] Establish execution correlation identifiers.
  - [ ] Verify logging configuration through automated tests.

### Data Access

- [ ] Define initial data access interfaces.
- [ ] Implement basic read functionality.
  - [ ] Support reading files using Spark SQL.
  - [ ] Support reading catalog tables using Spark SQL.
  - [ ] Support named temporary input datasets.
  - [ ] Support multiple input datasets.
  - [ ] Verify read functionality through automated tests.

### Data Manipulation

- [ ] Define initial manipulation interface.
- [ ] Implement basic SQL manipulation functionality.
  - [ ] Load standalone SQL files.
  - [ ] Execute SQL transformations.
  - [ ] Expose named intermediate datasets.
  - [ ] Support ordered manipulation steps.
  - [ ] Avoid unnecessary intermediate persistence.
  - [ ] Verify manipulation functionality through automated tests.

### Data Persistence

- [ ] Define initial write interface.
- [ ] Implement basic write functionality.
  - [ ] Support writing named datasets to files.
  - [ ] Support writing named datasets to managed Delta tables.
  - [ ] Support multiple output datasets.
  - [ ] Separate persistence from manipulation logic.
  - [ ] Verify write functionality through automated tests.

### Pipeline Execution

- [ ] Define initial pipeline execution interface.
- [ ] Coordinate reading, manipulation and writing.
- [ ] Establish execution logging.
- [ ] Establish error handling.
- [ ] Establish temporary dataset lifecycle.
- [ ] Verify JSON-driven pipeline execution.
- [ ] Verify pipeline execution through automated tests.

### Integration and Distribution

- [ ] Verify execution in Databricks.
- [ ] Verify multiple-input pipeline execution.
- [ ] Verify sequential SQL manipulation.
- [ ] Verify independent output persistence.
- [ ] Verify multiple-output pipeline execution.
- [ ] Package core for consumption by a domain project.
- [ ] Verify consumption by pigeon_research.

## Backlog

- [ ] Data modification operations.
- [ ] Incremental ingestion.
- [ ] Delta merge operations.
- [ ] Schema validation.
- [ ] Schema evolution.
- [ ] Ingestion metadata.
- [ ] Additional input and output types.
- [ ] Pipeline auditing.
  - [ ] Define operational audit schemas.
  - [ ] Implement configurable audit persistence.
  - [ ] Establish operation metrics.
  - [ ] Verify audit failure behavior.
- [ ] Platform monitoring integration.
- [ ] Deployment automation.
- [ ] Performance optimization.daaw