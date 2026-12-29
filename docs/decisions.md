# Data Engineering Core - Architectural Decisions

## 001 - Project Purpose

The data_engineering_core project provides reusable data engineering
functionality across independent domain projects.

Core responsibilities include:

- Reading data.
- Writing data.
- Modifying persisted data.
- Environment management.
- Configuration loading and validation.
- Pipeline execution and coordination.
- Generic data validation mechanisms.
- Operational logging and auditing.
- Execution metadata management.
- Standardized error reporting.
- Source provenance contracts and utilities.

The core shall not contain domain-specific business logic.

- The core shall provide reusable capabilities rather than
  impose unnecessary project-independent processing policies.
- The consuming project shall determine how those capabilities
  are configured and used.

## 002 - Technology-Independent Naming

- Repository and package names shall describe functional
  responsibilities rather than technologies or vendors.
- Platform-specific implementations shall reside below
  the core package boundary.
- Additional platform abstractions shall not be introduced
  without a demonstrated requirement.

- Generic Spark processing shall remain separate from
  platform-specific integration.
- Databricks-specific authentication, administration, utilities,
  initialization, storage integration and operational metrics
  shall belong to platform integration.
- Generic Spark functionality shall not require a
  Databricks-specific abstraction.
- Portability shall not unnecessarily restrict access to
  native platform capabilities.

## 003 - Execution Platform

- Databricks shall be the initial supported execution platform.
- Python, PySpark and SQL shall be the primary implementation
  languages and processing interfaces.
- Delta Lake shall be the primary structured storage format.
- Unity Catalog shall be the primary catalog and governance system.

## 004 - Cloud Portability

- The project shall remain cloud-agnostic where practical.
- Cloud-specific storage paths, credentials and infrastructure
  configuration shall not be hardcoded into reusable logic.
- Supporting additional execution platforms is not an
  immediate requirement.

## 005 - Repository Boundaries

- The core shall not depend on any consuming domain project.
- Domain projects shall consume the core through defined
  and documented interfaces.
- Project-specific schemas, business keys, transformations
  and configuration values shall belong to the consuming project.
- Operational analysis, reporting, dashboards and visualization
  shall remain outside the core.
- The core shall define reusable operational metadata contracts
  without imposing project-specific reporting requirements.
- Physical storage locations, retention policies and domain-specific
  data quality requirements shall be defined by the consuming project.

- Guardrails shall be configurable capabilities provided
  by the core and selected by the consuming project.
- The core shall enforce configured policies and its
  public interface contracts.
- Native platform permissions shall remain applicable.
- Schema protection, schema evolution, data quality,
  auditing, environment access, persistence, partitioning,
  retention and monitoring policies shall remain
  project-controlled where applicable.

## 006 - Development and Version Control

- Git shall be the source of truth for code and documentation.
- Local development shall use isolated Python environments.
- Python packaging shall use pyproject.toml.
- Reusable functionality shall reside in importable modules
  rather than being implemented exclusively in notebooks.
- Databricks shall provide the primary execution and
  integration testing environment.
- Source control shall contain code, SQL, configuration definitions,
  documentation and appropriate synthetic test fixtures.
- Acquired data, processed data, operational logs, audit records,
  error records, execution metadata and acquired provenance records
  shall remain outside source control.
- Runtime execution shall not require access to Git.

## 007 - Professional Relevance

- Technology selection shall favor mature, actively supported
  and professionally relevant tools and practices.
- Cutting-edge technology is not a project requirement.
- Experimental features shall require a demonstrated need
  and an explicit architectural decision.
- Professional standards shall be applied proportionately
  to the size and complexity of the project.

## 008 - Engineering Quality

Implementation shall prioritize:

- Maintainability.
- Reliability.
- Testability.
- Reproducibility.
- Idempotency.
- Data quality.
- Traceability.
- Security.
- Cost awareness.

Credentials shall never be committed to source control.

## 009 - Certification Alignment

- The project shall provide practical experience relevant
  to Databricks Data Engineer certifications.
- Certification objectives may inform implementation decisions
  but shall not override project requirements.
- Obtaining certification is optional.

## 010 - Development Governance

- The TODO list shall define the development roadmap.
- Architectural decisions shall govern implementation.
- Changes shall be small, inspectable and independently
  testable where practical.
- New dependencies, architectural boundaries and major
  design changes shall be discussed before implementation.
- Reusable functionality shall be developed incrementally
  in response to demonstrated requirements.
