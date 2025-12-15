from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Table, TableStyle
from reportlab.lib import colors
import pandas as pd
import datetime

# Dockerに入れたNotoフォントのパス
FONT_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
# ※環境によってパスが違う場合がありますが、Dockerのfonts-noto-cjkなら大体これか .otf です
# もしエラーが出る場合は、一旦英語のみで試すかパスを確認します。

class PDFExporter:
    def __init__(self, original_df):
        # 元のデータを壊さないようにコピーしてシミュレーション用にする
        self.df = original_df.copy()
        
        # フォント登録 (日本語対応)
        try:
            pdfmetrics.registerFont(TTFont('NotoSans', FONT_PATH))
            self.font_name = 'NotoSans'
        except:
            # フォントがない場合はデフォルト（日本語文字化けします）
            self.font_name = 'Helvetica'

    def simulate_rotation(self, duty_type, count):
        """指定された当番の次の人をシミュレーションで選ぶ"""
        target_col = f"{duty_type}_最終実施日"
        
        # 1. 部屋番号順にソート
        sorted_df = self.df.sort_values(by='部屋番号', ascending=True)

        # 2. 一番古い人（リーダー）を探す
        candidates = sorted_df.sort_values(by=[target_col, '部屋番号'], ascending=[True, True], na_position='first')
        if candidates.empty: return []

        leader_index = candidates.index[0]
        leader_room = candidates.loc[leader_index, '部屋番号']

        # 3. 隣の人を探すロジック（logic.pyと同じ）
        all_rooms_ordered = sorted_df.reset_index()
        leader_row_loc = all_rooms_ordered[all_rooms_ordered['index'] == leader_index].index[0]
        
        # 配列をループ扱いにし、リストの最後まで行ったら最初に戻る処理を入れるとより堅牢ですが、
        # ここではシンプルにスライスします
        # 100人以上いるので index overflow は一旦無視
        selected_rows = all_rooms_ordered.iloc[leader_row_loc : leader_row_loc + count]
        
        # 階層チェック
        final_members_indices = []
        base_floor = int(leader_room / 100)
        
        for _, row in selected_rows.iterrows():
            if int(row['部屋番号'] / 100) == base_floor:
                final_members_indices.append(row['index'])
            else:
                break
        
        # 名前取得
        names = self.df.loc[final_members_indices, '名前'].tolist()
        rooms = self.df.loc[final_members_indices, '部屋番号'].tolist()
        
        display_str = ""
        for r, n in zip(rooms, names):
            display_str += f"{r} {n}\n" # 改行で区切る

        # 4. シミュレーション用DFの日付を「未来」に更新
        # ※ここでは日付自体は重要ではないので、適当に遠い未来にして「済み」扱いにする
        self.df.loc[final_members_indices, target_col] = datetime.datetime.now() # 仮更新

        return display_str.strip()

    def generate_schedule_pdf(self, filename="schedule.pdf", days=30):
        c = canvas.Canvas(filename, pagesize=A4)
        width, height = A4
        
        # タイトル
        c.setFont(self.font_name, 18)
        c.drawString(50, height - 50, f"当番予定表 (向こう{days}日分)")
        
        # データ作成
        data = [["日付", "風呂掃除 (3名)", "洗濯槽 (1名)"]] # ヘッダー
        
        start_date = datetime.date.today()
        
        for i in range(days):
            target_date = start_date + datetime.timedelta(days=i)
            date_str = target_date.strftime('%m/%d (%a)')
            
            # シミュレーション実行
            bath_people = self.simulate_rotation('風呂当番', count=3)
            wash_people = self.simulate_rotation('洗濯槽', count=1)
            
            data.append([date_str, bath_people, wash_people])

        # テーブル描画設定
        table = Table(data, colWidths=[80, 250, 150])
        table.setStyle(TableStyle([
            ('FONT', (0, 0), (-1, -1), self.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('PADDING', (0, 0), (-1, -1), 10),
        ]))
        
        # 描画
        table.wrapOn(c, width, height)
        table.drawOn(c, 50, height - 60 - (len(data) * 25)) # 簡易的な位置計算
        
        c.save()
        return filename