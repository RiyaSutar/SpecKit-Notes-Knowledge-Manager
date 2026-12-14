<!--
Sync Impact Report
Version change: unratified template -> 1.0.0
Modified principles: template placeholders -> seven project-specific principles
Added sections: Technology Constraints; Development Workflow
Removed sections: none
Follow-up TODOs: none
-->

# Notes & Knowledge Manager Constitution

## Core Principles

### I. Simplicity First

- Every design MUST use the simplest approach that meets the documented requirement.
- New dependencies and abstractions MUST have a documented need that existing tools cannot meet
  reasonably; speculative features and frameworks MUST NOT be introduced.
- Code and project structure MUST remain understandable to a beginner.

### II. User-Friendly Interface

- The Streamlit interface MUST provide clear labels and feedback for each user-facing action.
- Interactive controls MUST be keyboard operable and have meaningful accessible labels.
- Validation and operation failures MUST display a clear, actionable message without exposing
  private data or implementation secrets.

### III. Data Integrity

- Note inputs MUST be validated before persistence; invalid input MUST NOT alter saved data.
- Updates MUST preserve unrelated notes and unchanged fields. Deletion MUST require explicit
  confirmation and remove only the selected note.
- Storage writes MUST protect the last valid saved data against interrupted or failed writes;
  read and write failures MUST be reported rather than silently replaced with empty data.
- Changes to the storage format MUST preserve existing notes and include a tested migration when
  required.

### IV. Modular Architecture

- UI, business logic, data models, and storage responsibilities MUST be separated into distinct
  modules or layers with explicit interfaces.
- Business rules and storage operations MUST be testable without running the Streamlit interface.
- Module boundaries MUST remain as simple as the current requirements permit.

### V. Test-Driven Quality

- Each functional change MUST have pytest tests covering its behavior, relevant validation,
  failure handling, and edge cases.
- Tests for new or changed behavior MUST be written and observed to fail before implementation,
  then pass after implementation; existing relevant tests MUST also pass.
- Persistence changes MUST include tests demonstrating preservation of unrelated saved data and
  handling of failed reads or writes.

### VI. Security and Privacy

- Credentials, API keys, private configuration, and personal note data MUST NOT be committed.
- User data MUST remain local in the initial version and MUST NOT be transmitted to an external
  service without an explicit, approved change in scope and user consent.
- Logs and error messages MUST NOT disclose note contents or secrets.

### VII. Incremental Development

- Work MUST be divided into independently verifiable features or changes.
- Each feature MUST pass its relevant tests and receive a recorded verification before the next
  feature begins.
- Important design decisions and their rationale MUST be documented when made.

## Technology Constraints

- The application MUST target Python 3.14 and use Streamlit for the frontend.
- The initial version MUST use local JSON-based persistence.
- Pydantic MUST be used where structured validation is beneficial; additional dependencies MUST
  satisfy the Simplicity First principle.
- Automated tests MUST use pytest.
- Gemini API integration is deferred until the core application is complete. Cloud storage and
  external APIs MUST NOT be introduced automatically.
- The core application comprises creating, viewing, editing, deleting, searching, categorizing,
  tagging, and favouriting personal notes.

## Development Workflow

- Before implementation, define a feature's expected behavior and acceptance checks.
- Add failing tests, implement one feature, and run the relevant pytest tests before proceeding.
- Verify user-facing validation and error messages, including accessibility of changed controls.
- Review changes to storage or deletion for data preservation and explicit failure reporting.
- Document significant architecture, dependency, and data-format decisions with their rationale.

## Governance

- This constitution governs project decisions and takes precedence over conflicting project
  practices and plans.
- Amendments MUST document the proposed change, rationale, compatibility impact, and any required
  migration; they MUST be approved by a project maintainer before adoption.
- Constitution versions follow semantic versioning: MAJOR for backward-incompatible principle
  removals or redefinitions, MINOR for new principles or materially expanded guidance, and PATCH
  for non-semantic clarifications or corrections.
- Every feature plan and change review MUST check compliance with these principles and record
  any conflict. Exceptions require a documented rationale and maintainer approval before merging.

**Version**: 1.0.0 | **Ratified**: 2026-11-27 | **Last Amended**: 2026-11-27
