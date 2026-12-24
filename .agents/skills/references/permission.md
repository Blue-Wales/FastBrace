## Permission Rules

### Background

The permission module is tightly coupled with business create/edit modules. Whenever a new multi-level business management module is added, permission metadata must be configured in sync and bound to the corresponding business endpoints.

### Workflow

1. In `infrastructure/core/enum_var.py`, locate the `Permissions` enum class and add the permission codes for the new module.
1. In `infrastructure/utils/permission_constants.py`, locate `PERMISSION_MAPPING`, determine whether you are adding a new top-level module with submodules or adding submodules under an existing module, and complete the mapping configuration.
1. In `api/{module}.py`, attach the permission dependency/configuration to the corresponding endpoints.

### Example

Scenario: Add a new `xx` management module containing submodules `yy` and `zz`, and implement the endpoints for each submodule.

Changes: Follow the workflow above to update the corresponding files with the permission configuration without making unnecessary changes to other files.
