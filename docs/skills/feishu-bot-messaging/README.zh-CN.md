# 飞书机器人消息与互动

[English](README.md) · **简体中文**　｜　[Skill 正文](../../../skills/feishu-bot-messaging/SKILL.md) · [版本与安装](../../../release/README.md)

往项目群发一个新版本，先发变更卡片，再发安装包，最后补一份校验清单。卡片已经出现在群里，发安装包时请求超时了。现在该从哪一步接着发？

这个 Skill 让 Agent 顺着消息记录查清楚。**上传成功、消息发出、收件人拿到正确的文件，是三件不同的事。** 实际收发仍需要你已有的飞书或 Lark 机器人、应用权限和获准使用的发送入口。

## 先查已经发生的事

```text
$feishu-bot-messaging
发安装包时超时了。先查项目发送记录，确认素材上传和文件消息各走到了哪一步。
手头有消息号的，请从原消息取回附件和这次构建比对。先别重发。
```

1. **定位这次发送。** 核对发件应用、目标会话、原始内容和分片顺序。单聊需要与当前应用匹配的用户标识。群聊还要确认目标群和可见范围。
2. **逐条对账。** 对已有消息号的第一条回读内容。用第二条的业务标识查发送台账和目标会话。仍然无法判断时，保留“结果未知”。
3. **从缺口恢复。** 只有确认未发送或可以安全重试，并且原授权覆盖补发，才沿原项目入口继续。处理第三条时仍要考虑阅读顺序。

## 怎样证明送达

| 已观察到的现象 | 它能证明什么 | 它不能替代什么 |
|---|---|---|
| 素材上传回执 | 文件或图片已存入平台 | 承载该素材的消息已发出或群内可见 |
| 消息发送返回消息号 | 平台已生成该条消息记录，可用于回读 | 群侧实际可见效果或附件字节完整 |
| 卡片正文与预期一致 | 卡片文本分区符合输入 | 同步要求的原始附件已按字节无损送达 |
| 离线事件样例解析通过 | 本地解析代码能读懂样本结构 | 现役长连接消费者已在线且正确订阅 `im.message.receive_v1` |
| 同步卡片回调响应成功 | 回调端点在时限内收到了点击事件 | 后台异步任务已执行完成或业务状态已落账 |

如果用户要的是原始文件，按已发消息取回附件，比对交付前后的文件摘要。要验证群内可见性，则需要收件一侧的证据。

## 按钮点了，任务为什么没动

检查按钮是链接跳转还是业务回调。后者要核对应用机器人的事件订阅、回调记录、操作权限和异步任务结果。遇到重复点击或平台重投，先用原动作标识找已处理的记录，避免重复建单。

```text
$feishu-bot-messaging
应用机器人在群里收不到消息，点击卡片按钮也没有记录。请先核对应用身份、事件订阅与现役长连接消费记录，或检查 HTTP 推送的来源校验、解密和 card.action.trigger 幂等回执。
```

## 相关参考

- [飞书用户身份说明](https://open.feishu.cn/document/platform-overveiw/basic-concepts/user-identity-introduction/introduction)
- [飞书自定义机器人能力](https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot?lang=zh-CN)
- [飞书事件与互动卡片示例](https://open.feishu.cn/document/uAjLw4CM/ukzMukzMukzM/feishu-cards/quick-start)
- [飞书消息能力参考](https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1)

## 安装与核对

在 [发布页](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) 按 `feishu-bot-messaging-v` 查找独立包。若还没有目标版本，可选定已核验的仓库提交。源码位于 [`skills/feishu-bot-messaging/`](../../../skills/feishu-bot-messaging/)。保留完整目录结构，安装后在新会话中确认能发现并读取 `feishu-bot-messaging`。
