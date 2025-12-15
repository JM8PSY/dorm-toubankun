import pandas as pd
import random
from faker import Faker

# 日本語ロケールでFakerを初期化
fake = Faker('ja_JP')
FILE_PATH = 'data/members.csv'

def create_dorm_data():
    data = []
    
    # 明誠寮の棟構成 (例: 各棟4階建て、各階に数部屋あると仮定)
    # 1棟, 3棟, 4棟
    buildings = [1, 3, 4]
    
    # 全体で約100人になるように適当に割り振り
    # ここでは単純化のため、存在する部屋をリストアップしてシャッフルせずに詰めます
    
    rooms = []
    for b in buildings:
        for floor in range(1, 5): # 1階～4階
            # 各階に8部屋あると仮定 (1棟1階: 1101~1108)
            for num in range(1, 9):
                # 部屋番号: 千=棟, 百=階, 下2桁=番号
                room_id = b * 1000 + floor * 100 + num
                rooms.append(room_id)

    # 必要な人数分だけ部屋を使う（あるいは部屋数に合わせて人数を決める）
    # ここでは生成された部屋すべてに人を入れることにします
    
    for room_num in rooms:
        # 学年は1~5年 (高専と仮定)
        grade = random.randint(1, 5)
        
        # Fakerでリアルな名前を生成
        name = fake.name()
        
        data.append({
            '部屋番号': room_num,
            '名前': name,
            '学年': grade,
            '風呂当番_最終実施日': None,
            '洗濯槽_最終実施日': None
        })

    # 部屋番号順にソートしておく
    df = pd.DataFrame(data).sort_values('部屋番号')
    
    df.to_csv(FILE_PATH, index=False)
    print(f"{len(df)}人分のデータを作成しました。（棟: {buildings}）")
    print(df.head())

if __name__ == "__main__":
    create_dorm_data()