- A TODO item shall not be marked complete until its
  acceptance requirements have been satisfied.

- Development shall favor coherent, maintainable implementations
  over unnecessary fragmentation of related functionality.
- Speculative abstractions, redundant validation and
  unnecessary restrictions shall be avoided.
- Operational capabilities shall be developed against
  working data processing functionality.
- Known implementation limitations shall remain visible
  in the development roadmap.
- Architectural decisions shall be reconciled when practical
  implementation demonstrates a better approach.

## 011 - Logging and Operational Auditing

- Application logging, operational auditing and platform monitoring
  shall be treated as distinct responsibilities.
- Application logging shall use the Python standard logging library.
- Structured JSON shall be the standard logging format.
- Application logging shall default to INFO level.
- Console logging shall be enabled by default.
- Persistent logging shall be configurable and shall not be
  required by default.
- Application logging shall always be available.
- Reusable modules shall use named loggers and shall not
  automatically configure the root logger.
- Logging configuration shall be controlled by the consuming
  application's entry point.
- Logging timestamps shall use UTC.
- Logging shall support batch, execution, correlation and operation
  identifiers, pipeline identification, execution duration and
  exception information.
- Operation durations shall be captured where applicable.
- Exception logging shall include stack traces where available.
- The core shall define logging schemas, filename conventions
  and location resolution mechanisms.
- Physical log storage locations and retention policies shall
  be defined by the consuming project.
- Operational auditing shall use structured, persistent and
  queryable records where required.
- The core shall provide auditing mechanisms without requiring
  persistent audit records for every operation.
- Operational metadata shall remain logically separate from
  domain data.
- Logging and auditing shall not expose credentials, secrets
  or sensitive record contents.
- Logging shall not introduce unnecessary data processing
  or materially increase processing costs.
- Native platform monitoring capabilities shall be utilized
  where appropriate.
- Logging and auditing functionality shall be developed
  incrementally in response to actual operational requirements.
- Logging configuration shall support level, console and persistent properties.
- Default logging configuration shall use INFO level, enabled console logging and disabled persistent logging.
- Operational storage locations shall be supplied through environment configuration.
- Structured JSON formatting and filename generation shall remain core responsibilities.
- Logging shall support hierarchical logger names.
- Logging levels may be configured by logical namespace.
- Named loggers shall use the native Python logging library.
- Execution-specific logging levels shall follow hierarchical
  namespace inheritance without requiring separate global logger
  settings for each execution.
- Instrumented operations shall capture elapsed durations for
  successful and failed execution.
- Duration measurement shall not force Spark evaluation.
- Reusable instrumentation shall preserve native function
  arguments, return values and exceptions.
- Input parameter capture shall be configurable and disabled
  by default.
- Developers shall explicitly select parameters eligible for
  capture.
- Parameter capture shall support selected structured values
  without inspecting arbitrary processing objects.
- Logging failures shall not obscure original processing exceptions.
- Execution logging shall isolate records belonging to separate
  execution contexts.
- Persistent application logs shall use JSON Lines with
  execution-specific filenames.
- Pipeline preparation records shall be retained until effective
  logging configuration is available.

## 012 - SQL-First Data Processing

- Spark SQL shall be the preferred language for data
  transformation and manipulation.
- Reading, manipulation and writing shall be separate
  logical responsibilities.
- Reading, manipulation and writing shall be independently
  executable where their required inputs are available.
- A pipeline shall not be required to perform all three
  processing stages.
- Domain-specific transformation SQL shall reside in standalone
  SQL files under source control.
- JSON configuration shall define named input locations,
  ordered manipulation steps and named output locations.
- Manipulation steps shall reference logical datasets rather
  than physical storage locations.
- Each manipulation step may expose a named intermediate
  dataset for use by subsequent steps.
- Manipulation shall not require intermediate data persistence.
- Persistence shall be controlled independently of
  transformation logic.
- The core shall provide reusable mechanisms for configuration
  loading, validation, data access, SQL execution, persistence,
  logging and configurable operational auditing.
- Multiple inputs, manipulation steps and outputs shall be
  supported by the configuration model.
- Python and the DataFrame API may be used where SQL is
  insufficient or where programmatic operations provide
  a demonstrated advantage.
- Unnecessary intermediate computation and persistence
  shall be avoided.
- Configuration schemas and execution interfaces shall
  evolve through practical validation.

- SQL-first does not mean SQL-only.
- Spark DataFrames shall provide the standard dataset
  representation throughout Spark processing.
