import requests
import json
import datetime

def send_discord_notification(webhook_url: str, duty_type: str, people_list: list):
    """
    Discord WebhookにEmbed（埋め込み）形式で通知を送信する
    絵文字なし、システムライクな表示
    """
    if not webhook_url or "https" not in webhook_url:
        print("Webhook URLが正しく設定されていません")
        return

    # 日付フォーマット
    date_str = datetime.date.today().strftime('%Y/%m/%d')
    
    # 名前のリストを改行区切りに整形
    formatted_names = "\n".join(people_list)
    
    # 掃除の種類によってサイドバーの色を変える (10進数)
    # 風呂(Blue系): 3447003, 洗濯(Red/Pink系): 15158332
    color = 3447003 if "風呂" in duty_type else 15158332

    # Embedデータ構造
    embed_data = {
        "title": f"【当番通知】{duty_type}",
        "description": "以下の通り当番が更新されました。実施をお願いします。",
        "color": color,
        "fields": [
            {
                "name": "実施日",
                "value": date_str,
                "inline": True
            },
            {
                "name": "担当者",
                "value": f"```{formatted_names}```", # コードブロックで囲んで強調
                "inline": False
            }
        ],
        "footer": {
            "text": "明誠寮 当番管理システム"
        },
        "timestamp": datetime.datetime.now().isoformat()
    }

    # ペイロード作成
    payload = {
        "username": "とうばんくん",
        "embeds": [embed_data]
    }
    
    try:
        headers = {'Content-Type': 'application/json'}
        response = requests.post(webhook_url, data=json.dumps(payload), headers=headers)
        response.raise_for_status()
        print(f"Discord通知成功(Embed): {duty_type}")
    except Exception as e:
        print(f"Discord通知失敗: {e}")