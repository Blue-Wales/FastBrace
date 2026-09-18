---
name: fastbrace
description: Implement, review, and verify FastBrace backend modules from business requirements, following its layered architecture, API contracts, persistence conventions, and project checks. Use in FastBrace repositories or projects based on this scaffold.
---

# FastBrace

根据业务需求实现或修改 FastBrace 后端。先检查工作区改动、需求和相邻模块；现有代码用于确认兼容性，规范以本 skill 和当前项目工具配置为准。业务文档存在会改变业务结果的歧义时，明确缺口后向用户确认。

## 按需加载

在包含 `skills/references/` 的目标仓库中优先读取该目录，否则读取本 skill 随附的 `references/`。工具命令必须核对目标项目实际文件，不能假定复制 skill 就已安装检查脚本。

| 资料                                                            | 唯一职责 / 读取时机                                  |
| --------------------------------------------------------------- | ---------------------------------------------------- |
| [project.md](references/project.md)                             | 开发前读取：技术栈、目录与命名                       |
| [code-style.md](references/code-style.md)                       | 修改代码前读取：修改边界、简化与日志原则             |
| [modules.md](references/modules.md)                             | 业务开发时读取：各层契约、API、模型、SQL、配置与枚举 |
| [file-resource.md](references/file-resource.md)                 | 涉及图片、视频、PDF 或附件时读取                     |
| [permission.md](references/permission.md)                       | 涉及接口、菜单或管理模块权限时读取                   |
| [scripts.md](references/scripts.md)                             | 新增或修改维护脚本时读取                             |
| [version-iter-template.md](references/version-iter-template.md) | 完成业务模块后记录版本说明时读取                     |
| `pyproject.toml`、`Makefile`                                    | 开发前确认 lint、类型、测试的实际配置与命令          |
| [lint.md](references/lint.md)                                   | 处理风格报错或维护检查工具时读取：规则编号、工具边界 |

## 实现与验收

1. 对照需求的模型、接口、流程和验收标准，将改动映射到需要的层；不要为了凑齐目录生成空实体、值对象或领域服务。
1. 按模块规范实现，同步调整受影响的接口、实现、调用方及测试，检查路由注册和专项资料中的集成点。
1. 先执行相关测试；业务逻辑、API 或公共层变更再运行 `make test`。完成代码批次后运行 `make agent-finish`，它负责修复和静态检查，不替代业务测试。纯文档变更只检查修改文档的格式、链接及规则一致性；检查工具变更还需验证正反用例和全仓只读检查。
1. 检查失败时区分本次问题、历史问题及环境阻塞；修复本次问题，报告未解决项，不为通过检查改变业务语义或批量重写无关文件。
1. 业务模块完成后按模板在项目约定位置生成 `version-iter-{YYYY-MM-DD}-{module}.md`。交付说明实际行为变化、验证结果及待确认事项。