- Named dataset collections shall use Python dictionaries
  containing DataFrames.
- SparkSession objects shall be supplied explicitly
  where required.
- Named DataFrames may be registered as temporary views
  for SQL processing.
- Native Spark and Python functionality shall remain
  available to developers.
- Supporting functionality such as configuration, source
  acquisition, logging, provenance and execution metadata
  shall not be required to use DataFrames.

## 013 - Automated Testing Standards

- Automated tests shall be developed alongside implementation.
- Tests shall verify public interfaces, expected behavior,
  failure conditions and relevant edge cases.
- Related tests shall be logically grouped by the
  functionality being tested.
- Test cases shall favor explicit, descriptive names and
  readability over minimizing source code length.
- Duplicated test setup shall be reduced through reusable
  fixtures or helper functions where doing so improves
  maintainability.
- Distinct test scenarios shall not be removed solely because
  they exercise similar implementation paths.
- Public interfaces shall be tested independently of their
  internal implementation relationships.
- Parameterized tests may be used where they improve
  readability without obscuring the behavior being verified.
- Tests shall remain independently executable and shall not
  unnecessarily depend on execution order or shared mutable state.
- External infrastructure shall not be required for unit tests
  unless the functionality being tested specifically requires
  integration with that infrastructure.
- Test execution performance shall be optimized in response
  to demonstrated requirements rather than speculative concerns.
- Existing automated tests shall pass before implementation
  changes are considered complete.

## 014 - Environment Configuration

- Environment configuration shall be logically separate
  from pipeline configuration.
- Environment configuration shall determine where
  processing occurs.
- Pipeline configuration shall determine what
  processing occurs.
- Project-wide configuration shall establish common defaults
  and project-specific standards.
- Environment configuration shall provide environment-specific
  infrastructure and physical storage locations.
- Execution environments shall be explicitly selected by
  the consuming application.
- The core shall not automatically select a production
  environment.
- Missing or unknown environment selections shall be rejected.
- Environment names and project-specific configuration values
  shall be defined by the consuming project.
- The core shall provide reusable mechanisms for environment
  selection and configuration resolution.
- JSON shall be the initial configuration format.
- Configuration files shall be resolved within explicitly
  designated configuration directories.
- Configuration resolution shall not permit access to files
  outside the designated configuration directory.
- Configuration-driven preparation shall keep project configuration
  and configured directories within the resolved project root.
  Pipeline configuration shall remain within its configured directory.
- Configured SQL file paths shall remain within the project root.
  Directory containment shall be checked after local path resolution,
  including symbolic links. Caller-supplied absolute paths to project
  or pipeline configuration remain permissible inside their respective
  boundaries; JSON-configured relative paths remain relative.
- Independent file readers and independent SQL file execution shall
  remain available for explicit caller-supplied filesystem paths.
- Explicit configuration values shall override applicable defaults.
- Pipeline configuration shall not silently redirect processing
  to another execution environment.
- Environment-specific infrastructure values shall not be
  hardcoded into reusable processing logic.
- Credentials and secrets shall not be stored in
  source-controlled configuration files.
- Environment configuration shall be developed incrementally
  in response to demonstrated requirements.
- Environment configuration shall define the catalog
  and storage root.
- Environment configuration shall define operational
  storage locations for logs, audits, errors, execution
  metadata, source provenance and data quality records.
- Relative storage locations shall be resolved against
  the configured storage root.
- Remote storage location resolution shall remain separate
  from local filesystem path resolution.
- Unity Catalog shall be the initial implementation
  without hardcoding Unity Catalog storage paths into
  reusable processing logic.
- Project configuration shall define project-relative
  directories for environment configurations, pipeline
  configurations and SQL files.
- Project directory organization shall remain independent
  of physical data storage organization.

- Configuration serialization and configuration processing
  shall remain separate responsibilities.
- Python dictionaries shall provide the standard
  in-memory configuration representation.
- Additional configuration loaders may be introduced
  independently of configuration resolution, precedence
  and validation.
- Explicit cross-environment access may be supported
  subject to native platform permissions.
- The selected environment shall remain the default
  when no explicit alternative is supplied.

## 015 - Native Spark Integration

- Read and write operations shall be constructed dynamically
  from resolved configuration.
- Native Spark functionality shall be preferred over
  custom implementations.
- Required parameters shall be supplied through explicit
  configuration or resolved configuration values.
- Dedicated Spark parameters shall retain their native
  Spark names wherever practical.
- Format-specific reader and writer options shall be passed
  through the options object.
