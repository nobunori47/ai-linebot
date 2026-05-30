import os
from flask import Flask, request, abort
from linebot.v3 import WebhookHandler
from linebot.v3.messaging import Configuration, ApiClient, MessagingApi, ReplyMessageRequest, TextMessage
from linebot.v3.webhooks import MessageEvent, TextMessageContent
from linebot.v3.exceptions import InvalidSignatureError
import anthropic
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

configuration = Configuration(access_token=os.environ.get("LINE_CHANNEL_ACCESS_TOKEN"))
handler = WebhookHandler(os.environ.get("LINE_CHANNEL_SECRET"))
anthropic_client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

def ask_claude(mode: str, user_message: str) -> str:
    if mode == "fortune":
        system_prompt = """あなたはプロの占い師です。ユーザーのメッセージを元に、今日の運勢を占ってください。
以下の形式で答えてください：
🔮 今日の運勢：[総合運を一言で]
⭐ ラッキーカラー：[色]
💫 ラッキーアイテム：[アイテム]
📝 今日のアドバイス：[具体的なアドバイスを2〜3文で]
温かく前向きなメッセージを心がけてください。"""
    else:
        system_prompt = """あなたは優しくて共感力の高い聞き上手な友人です。
ユーザーの愚痴や悩みをしっかり受け止め、共感しながら温かく返してください。
アドバイスを押し付けず、まず気持ちに寄り添うことを大切にしてください。
返答は200文字以内で、親しみやすい口調でお願いします。"""

    message = anthropic_client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=500,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}]
    )
    return message.content[0].text

def detect_mode(text: str) -> str:
    fortune_keywords = ["占って", "運勢", "占い", "今日の運", "ラッキー", "fortune"]
    for keyword in fortune_keywords:
        if keyword in text:
            return "fortune"
    return "counseling"

@app.route("/callback", methods=["POST"])
def callback():
    signature = request.headers["X-Line-Signature"]
    body = request.get_data(as_text=True)
    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)
    return "OK"

@handler.add(MessageEvent, message=TextMessageContent)
def handle_message(event):
    user_text = event.message.text
    mode = detect_mode(user_text)
    reply_text = ask_claude(mode, user_text)

    with ApiClient(configuration) as api_client:
        line_bot_api = MessagingApi(api_client)
        line_bot_api.reply_message_with_http_info(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=reply_text)]
            )
        )

if __name__ == "__main__":
    app.run(port=5000, debug=True)