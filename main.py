# 【設定】ここにDiscordのWebhook URLを貼り付けてください
WEBHOOK_URL = ""

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from logic import DutyManager
from discord_utils import send_discord_notification

manager = DutyManager()

# --- 定期タスク (共通化するために外に出す) ---
def execute_daily_notification():
    """本日の通知ロジック（定期実行とテスト実行で共有）"""
    print("通知処理を開始します...")
    manager.reload() # 念のため最新状態にする
    duties = manager.get_todays_scheduled_duty()
    
    if not duties:
        print("本日の予定データがありません。")
        return False, "本日の予定データが schedule.csv にありませんでした。"

    sent_count = 0
    if '風呂当番' in duties:
        send_discord_notification(WEBHOOK_URL, '風呂当番', duties['風呂当番'])
        sent_count += 1
    
    if '洗濯槽' in duties:
        send_discord_notification(WEBHOOK_URL, '洗濯槽', duties['洗濯槽'])
        sent_count += 1
        
    if sent_count > 0:
        return True, f"{sent_count}件の通知を送信しました。"
    else:
        return False, "通知対象が見つかりませんでした。"

def task_generate_monthly():
    manager.generate_next_month_schedule()

def task_daily_notification():
    execute_daily_notification()

# --- ライフサイクル ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = BackgroundScheduler()
    scheduler.add_job(task_generate_monthly, CronTrigger(day=15, hour=0, minute=0))
    scheduler.add_job(task_daily_notification, CronTrigger(hour=7, minute=0))
    scheduler.start()
    yield
    scheduler.shutdown()

app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# --- ルーティング ---

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    duties = manager.get_todays_scheduled_duty()
    bath_duty = duties.get('風呂当番', ["(予定なし)"])
    wash_duty = duties.get('洗濯槽', ["(予定なし)"])
    return templates.TemplateResponse("index.html", {
        "request": request,
        "bath_duty": bath_duty,
        "wash_duty": wash_duty,
    })

@app.get("/signage", response_class=HTMLResponse)
async def read_signage(request: Request):
    duties = manager.get_todays_scheduled_duty()
    bath_duty = duties.get('風呂当番', ["(予定なし)"])
    wash_duty = duties.get('洗濯槽', ["(予定なし)"])
    return templates.TemplateResponse("signage.html", {
        "request": request,
        "bath_duty": bath_duty,
        "wash_duty": wash_duty
    })

# ↓↓↓ 修正: 保存されたスケジュールを表示 ↓↓↓
@app.get("/schedule", response_class=HTMLResponse)
async def view_schedule(request: Request):
    # シミュレーションではなく、保存済みリストを取得
    schedule_data = manager.get_saved_schedule_list()
    return templates.TemplateResponse("schedule.html", {
        "request": request,
        "schedule": schedule_data
    })

@app.post("/api/admin/generate_schedule")
async def manual_generate_next():
    """翌月のスケジュール生成"""
    manager.generate_next_month_schedule()
    return {"status": "ok", "message": "Next month schedule generated"}

@app.post("/api/admin/generate_this_month")
async def manual_generate_this():
    """今月（今日〜月末）のスケジュール生成"""
    manager.generate_this_month_schedule()
    return {"status": "ok", "message": "This month schedule generated"}

@app.post("/api/admin/generate_schedule")
async def manual_generate():
    manager.generate_next_month_schedule()
    return {"status": "ok", "message": "Schedule generated"}

# ↓↓↓ 新規: Webhookテスト用API ↓↓↓
@app.post("/api/admin/test_webhook")
async def test_webhook():
    success, message = execute_daily_notification()
    return {"status": "ok" if success else "error", "message": message}