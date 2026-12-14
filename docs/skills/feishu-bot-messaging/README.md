# Feishu Bot Messaging

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/feishu-bot-messaging/SKILL.md) · [Versions](../../../release/README.md)

You're posting a release to a project group. The change card is visible, the installer message timed out and the checksum list hasn't gone out yet. Where should you resume?

This Skill helps an agent trace delivery records. **An upload, a sent message and the recipient getting the right file are three separate events.** The work still requires a configured Feishu or Lark bot, application permissions and an authorized delivery route.

## Find out what happened

```text
$feishu-bot-messaging
The installer send timed out. Check the deployment log for both the upload and the file message.
If there's a message ID, retrieve the attachment and compare it to this build. Don't resend yet.
```

1. **Identify the send.** Confirm the sending app, conversation, intended content and sequence. Direct messages need a user identifier for the sending app. Check group identity and visibility for group messages.
2. **Reconcile each part.** Read the first message by ID. Look up the second using the original business key, delivery ledger and target conversation. Keep the result unknown if evidence is missing.
3. **Resume at the gap.** Send again only if the original action is known to have failed or is safe to repeat and the authorization covers it. Use the existing project entry point and preserve reading order.

## Evidence of delivery

| Observed signal | What it proves | What it does not prove |
|---|---|---|
| Media upload receipt | The file or image was stored on the platform | A message carrying that asset was sent or seen in the chat |
| Returned message ID | The platform created that message record for readback | Group-side visibility or byte-exact attachment integrity |
| Card body matches expected text | Card text sections match the planned input | Required original file attachments arrived intact |
| Offline event sample parses cleanly | Local parser logic handles the sample payload | The live long-connection consumer is online and receiving `im.message.receive_v1` |
| Synchronous callback response succeeds | The callback endpoint acknowledged the click in time | Background async work finished or business state was committed |

For an original file, retrieve the attachment from the sent message and compare its digest with the source. Actual group visibility needs recipient-side evidence.

## A button was clicked but nothing happened

Check whether the button opens a link or triggers a business callback. For the latter, verify the application bot's subscriptions, callback record, authorization and asynchronous result. Look up the original action before creating another ticket on a repeated click or redelivery.

```text
$feishu-bot-messaging
Our app bot is not receiving group messages and card button clicks leave no backend record.
Check the app identity, subscriptions, and active long-connection consumer logs, or verify HTTP source validation, payload decryption, and card.action.trigger idempotency records.
```

## References

- [Feishu user identity overview](https://open.feishu.cn/document/platform-overveiw/basic-concepts/user-identity-introduction/introduction)
- [Feishu custom group bot capabilities](https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot?lang=zh-CN)
- [Feishu events and interactive card quick start](https://open.feishu.cn/document/uAjLw4CM/ukzMukzMukzM/feishu-cards/quick-start)
- [Feishu IM messaging reference](https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1)

## Install and check

Look for `feishu-bot-messaging-v` on the [releases page](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/feishu-bot-messaging/`](../../../skills/feishu-bot-messaging/). Keep the whole folder together and confirm that a new session can discover and read `feishu-bot-messaging`.