- Explicit configuration values shall override applicable
  configured defaults.
- Parameters without configured values shall defer to native
  Spark behavior where appropriate.
- The core shall not maintain an exhaustive registry of
  supported Spark reader and writer options.
- Configuration validation shall focus on the framework's
  configuration contract rather than duplicating Spark's
  internal validation.
- Custom read and write functionality shall remain possible
  when native Spark functionality is insufficient.
- The SQL-first processing preference established in
  Decision 012 shall remain in effect.
- Unnecessary abstractions and format-specific implementations
  shall be avoided.
- The read module shall provide the public interface
  for reusable read operations.
- Data readers shall return Spark DataFrames by default.
- Readers returning alternative object types shall use
  explicit names such as json_as_dict.
- Function names shall follow Python snake_case conventions
  and favor descriptive names over abbreviations.
- Specialized reader implementations may be delegated to
  separate modules while preserving the public read interface.
- Native Python libraries shall be preferred for reading
  non-Spark objects where appropriate.
- Configuration loading shall reuse the general-purpose
  reader functionality without requiring a Spark session.

- Native parameters and options shall be passed through
  wherever supported by the underlying interface.
- The core shall not maintain exhaustive registries of
  native parameters, options or supported formats.
- Format-specific convenience functions shall delegate
  to general-purpose implementations where practical.
- Developers should not require core modifications for
  ordinary native parameter and option usage.
- Additional native methods may be supported as actual
  requirements arise.
- Dynamic method invocation is not an initial requirement.
- Spark-specific type annotations may be introduced without
  requiring a local Spark installation for ordinary unit tests.

## 016 - Audit Collection and Performance

- Auditing shall be enabled by default.
- Record counts shall be collected automatically when
  auditing is enabled.
- Record counts shall be collected for read operations,
  manipulation results and write operations.
- Additional audit metrics shall be configurable using
  native SQL expressions.
- Additional configured metrics shall supplement default
  record counts.
- Auditing shall be configurable at the project, pipeline,
  operation and execution levels.
- Auditing may be temporarily disabled for troubleshooting.
- Disabling auditing shall not disable logging, error handling
  or data quality enforcement.
- Audit collection shall favor native Spark and Delta
  functionality, including Spark Observation, Delta operation
  metrics and Spark execution metrics.
- Metrics shall be collected during existing processing
  wherever practical.
- Additional data scans and redundant computations
  shall be minimized.
- Multiple audit metrics shall be collected together
  wherever practical.
- Explicit aggregation shall remain available when reliable
  native metrics cannot be obtained.
- Caching solely for auditing shall require a demonstrated
  performance benefit.
- Audit metrics shall retain their accuracy, meaning
  and precision.
- Attempted write counts, actual write counts and destination
  counts shall remain distinguishable.
- Unavailable metrics shall not be represented as zero.
- Destination verification shall be configurable rather
  than requiring an automatic destination reread.
- Audit collection mechanisms shall be transparent to
  the consuming project.
- Audit collection shall remain separate from reconciliation
  and data quality enforcement.
- Automatic reconciliation shall not be an initial requirement.
- Audit collection failures shall fail execution by default.
- Persistent audit storage and retention shall remain
  project-controlled.
- The effectiveness and compatibility of audit collection
  mechanisms shall be verified through Databricks
  integration testing.
- Audit configuration shall support enabled, persistent,
  metrics and verify_destination properties.
- Audit collection shall default to enabled.
- Persistent auditing and independent destination
  verification shall default to disabled.
- Additional metrics shall use named native SQL expressions.
- Default record counts shall not require explicit
  configuration.

The initial operational auditing implementation establishes
the following collection behavior:

- Reads and named manipulation results use explicit aggregation.
- Supported writes use Spark Observation.
- Unsupported Observation expressions and ignore-mode writes use
  explicit aggregation before writing.
- Delta transaction metrics are correlated using unique write identifiers.
- Caller-supplied Delta userMetadata is preserved within a JSON envelope.
- Optional destination verification uses independent aggregation.
- Reserved metric names are case-insensitive.
- Available null values, zero values and unavailable metrics remain distinct.
- Decimal audit values are serialized as strings to preserve precision.

Persistent audit records use a versioned JSON schema and unique audit
identifiers. Records are stored individually under UTC date directories.

Audit failures propagate to the caller. Completed data writes are not
automatically repeated or rolled back.

Explicit aggregation and destination verification do not guarantee
a shared transactional snapshot.

