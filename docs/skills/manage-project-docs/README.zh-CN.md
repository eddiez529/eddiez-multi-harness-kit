# 项目文档和历史

[English](README.md) · 此功能已并入 Work Charter T3，仍可单独提出请求。

[项目文档和历史](../../../skills/work-charter-t3/references/project-docs.md) · [用法](../../commands.md) · [历史版本](../../../release/README.md)

## 什么时候改文档

例如把一个工作包拆成接口、试用和正式上线三步，先查谁只需要接口，谁要等上线。修改对应的现行章节、依赖与验收条件。旧版留在原有历史位置，或由 `docs/history/README.md` 指向决定和原稿。只查当初为何否决时，按当时证据解释即可。

想查现有记录是否一致，可以说「[文档审计](../../../skills/work-charter-t3/references/audit-and-adopt.md#build-the-responsibility-map)」。例如，工作约定引用的是哪一版总体方案，谁起草、谁写入，实际写入的内容和定稿是否一致。阶段进度留在现行状态页，已经结束的过程移到历史记录。已有合适位置的项目可以继续沿用。

把恢复工作必需的文件或现行章节列在[项目入口](../../../skills/work-charter-t3/assets/templates/continuity-anchor.md)。项目体检可以在明确选择并获准通读的文件中，按完整标题或显式锚点核对章节是否唯一，并给出起止行与精确字节范围。**运行体检时，`--root` 填项目在本机的绝对路径，`--file` 填相对该目录的文件路径。** 实际恢复还要看负责人读到了什么、接下来做了什么。

如果主方案用 `north-star` 和 `chassis` 两个显式锚点标出最终使用场景和必须保留的共用能力，获准读全文后，可以[一次定位这两节](../../../skills/work-charter-t3/references/project-health.md#项目体检)。找到章节后，还要对照用户决定和实际结果核对内容。

[同一次交付维护文档](../../../skills/work-charter-t3/references/plan-and-allocation.md#同一次交付维护文档) · [项目体检](../../../skills/work-charter-t3/references/project-health.md#项目体检)
