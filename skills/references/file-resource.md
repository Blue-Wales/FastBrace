## File Resource Rules

### Background

Files, images, videos, PDFs, attachments, and other media resources use unified uploading and a centralized `file` table for associations. Business create/edit forms may define resource fields, but primary business table models do not store image, attachment, or file URL columns by default.

Resource association rules:

1. The frontend first uploads resources via `/file/upload` in `api/file.py` to obtain `file_name` and `file_path`.
1. Business endpoints accept a list of `FileRequest` objects from `api/request_body/file_request.py`.
1. Resources are stored uniformly in the `file` table defined by `infrastructure/models/file.py`.
1. Resources are linked to business entities via `file.master_id + file.file_type`.
1. `master_id` is the business entity's `entity_id`, and `file_type` comes from `FileType` in `infrastructure/core/enum_var.py`.

### Workflow

1. Confirm or add resource enums in `infrastructure/core/enum_var.py`:

   - Use `FileType` for general business resources.
   - Resource field names must match the corresponding enum names.

1. Declare resource fields in requests, entities, and responses:

   - Use `list[FileRequest]` for request fields.
   - Use `list[dict]` for domain entity resource fields.
   - Use `FileResponse` or an existing project file response model for response fields.

1. Do not persist resource fields in business ORM models or business repositories:

   - Do not add resource columns to `infrastructure/models/{module}.py`.
   - Exclude resource fields when saving or updating in `domain/repo/{module}_repo.py`.
   - Business repositories must not query or mutate the `file` table directly.

1. When creating business records:

   - Save the business entity first to ensure `entity_id` is assigned.
   - Call `get_file_vo_list()` on the entity to build file associations.
   - Call `FileRepository.save()` to persist records to the `file` table.

1. When editing business records:

   - Fetch the existing business entity and update its resource fields.
   - Call `get_file_vo_list()` and `get_file_vo_empty_list()` to determine resource types to replace or clear.
   - Call `FileRepository.delete(pair_list=...)` to remove stale associations.
   - Call `FileRepository.save()` to persist the new associations.

1. When querying business details:

   - Call `get_file_type_list()` on the entity to get its resource types.
   - Call `FileRepository.get(master_id=..., file_types=...)` to fetch associated files.
   - Call `add_attachments()` on the entity to hydrate resource fields.

1. When querying business lists:

   - If the list view does not need resources, do not query the `file` table.
   - If the list view needs resources, use `FileRepository.get_multiple()` to batch-query and hydrate by `master_id` instead of querying item by item.

1. When deleting business records:

   - Delete the corresponding associations in the `file` table in the same operation.
   - Do not physically delete files from object storage by default.

### Reference Files

1. Unified upload: `api/file.py`, `application/file_app.py`
1. File ORM model: `infrastructure/models/file.py`
1. File repository: `domain/repo/file_repo.py`
1. File request/response schemas: `api/request_body/file_request.py`, `api/response_body/common_response.py`
1. Resource association and hydration helpers: `domain/entity/base.py`