The initial implementation has been verified through automated unit
tests, local Spark integration tests and Databricks integration.

## 017 - Cross-Platform Development

- Native development on Linux, Windows and macOS
  shall be supported.
- WSL shall be optional.
- Shared code and development tooling shall favor
  platform-independent functionality.
- Operating-system-specific dependencies shall be avoided
  unless justified by a demonstrated requirement.
- Local filesystem paths and remote data storage locations
  shall be handled according to their respective environments.
- Local filesystem handling shall favor platform-independent
  Python functionality.
- Source files shall use UTF-8 encoding and consistent
  LF line endings.
- Automated unit testing shall verify compatibility across
  supported operating systems.
- Databricks shall remain the authoritative environment
  for platform-specific integration testing.
- Developers shall not be required to use a particular
  IDE, shell or operating system.
- Local Spark installation shall not be required for
  ordinary development and unit testing.
- Local Spark integration testing shall be supported
  through optional development dependencies.
- Local Spark tests shall be skipped when PySpark
  is not installed.
- Local Spark integration testing shall supplement,
  rather than replace, Databricks integration testing.

## 018 - Pipeline Configuration Contract

- JSON shall be the initial supported pipeline
  configuration file format.
- Each pipeline shall have a required name and may have
  an optional description.
- Input definitions shall use a named object identified
  by the in property.
- Manipulation definitions shall use an ordered array
  identified by the manipulate property.
- Output definitions shall use a named object identified
  by the out property.
- Each processing section shall be optional.
- Omitted or empty processing sections shall be skipped.
- A pipeline shall contain at least one processing operation.
- Input datasets and manipulation results shall be accessible
  through logical dataset names.
- Manipulation steps shall reference standalone SQL files
  and may expose named result datasets.
- Output definitions shall identify the logical dataset
  to be persisted.
- Configuration validation shall verify required properties
  and logical dataset references.
- Ambiguous or duplicate logical dataset definitions shall
  be rejected unless explicitly supported.
- SQL shall remain the primary mechanism for expressing
  transformation logic.
- Configuration shall not introduce a separate transformation
  language or arbitrary Python execution mechanism.
- Project-wide defaults shall be configurable.
- Environment-specific defaults shall override applicable
  project-wide defaults.
- Explicit pipeline and operation values shall override
  applicable defaults without silently changing the
  selected environment.
- Native Spark behavior shall be retained where no applicable
  configuration value or framework default exists.
- Configuration properties and extension mechanisms shall
  be introduced incrementally in response to demonstrated
  requirements.
- Named input definitions shall establish temporary Spark
  views using their logical dataset names.
- Named manipulation results shall be exposed as temporary
  Spark views.
- Output source references shall identify logical datasets
  available within the execution scope.
- Configuration defaults shall support general operation
  defaults and format-specific defaults.
- Format-specific defaults shall override general operation
  defaults within the same configuration level.
- Individual options shall be merged according to
  configuration precedence rather than replacing the
  entire options object.
- Configuration shall favor native Spark behavior and
  avoid unnecessary framework-specific parameters.
- Higher-priority scalar configuration values shall
  replace lower-priority values.
- Configuration objects shall be merged recursively.
- Higher-priority arrays shall replace lower-priority
  arrays rather than append to them.
- Empty arrays shall clear inherited array values.
- Empty objects shall retain inherited properties.
- Omitted properties shall inherit applicable
  lower-priority values.
- Explicit false and zero values shall be respected.
- Explicit null values shall be rejected unless
  specifically supported by the configuration contract.
- Configuration merging shall apply only to eligible
  defaults and settings, preserving configuration
  ownership boundaries.
- Unknown framework configuration properties shall
  be rejected.
- Native Spark parameters and options shall remain
  extensible without an exhaustive framework registry.
- Core defaults shall be limited to established framework
  defaults and necessary native Spark parameters.
- Project, environment and pipeline defaults may supply
  any applicable operation attribute.
- Required operation attributes shall be validated after
  configuration precedence resolution.
- Inherited operation attributes shall use the selected
  environment unless an alternative is explicitly configured.

- Configuration validation shall enforce the framework
  contract independently of its serialization format.
- Configuration and execution metadata shall use Python
  dictionaries.
- Established framework defaults shall remain overridable
  where the configuration contract permits.
- Additional defaults shall not be introduced without
  a demonstrated requirement.

## 019 - Pipeline Identification and Execution Metadata

