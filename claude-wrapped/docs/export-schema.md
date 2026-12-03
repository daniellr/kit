# Esquema del export de claude.ai

Nombres de archivos y campos, y sus tipos, de un export real de fines de 2026: ningún valor
ni contenido. `scripts/export_stats.py` genera el de tu export, con cuántas veces aparece
cada campo, en `data/export-schema.md`.

## Cómo llega

El export llega como un `manifest-….json` con links de descarga que vencen en 24 horas
(y pueden dejar de funcionar después del primer uso). Cada link baja un zip por categoría:

- `artifact_data`
- `claude_code_cloud`
- `conversations`
- `design_chats`
- `feedback`
- `frames`
- `light_metadata`
- `memories`
- `projects`

## `conversations.json`

| Ruta | Tipos |
|---|---|
| `$` | list |
| `$[]` | dict |
| `$[].uuid` | str |
| `$[].name` | str |
| `$[].summary` | str |
| `$[].created_at` | str |
| `$[].updated_at` | str |
| `$[].account` | dict |
| `$[].account.uuid` | str |
| `$[].chat_messages` | list |
| `$[].chat_messages[]` | dict |
| `$[].chat_messages[].uuid` | str |
| `$[].chat_messages[].text` | str |
| `$[].chat_messages[].content` | list |
| `$[].chat_messages[].content[]` | dict |
| `$[].chat_messages[].content[].start_timestamp` | NoneType, str |
| `$[].chat_messages[].content[].stop_timestamp` | NoneType, str |
| `$[].chat_messages[].content[].flags` | NoneType |
| `$[].chat_messages[].content[].type` | str |
| `$[].chat_messages[].content[].text` | str |
| `$[].chat_messages[].content[].citations` | list |
| `$[].chat_messages[].sender` | str |
| `$[].chat_messages[].created_at` | str |
| `$[].chat_messages[].updated_at` | str |
| `$[].chat_messages[].attachments` | list |
| `$[].chat_messages[].files` | list |
| `$[].chat_messages[].parent_message_uuid` | str |
| `$[].chat_messages[].content[].id` | str |
| `$[].chat_messages[].content[].name` | str |
| `$[].chat_messages[].content[].input` | dict |
| `$[].chat_messages[].content[].message` | NoneType, str |
| `$[].chat_messages[].content[].integration_name` | NoneType, str |
| `$[].chat_messages[].content[].integration_icon_url` | NoneType, str |
| `$[].chat_messages[].content[].tool_identifier` | NoneType |
| `$[].chat_messages[].content[].icon_name` | NoneType, str |
| `$[].chat_messages[].content[].context` | NoneType, dict |
| `$[].chat_messages[].content[].display_content` | NoneType, dict |
| `$[].chat_messages[].content[].approval_options` | NoneType, list |
| `$[].chat_messages[].content[].approval_key` | NoneType, str |
| `$[].chat_messages[].content[].approval_key_legacy` | NoneType, str |
| `$[].chat_messages[].content[].is_mcp_app` | NoneType, bool |
| `$[].chat_messages[].content[].hidden_in_chat` | NoneType, bool |
| `$[].chat_messages[].content[].mcp_server_url` | NoneType, str |
| `$[].chat_messages[].content[].tool_use_id` | str |
| `$[].chat_messages[].content[].content` | list |
| `$[].chat_messages[].content[].is_error` | bool |
| `$[].chat_messages[].content[].structured_content` | NoneType, dict |
| `$[].chat_messages[].content[].meta` | NoneType, dict |
| `$[].chat_messages[].content[].thinking` | str |
| `$[].chat_messages[].content[].summaries` | list |
| `$[].chat_messages[].content[].summaries[]` | dict |
| `$[].chat_messages[].content[].summaries[].summary` | str |
| `$[].chat_messages[].content[].cut_off` | bool |
| `$[].chat_messages[].content[].truncated` | bool |
| `$[].chat_messages[].content[].hidden` | bool |
| `$[].chat_messages[].content[].thinking_hidden` | bool |
| `$[].chat_messages[].content[].alternative_display_type` | NoneType |
| `$[].chat_messages[].content[].signature` | NoneType |
| `$[].chat_messages[].content[].remaining` | NoneType |
| `$[].chat_messages[].content[].citations_grouping_mode` | str |
| `$[].chat_messages[].content[].tool_origin` | str |
| `$[].chat_messages[].content[].prompt` | str |
| `$[].chat_messages[].content[].injection_source` | str |
| `$[].chat_messages[].content[].initial_turn_only` | bool |
| `$[].chat_messages[].content[].skip_on_truncated_continuation` | bool |
| `$[].chat_messages[].content[].source` | NoneType |
| `$[].chat_messages[].content[].file_uuid` | str |
| `$[].chat_messages[].content[].title` | str |
| `$[].chat_messages[].content[].sandbox_upload_name` | str |
| `$[].chat_messages[].content[].sandbox_upload_size` | int |

## `light_metadata/users.json`

| Ruta | Tipos |
|---|---|
| `$` | list |
| `$[]` | dict |
| `$[].uuid` | str |
| `$[].full_name` | str |
| `$[].email_address` | str |
| `$[].verified_phone_number` | str |

## `memories/<uuid>.json`

| Ruta | Tipos |
|---|---|
| `$` | dict |
| `$.conversations_memory` | str |
| `$.project_memories` | dict |
| `$.project_memories.<id>` | str |
| `$.memory_files` | list |
| `$.memory_files[]` | dict |
| `$.memory_files[].path` | str |
| `$.memory_files[].content` | str |
| `$.memory_files[].updated_at` | str |
| `$.account_uuid` | str |

## `projects/<uuid>.json`

| Ruta | Tipos |
|---|---|
| `$` | dict |
| `$.uuid` | str |
| `$.name` | str |
| `$.description` | str |
| `$.is_private` | bool |
| `$.is_starter_project` | bool |
| `$.prompt_template` | str |
| `$.created_at` | str |
| `$.updated_at` | str |
| `$.creator` | dict |
| `$.creator.uuid` | str |
| `$.creator.full_name` | str |
| `$.docs` | list |
