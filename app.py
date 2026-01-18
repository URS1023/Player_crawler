"""
潜力华裔足球小将挖掘工具 - Flask Web应用
"""
from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import os
import re
from datetime import datetime
from spider_data import SoFIFAScraper
import json

app = Flask(__name__)
app.config['JSON_AS_ASCII'] = False  # 支持中文JSON

DATA_FILE = 'players_data.csv'
HISTORY_DIR = 'history'

# 确保历史记录目录存在
if not os.path.exists(HISTORY_DIR):
    os.makedirs(HISTORY_DIR)


def clean_value(value_str: str) -> float:
    """清洗身价值，转换为数值（单位：万欧元）"""
    if pd.isna(value_str) or value_str == '-' or value_str == '':
        return 0.0
    
    value_str = str(value_str).strip()
    value_str = value_str.replace('€', '').replace(',', '').strip()
    
    if 'K' in value_str.upper():
        return float(re.sub(r'[^\d.]', '', value_str)) / 10
    elif 'M' in value_str.upper():
        return float(re.sub(r'[^\d.]', '', value_str)) * 100
    else:
        try:
            return float(re.sub(r'[^\d.]', '', value_str)) / 10000
        except:
            return 0.0


def calculate_potential_score(age: int, overall: int, potential: int, value: float) -> float:
    """计算潜力评分"""
    try:
        if age <= 20:
            age_factor = 1.3
        elif age <= 23:
            age_factor = 1.2
        elif age <= 25:
            age_factor = 1.1
        elif age <= 28:
            age_factor = 1.0
        elif age <= 30:
            age_factor = 0.9
        else:
            age_factor = 0.8
        
        value_factor = min(value / 10.0, 100)
        potential_score = age_factor * (potential * 0.4 + overall * 0.3 + value_factor * 0.3)
        return round(potential_score, 2)
    except:
        return 0.0


def load_players_data():
    """加载球员数据，如果缺少新字段则自动计算"""
    if not os.path.exists(DATA_FILE):
        return []
    
    try:
        df = pd.read_csv(DATA_FILE, encoding='utf-8-sig')
        
        # 检查是否需要添加新字段
        needs_update = False
        if '潜力评分' not in df.columns or '身价数值' not in df.columns:
            needs_update = True
            
            # 添加身价数值字段
            if '身价数值' not in df.columns:
                df['身价数值'] = df['身价'].apply(clean_value)
            
            # 添加潜力评分字段
            if '潜力评分' not in df.columns:
                df['潜力评分'] = df.apply(
                    lambda row: calculate_potential_score(
                        int(row['年龄']) if '年龄' in df.columns else 0,
                        int(row['总评']) if '总评' in df.columns else 0,
                        int(row['潜力']) if '潜力' in df.columns else 0,
                        float(row['身价数值']) if '身价数值' in df.columns else 0.0
                    ), axis=1
                )
            
            # 保存更新后的数据
            if needs_update:
                df.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')
                print("✅ 数据格式已更新，已添加潜力评分和身价数值字段")
        
        return df.to_dict('records')
    except Exception as e:
        print(f"加载数据失败: {e}")
        return []


def save_history(data):
    """保存历史记录"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    history_file = os.path.join(HISTORY_DIR, f'players_{timestamp}.csv')
    
    df = pd.DataFrame(data)
    df.to_csv(history_file, index=False, encoding='utf-8-sig')
    return history_file


@app.route('/')
def index():
    """首页"""
    return render_template('index.html')


@app.route('/api/players')
def get_players():
    """获取球员列表API（支持分页）"""
    players = load_players_data()
    
    # 搜索功能
    search = request.args.get('search', '').strip()
    if search:
        players = [p for p in players if search.lower() in str(p.get('姓名', '')).lower()]
    
    # 排序（默认按潜力评分降序）
    sort_by = request.args.get('sort', '潜力评分')
    reverse = request.args.get('order', 'desc') == 'desc'
    
    try:
        if sort_by in ['潜力评分', '年龄', '总评', '潜力', '身价数值']:
            players.sort(key=lambda x: float(str(x.get(sort_by, 0)).replace(',', '')) if str(x.get(sort_by, '0')).replace('.', '').replace(',', '').isdigit() else 0, reverse=reverse)
    except:
        pass
    
    # 分页处理
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    total = len(players)
    total_pages = (total + per_page - 1) // per_page if total > 0 else 1
    page = max(1, min(page, total_pages))  # 确保page在有效范围内
    
    start = (page - 1) * per_page
    end = start + per_page
    paginated_players = players[start:end]
    
    return jsonify({
        'players': paginated_players,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': total_pages,
            'has_prev': page > 1,
            'has_next': page < total_pages
        }
    })


@app.route('/api/player/<name>')
def get_player_detail(name):
    """获取单个球员详情（用于雷达图）"""
    players = load_players_data()
    player = next((p for p in players if p.get('姓名') == name), None)
    
    if not player:
        return jsonify({'error': '球员未找到'}), 404
    
    return jsonify(player)


@app.route('/api/stats')
def get_stats():
    """获取统计数据"""
    players = load_players_data()
    
    if not players:
        return jsonify({
            'total': 0,
            'avg_age': 0,
            'avg_potential': 0,
            'top_players': []
        })
    
    df = pd.DataFrame(players)
    
    # 转换数值字段
    try:
        df['年龄'] = pd.to_numeric(df['年龄'], errors='coerce')
        df['潜力评分'] = pd.to_numeric(df['潜力评分'], errors='coerce')
    except:
        pass
    
    top_players = df.nlargest(5, '潜力评分')[['姓名', '年龄', '潜力评分', '总评', '潜力']].to_dict('records')
    
    return jsonify({
        'total': len(players),
        'avg_age': round(df['年龄'].mean(), 1) if '年龄' in df.columns else 0,
        'avg_potential': round(df['潜力评分'].mean(), 1) if '潜力评分' in df.columns else 0,
        'top_players': top_players
    })


@app.route('/api/update', methods=['POST'])
def update_data():
    """更新数据（爬取最新数据）"""
    try:
        # 保存当前数据为历史记录
        current_data = load_players_data()
        if current_data:
            save_history(current_data)
        
        # 运行爬虫
        scraper = SoFIFAScraper()
        scraper.run()
        
        # 重新加载数据
        new_data = load_players_data()
        
        return jsonify({
            'success': True,
            'message': f'数据更新成功！共爬取 {len(new_data)} 名球员',
            'count': len(new_data)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        }), 500


@app.route('/api/history')
def get_history():
    """获取历史记录列表"""
    if not os.path.exists(HISTORY_DIR):
        return jsonify([])
    
    history_files = []
    for filename in os.listdir(HISTORY_DIR):
        if filename.endswith('.csv'):
            filepath = os.path.join(HISTORY_DIR, filename)
            mtime = os.path.getmtime(filepath)
            history_files.append({
                'filename': filename,
                'date': datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S'),
                'size': os.path.getsize(filepath)
            })
    
    history_files.sort(key=lambda x: x['date'], reverse=True)
    return jsonify(history_files)


@app.route('/api/history/<filename>')
def download_history(filename):
    """下载历史记录"""
    filepath = os.path.join(HISTORY_DIR, filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True, download_name=filename)
    return jsonify({'error': '文件不存在'}), 404


if __name__ == '__main__':
    print("=" * 50)
    print("潜力华裔足球小将挖掘工具")
    print("=" * 50)
    print("访问地址: http://127.0.0.1:5000")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)