- Each pipeline shall have a defined pipeline name.
- Each execution shall receive a unique execution identifier.
- Execution identifiers shall use UUIDs.
- Batch identifiers shall associate related pipeline executions.
- A batch identifier may be supplied by the caller; otherwise
  a UUID4 shall be generated.
- Correlation identifiers shall be optional caller-defined strings
  and shall remain null when not supplied.
- Each configured processing operation shall receive a unique
  runtime UUID4 operation identifier.
- Operation metadata shall include its logical name, processing
  type, sequence and status.
- Operation identifiers shall remain distinct from logical names.
- The operation manifest shall identify configured operations in
  execution order and distinguish successful, failed and
  unexecuted operations.
- Execution metadata shall identify the project, pipeline
  and selected environment.
- Execution metadata shall include start time, completion time
  where available and execution status.
- Execution timestamps shall use UTC.
- Execution metadata shall identify the installed core
  package version.
- Project and core Git commit identifiers may be supplied
  by the caller or deployment process.
- Git commit identifiers shall remain optional.
- Execution shall not depend on the availability of Git.
- Execution metadata shall be available to logging,
  auditing and error reporting mechanisms.
- Execution metadata shall be returned or otherwise made
  available to the consuming application.
- Persistent execution metadata storage shall remain
  project-controlled through environment storage configuration.
- Completed execution metadata shall use versioned JSON records,
  stored individually by UTC start date and execution identifier.
- Execution records shall use exclusive file creation.
- Operational records shall reuse applicable batch, execution,
  correlation and operation identifiers.
- Pipeline identification shall support hierarchical,
  dot-separated logical namespaces.
- Namespace organization shall be defined by the project
  without imposing a specific data architecture.
- Pipeline namespaces shall be included in associated
  operational records.
- Logical namespaces shall remain independent of physical
  catalog, schema and table names.

## 020 - Data Quality

- Data quality enforcement shall remain distinct from
  operational auditing.
- The core shall define a standard JSON configuration
  contract for data quality rules.
- The core shall define reusable mechanisms for reporting
  data quality violations.
- Native SQL expressions and standalone SQL files shall
  be preferred for expressing data quality rules.
- Domain-specific rules, thresholds and responses to
  violations shall be defined by the consuming project.
- The core shall not impose medallion-specific data
  quality policies.
- Audit and data quality metrics shall be collected
  together wherever practical and appropriate.
- Data quality functionality shall be developed incrementally
  in response to demonstrated project requirements.
- Quarantine frameworks and predefined validation libraries
  shall not be initial requirements.

## 021 - Error Handling and Reporting

- Invalid configuration shall fail before data processing.
- Read, manipulation and write failures shall stop
  pipeline execution.
- Audit collection failures shall fail execution by default.
- Data quality violations shall follow project-defined policies.
- The core shall report execution failures through
  application logging.
- The core shall define a common JSON error reporting
  contract for technical and data quality errors.
- Error records shall include applicable execution metadata,
  operation identification, timestamps, error classification,
  error messages and additional details.
- The core shall define error filename conventions,
  location resolution and writing mechanisms.
- Physical error storage locations and retention policies
  shall be defined by the consuming project.
- Original exceptions shall be propagated to the caller.
- Error reporting failures shall not obscure or replace
  the original execution failure.
- Failed execution shall not be reported as successful.
- Execution metadata shall distinguish successful, failed
  and unexecuted operations.
- Configuration preparation failures shall be represented as
  failed executions when operational storage can be resolved.
- Pipeline identity may be unavailable during preparation failures.
- Failures in execution metadata initialization shall produce an
  independent structured error incident when the explicitly selected
  environment's validated error storage can be resolved.
- The incident shall preserve known caller-supplied identifiers and
  resolved project identity. Unavailable identifiers and execution
  metadata shall remain null; no execution record shall be fabricated.
- Initialization failure incidents shall use the existing error schema
  and the filename uninitialized_<error_id>.json.
- Failure to resolve storage, configure fallback logging or persist an
  initialization incident shall not replace the original exception.
- Completed operation audit records shall remain available after
  subsequent processing failures.
- Successful independent writes shall be preserved when
  subsequent operations fail.
- Automatic rollback across independent destinations
  shall not be required.
- Automatic retries within the core shall not be an
  initial requirement.
- Scheduling and job-level retries shall remain the
  responsibility of the orchestration platform.
- Recovery and reprocessing policies shall remain
  project-controlled.
- Custom exception hierarchies shall require a demonstrated
  implementation need.

- Native exceptions shall propagate unless additional
  handling provides demonstrated operational value.
