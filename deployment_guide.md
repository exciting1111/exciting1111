# Telegram 机器人部署与配置指南 (更新版)

此版本增加了管理员手动更新汇率的功能。

## 1. 获取必要的信息

### 1.1 获取 Bot Token
1.  在 Telegram 中搜索 [@BotFather](https://t.me/botfather)。
2.  发送 `/newbot` 命令，并按照提示为您的机器人命名。
3.  完成后，您将获得一个 **API Token**。

### 1.2 获取您的 Chat ID (管理员 ID)
1.  在 Telegram 中搜索 [@userinfobot](https://t.me/userinfobot)。
2.  向它发送任何消息，它会返回您的 **Id**。这就是您的 `ADMIN_CHAT_ID`。

## 2. 初始配置
您可以直接修改 `tg_bot.py` 中的 `DEFAULT_CONFIG` 字典，或者在第一次运行后修改生成的 `bot_config.json` 文件。

```python
DEFAULT_CONFIG = {
    "BOT_TOKEN": "您的_BOT_TOKEN",
    "ADMIN_CHAT_ID": "您的_CHAT_ID",
    "USDT_ADDRESS": "您的_USDT_接收地址",
    "EXCHANGE_RATE": "7.0"
}
```

## 3. 管理员功能：更新汇率
作为管理员（即 `ADMIN_CHAT_ID` 对应的账号），您可以随时通过机器人发送命令来更新汇率，无需重启程序：

*   **命令格式**：`/setrate [数值]`
*   **示例**：`/setrate 7.15`
*   **效果**：机器人会立即更新汇率，并将其保存到本地。之后所有点击 `/start` 的用户都会看到最新的汇率。

## 4. 运行机器人
1.  安装依赖：`pip install python-telegram-bot`
2.  执行：`python tg_bot.py`

## 5. 用户流程
1.  用户发送 `/start`，看到管理员设置的**最新汇率**和收款地址。
2.  用户输入金额。
3.  用户输入收款账号。
4.  用户输入交易哈希。
5.  用户上传转账截图。
6.  机器人将以上所有信息（含图片）转发给管理员。
