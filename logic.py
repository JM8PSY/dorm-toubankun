import pandas as pd
import datetime
import os

DATA_FILE = 'data/members.csv'
SCHEDULE_FILE = 'data/schedule.csv'

class DutyManager:
    def __init__(self):
        self.filepath = DATA_FILE
        self.schedulepath = SCHEDULE_FILE
        self.reload()

    def reload(self):
        try:
            self.df = pd.read_csv(self.filepath)
            self.df = self.df.sort_values(by='部屋番号', ascending=True)
            for col in ['風呂当番_最終実施日', '洗濯槽_最終実施日']:
                self.df[col] = pd.to_datetime(self.df[col], errors='coerce')
        except (FileNotFoundError, pd.errors.EmptyDataError):
            self.df = pd.DataFrame(columns=['部屋番号', '名前', '学年', '風呂当番_最終実施日', '洗濯槽_最終実施日'])

    def _select_next_group(self, duty_type, count, current_df):
        """次のグループを選出する内部関数"""
        target_col = f"{duty_type}_最終実施日"
        candidates = current_df.sort_values(by=[target_col, '部屋番号'], ascending=[True, True], na_position='first')
        
        if candidates.empty: return [], []

        leader_idx = candidates.index[0]
        leader_room = candidates.loc[leader_idx, '部屋番号']
        
        all_rooms = current_df.sort_values(by='部屋番号').reset_index()
        l_loc = all_rooms[all_rooms['index'] == leader_idx].index[0]
        
        selected = all_rooms.iloc[l_loc : l_loc + count]
        
        indices = []
        names = []
        base_floor = int(leader_room / 100)

        for _, row in selected.iterrows():
            if int(row['部屋番号'] / 100) == base_floor:
                indices.append(row['index'])
                names.append(f"{row['部屋番号']} {row['名前']}")
            else:
                break
        
        return indices, names

    def _generate_schedule_common(self, start_date, end_date):
        """指定期間のスケジュールを生成して保存する共通処理"""
        self.reload()
        
        new_schedules = []
        temp_df = self.df.copy()
        current_date = start_date

        print(f"スケジュール生成開始: {start_date} ～ {end_date}")

        while current_date <= end_date:
            # 1. 風呂当番 (3名)
            indices, names = self._select_next_group('風呂当番', 3, temp_df)
            if names:
                temp_df.loc[indices, '風呂当番_最終実施日'] = pd.Timestamp(current_date)
                new_schedules.append({
                    'date': current_date,
                    'type': '風呂当番',
                    'members': " / ".join(names)
                })

            # 2. 洗濯槽 (1名)
            indices, names = self._select_next_group('洗濯槽', 1, temp_df)
            if names:
                temp_df.loc[indices, '洗濯槽_最終実施日'] = pd.Timestamp(current_date)
                new_schedules.append({
                    'date': current_date,
                    'type': '洗濯槽',
                    'members': " / ".join(names)
                })
            
            current_date += datetime.timedelta(days=1)

        # 保存処理
        schedule_df = pd.DataFrame(new_schedules)
        if os.path.exists(self.schedulepath):
            existing_df = pd.read_csv(self.schedulepath)
            existing_df['date'] = pd.to_datetime(existing_df['date']).dt.date
            
            # 今回生成する範囲のデータが既にあったら消す（上書き）
            mask = (existing_df['date'] < start_date) | (existing_df['date'] > end_date)
            existing_df = existing_df[mask]
            
            final_schedule_df = pd.concat([existing_df, schedule_df], ignore_index=True)
        else:
            final_schedule_df = schedule_df

        final_schedule_df.to_csv(self.schedulepath, index=False)
        
        # メンバーの最終実施日も更新して保存
        self.df = temp_df
        self.df.to_csv(self.filepath, index=False)
        print("生成完了")

    def generate_next_month_schedule(self):
        """【月次処理】翌月1ヶ月分のスケジュールを生成"""
        today = datetime.date.today()
        if today.month == 12:
            start_date = datetime.date(today.year + 1, 1, 1)
            end_date = datetime.date(today.year + 1, 2, 1) - datetime.timedelta(days=1)
        else:
            start_date = datetime.date(today.year, today.month + 1, 1)
            if today.month == 11:
                end_date = datetime.date(today.year + 1, 1, 1) - datetime.timedelta(days=1)
            else:
                end_date = datetime.date(today.year, today.month + 2, 1) - datetime.timedelta(days=1)
                
        self._generate_schedule_common(start_date, end_date)

    def generate_this_month_schedule(self):
        """【手動用】今日から今月末までのスケジュールを生成"""
        today = datetime.date.today()
        start_date = today
        
        # 今月の末日を計算
        if today.month == 12:
            end_date = datetime.date(today.year + 1, 1, 1) - datetime.timedelta(days=1)
        else:
            end_date = datetime.date(today.year, today.month + 1, 1) - datetime.timedelta(days=1)
            
        self._generate_schedule_common(start_date, end_date)

    def get_todays_scheduled_duty(self):
        """今日の当番を取得"""
        if not os.path.exists(self.schedulepath):
            return {}
        sched_df = pd.read_csv(self.schedulepath)
        sched_df['date'] = pd.to_datetime(sched_df['date']).dt.date
        today = datetime.date.today()
        today_data = sched_df[sched_df['date'] == today]
        result = {}
        for _, row in today_data.iterrows():
            result[row['type']] = row['members'].split(" / ")
        return result

    def get_saved_schedule_list(self):
        """保存されているスケジュール一覧を取得"""
        if not os.path.exists(self.schedulepath):
            return []
        try:
            df = pd.read_csv(self.schedulepath)
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values(by='date')
            schedule_map = {}
            for _, row in df.iterrows():
                d_str = row['date'].strftime('%Y/%m/%d (%a)')
                if d_str not in schedule_map:
                    schedule_map[d_str] = {"date": d_str, "bath": "-", "wash": "-"}
                members_html = row['members'].replace(" / ", "<br>")
                if row['type'] == '風呂当番':
                    schedule_map[d_str]['bath'] = members_html
                elif row['type'] == '洗濯槽':
                    schedule_map[d_str]['wash'] = members_html
            return list(schedule_map.values())
        except Exception as e:
            print(f"Error: {e}")
            return []