- Error reporting shall supplement rather than replace
  native exception behavior.

- Error records shall use a versioned JSON contract and
  unique error identifiers.
- Error persistence shall be enabled by the configured
  environment error storage location.
- Error records shall use exclusive file creation.
- Native exception messages shall not be automatically
  persisted because they may contain sensitive information.
- Error records shall use formatted JSON with one incident
  per file.

## 022 - Source Provenance

- The core shall define a standard JSON contract for
  source provenance metadata.
- Source provenance shall remain distinct from processing
  lineage and operational auditing.
- The provenance contract shall support source identification,
  source location, source version, original filename,
  source references, acquisition timestamps, acquisition
  methods and checksums.
- Provenance attributes that are unavailable shall not
  be fabricated.
- Acquisition timestamps shall remain distinct from
  processing timestamps.
- Acquisition methods shall distinguish downloaded data
  from manually transcribed data where applicable.
- Checksums shall identify the file contents to which
  they apply.
- The checksum algorithm shall be identifiable.
- The core shall provide reusable checksum calculation,
  timestamp generation and location resolution utilities.
- Source identification, acquisition and preservation
  shall remain project responsibilities.
- Physical provenance storage locations and retention
  policies shall be defined by the consuming project.
- Provenance metadata shall not be mandatory for pipelines
  that do not acquire source data.
- Native platform lineage capabilities shall be utilized
  where appropriate.
- A custom lineage system shall not be introduced without
  a demonstrated requirement.

The initial provenance implementation establishes:

- A versioned JSON contract with unique provenance identifiers.
- Explicit creation_timestamp and acquisition.timestamp fields.
- Timezone-aware acquisition timestamps normalized to UTC.
- Null values for unavailable optional provenance attributes.
- Required source names.
- Project-defined acquisition methods.
- Incremental file checksum calculation using SHA-256 by default.
- Optional association with existing execution metadata, including
  applicable batch, execution, correlation and operation identifiers.
- Independent provenance recording without Spark.
- Explicit caller-controlled persistence, disabled by default.
- Individual JSON records partitioned by UTC creation date.
- Exclusive file creation to prevent overwriting existing records.

Checksum calculation operates on filesystem-accessible files,
including Unity Catalog volumes. Remote acquisition remains
a project responsibility.

Checksum and persistence failures propagate to the caller.

The initial implementation is verified through automated unit
tests and Databricks integration.

## 023 - Dataset Lifecycle and Persistence

- New consuming pipelines shall use an explicit managed temporary
  view scope covering processing and any subsequent consumption of
  dependent lazy DataFrames.
- Managed scopes shall use the supplied Spark session. They shall
  create local temporary views without replacing existing views,
  track only successful registrations and drop only those tracked
  views in reverse registration order when leaving the scope.
- Existing unscoped calls shall retain caller-managed Spark
  createOrReplaceTempView behavior for compatibility. The core shall
  not automatically drop views on return from pipeline.run because
  dependent DataFrames may still require their names.
- The managed scope shall neither force materialization or caching
  nor persist intermediate data implicitly. Callers shall not
  modify or replace owned view names while a managed scope is active.
  Concurrent use of a shared Spark session is not isolated by the scope.
- Cleanup shall be attempted on normal and exceptional exit. A cleanup
  failure shall propagate after otherwise successful scope processing;
  on processing failure, cleanup errors shall not replace the original
  exception. Cleanup is outside the individual pipeline execution
  metadata lifecycle and shall not retroactively change its status.
- Nested managed scopes in the same execution context are not supported.
  Use sequential scopes when reusing the same logical view names.
- Intermediate dataset persistence shall require explicit
  configuration or a demonstrated processing requirement.
- Named intermediate datasets shall remain available to
  subsequent operations within their applicable execution scope.
- Persisted intermediate datasets shall not be automatically
  deleted solely because an execution fails.
- Output persistence shall default to overwrite unless
  explicitly configured otherwise.
- Alternative native write modes shall be supported
  where applicable.
- Managed Delta tables shall be the default structured
  table persistence mechanism.
- Native Spark partitioning and compression functionality
  shall be utilized where applicable.
- Existing typed datasets shall retain their data types
  unless explicitly transformed.
- Creating a new destination shall not require unnecessary
  schema conversion.
- Destination schema changes shall follow configured
  project policies and native platform behavior.
- Automatic schema evolution shall not be enabled by default.
- File persistence shall respect native Spark output
  behavior without requiring single-file output or
  guaranteed record ordering.
- Source acquisition and preservation shall remain distinct
  from ordinary pipeline output persistence.
- Original acquired source data shall not be automatically
  overwritten or deleted by the core.
- Dataset retention and deletion policies shall be defined
  by the consuming project.
- Persisted datasets shall not be deleted solely on the
  basis of their names.
- Automatic physical data cleanup and Delta VACUUM
  operations shall not be imposed by the core.
- Retention and cleanup operations shall remain distinct
  from ordinary pipeline execution.
- Physical deletion and cleanup operations shall be
  appropriately logged.
- Required historical data preservation shall remain
  distinct from physical storage version retention.

- Managed Delta persistence shall be a default rather
  than a permanent restriction on supported table types.
- Destination schema protection shall be configurable.
- The core shall provide schema protection mechanisms
  without imposing unnecessary project-independent policies.

The initial destination schema protection mechanism relies
on native Delta schema enforcement.

- Native overwriteSchema and mergeSchema options remain
  available through explicit configuration.
- The core does not implicitly enable schema evolution
  or schema replacement.
- Native schema enforcement failures propagate to the caller.
- A custom schema comparison mechanism is not required
  for the initial implementation.

Databricks integration verified:

- Creation of typed managed Delta destinations.
- Rejection of incompatible data type changes.
- Rejection of unauthorized column additions.
- Preservation of existing destination data and schema
  following rejected writes.
- Explicitly authorized schema replacement.

Native enforcement remains subject to platform behavior,
write modes and applicable platform configuration.
Strict schema equality is not imposed by the core.

## 024 - Comments and Documentation Standards

- Authored source files shall include a standard file
  header where the language supports comments.
- File headers shall identify the original author,
  initialization date and file description.
- Original author and initialization date values shall
  remain unchanged throughout the file's lifecycle.
- Dates in source comments shall use YYYYMMDD format.
- File descriptions shall provide concise statements
  of purpose.
- Header structure shall remain consistent across languages
  using their native comment syntax.
- Significant inline change comments shall use the format
  author - date - reason.
- Ordinary explanatory comments shall not require
  authorship or date information.
- Comments shall explain nonobvious reasoning, assumptions,
  business logic and technical workarounds.
- Comments shall not unnecessarily restate self-explanatory code.
- Public interfaces shall be documented using language-native
  documentation conventions.
- Python public interfaces shall use appropriate docstrings.
- User documentation shall distinguish configuration-driven execution
  from independent public functions and describe parameters, defaults,
  returns, failure behavior, operational integration and known limits.
- Configuration reference documentation shall identify property types,
  required values, defaults, applicable scopes and precedence.
- User guides shall be distinguished from contributor setup and
  architecture/governance documentation. Examples shall use safe
  development data and explain destructive persistence behavior.
- Verification evidence shall distinguish implemented functionality,
  tested platform behavior and outstanding requirements.
- JSON shall remain standards-compliant without introducing
  nonstandard comment syntax.
- Descriptive JSON properties may be used where supported
  by the applicable configuration contract.
- Per-file change logs shall not be required.
- Git shall remain the authoritative modification history.
- Architectural reasoning shall remain documented in
  project decisions.

## 025 - Pipeline Execution and Coordination

- The pipeline module shall provide the public interface
  for configuration preparation and pipeline coordination.
- Configuration preparation shall remain independently
  executable through pipeline.prepare.
- Processing coordination shall remain independently
  executable through pipeline.execute.
- Complete pipeline execution shall be coordinated
  through pipeline.run.
- Configuration preparation shall succeed before
  data processing begins.
- Processing shall execute in read, manipulate and
  write order.
- Individual processing stages shall remain optional.
- Omitted or empty processing stages shall be skipped.
- Complete pipeline execution shall require at least
  one configured processing operation.
- Independent processing functions may perform no work
  when no applicable operations are supplied.
- Caller-provided DataFrames shall be supported.
- Execution lifecycle management shall remain separate
  from individual processing operations.
- Complete pipeline execution shall initialize execution metadata
  before configuration preparation and track configured operations
  after preparation succeeds.
- Completed execution metadata shall be persisted when the
  configured execution storage location can be resolved.
- Successful execution shall make execution metadata
  and named datasets available to the caller.
- Processing failures shall stop subsequent operations
  and propagate the original exception.
- Temporary dataset isolation and cleanup shall not
  interfere with unrelated caller-owned datasets.
- Operational reporting shall be integrated without
  unnecessarily coupling individual processing modules.
